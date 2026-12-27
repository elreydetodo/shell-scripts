"""Tests of the install scripts. Run them with "python3 -m unittest discover tests"."""

import json
import os
import plistlib
import pwd
import re
import subprocess
import unittest

from support import READ_ONLY, SYSTEM_PATH, ScriptTest, macos_test

BACKUP = re.compile(r"-\d{8}[a-z]?$")

# What "gpg --list-secret-keys --with-colons" prints for one key whose primary
# certifies and whose subkeys sign and encrypt. The second signing subkey has
# expired, and the secret part of the last one is on another machine.
ONE_KEY = """\
sec:u:255:22:AAAAAAAAAAAAAAAA:1700000000:::u:::cSC:::+::ed25519:::0:
fpr:::::::::PRIMARY:
uid:u::::1700000000::HASH::Ada Example <ada@example.com>::::::::::0:
uid:u::::1700000000::HASH::Ada Example <second@example.com>::::::::::0:
ssb:u:255:22:CCCCCCCCCCCCCCCC:1700000000::::::s:::+::ed25519::
fpr:::::::::SIGNING:
ssb:e:255:22:BBBBBBBBBBBBBBBB:1700000000::::::s:::+::ed25519::
fpr:::::::::EXPIRED:
ssb:u:255:18:DDDDDDDDDDDDDDDD:1700000000::::::e:::+::cv25519::
fpr:::::::::ENCRYPTING:
ssb:u:255:22:EEEEEEEEEEEEEEEE:1700000000::::::s:::#::ed25519::
fpr:::::::::ELSEWHERE:
"""


class LinkTest(ScriptTest):
    """Linking, through the scripts that do little else."""

    def backups(self):
        """Returns the names of the backups in the home directory, sorted."""
        return sorted(path.name for path in self.home.iterdir() if BACKUP.search(path.name))

    def test_new_link(self):
        self.run_script("tmux")
        self.assert_link("tmux", ".config/tmux")

    def test_second_run_changes_nothing(self):
        self.run_script("tmux")
        before = self.snapshot()
        self.assertIn("already links here", self.run_script("tmux"))
        self.assertEqual(before, self.snapshot())

    def test_files_in_the_way_are_backed_up(self):
        editorconfig = self.home / ".editorconfig"
        for content in ("first", "second"):
            editorconfig.unlink(missing_ok=True)
            editorconfig.write_text(content)
            self.run_script("editorconfig")
        self.assert_link("editorconfig/editorconfig", ".editorconfig")
        first, second = self.backups()
        self.assertEqual(first + "a", second)
        self.assertEqual("first", (self.home / first).read_text())
        self.assertEqual("second", (self.home / second).read_text())

    def test_stale_link_into_the_repository_is_replaced_without_a_backup(self):
        (self.home / ".editorconfig").symlink_to(self.repo / "gone")
        self.run_script("editorconfig")
        self.assert_link("editorconfig/editorconfig", ".editorconfig")
        self.assertEqual([], self.backups())

    def test_link_to_elsewhere_is_backed_up(self):
        (self.home / ".editorconfig").symlink_to("/nowhere")
        self.run_script("editorconfig")
        self.assert_link("editorconfig/editorconfig", ".editorconfig")
        self.assertEqual(1, len(self.backups()))

    def test_link_that_leads_here_another_way_is_kept(self):
        (self.home / "clone").symlink_to(self.repo)
        link = self.home / ".editorconfig"
        link.symlink_to(self.home / "clone/editorconfig/editorconfig")
        self.assertIn("already leads here", self.run_script("editorconfig"))
        self.assertEqual([], self.backups())

    def test_install_root(self):
        other = self.home / "other"
        self.run_script("editorconfig", INSTALL_ROOT=str(other))
        self.assert_link("editorconfig/editorconfig", "other/.editorconfig")
        self.assertFalse((self.home / ".editorconfig").exists())


class SelectionTest(ScriptTest):
    """The options of the top script that choose what runs."""

    def selected(self, *arguments):
        """Returns the directories that a dry run with these arguments goes through."""
        output = self.run_script(".", "--dry-run", *arguments)
        return re.findall(r"^==> ([a-z0-9]+):", output, re.MULTILINE)

    def test_default(self):
        self.assertEqual(
            ["brew", "java", "zsh", "gpg", "git", "editorconfig", "tmux", "nvim", "sublime"]
            + ["iterm2", "macos", "hammerspoon", "flycut"],
            self.selected(),
        )

    def test_with(self):
        selected = self.selected("--with", "vim", "--with=karabiner")
        self.assertIn("vim", selected)
        self.assertIn("karabiner", selected)

    def test_only_runs_in_the_usual_order(self):
        self.assertEqual(["git", "tmux", "vim"], self.selected("--only", "vim,tmux", "-o", "git"))

    def test_exclude(self):
        self.assertEqual(["git"], self.selected("--only", "git,tmux", "--exclude", "tmux"))

    def test_p10k_is_an_option_of_zsh(self):
        output = self.run_script(".", "--dry-run", "--only", "p10k")
        self.assertIn("==> zsh:", output)
        self.assertIn("powerlevel10k.git", output)
        self.assertNotIn("powerlevel10k.git", self.run_script(".", "--dry-run", "--only", "zsh"))
        self.assertEqual([], self.selected("--only", "p10k", "--exclude", "zsh"))

    def test_list(self):
        lines = self.run_script(".", "--list").splitlines()
        self.assertEqual(17, len(lines))
        self.assertRegex(lines[0], r"^brew +Install Homebrew .*\(macOS only\)$")
        self.assertRegex(lines[3], r"^p10k .*\(off by default\)$")
        self.assertEqual([], self.calls())

    def test_unknown_names(self):
        self.assertIn("nonesuch", self.run_script(".", "--only", "nonesuch", status=2))
        self.assertIn("no name given", self.run_script(".", "--only", "", status=2))
        self.assertIn("--nonesuch", self.run_script(".", "--nonesuch", status=2))
        self.assertIn("--nonesuch", self.run_script("tmux", "--nonesuch", status=2))

    def test_help(self):
        for directory in (".", "brew", "tmux", "zsh"):
            self.assertIn("--dry-run", self.run_script(directory, "--help"))
        self.assertEqual([], self.calls())

    def test_a_failure_does_not_stop_the_rest(self):
        (self.stand_ins / "failing").write_text("tmux\n")
        output = self.run_script(".", "--only", "tmux,vim", status=1)
        self.assertRegex(output, r"These scripts failed: tmux\b")
        self.assert_link("vim/vimrc", ".vimrc")


class DryRunTest(ScriptTest):
    """A dry run of every script."""

    def test_nothing_changes(self):
        (self.home / ".zshrc").write_text("mine")
        (self.home / ".editorconfig").symlink_to(self.repo / "gone")
        before = self.snapshot()
        output = self.run_script(".", "--dry-run", "--with", "claude,karabiner,p10k,vim")
        self.assertIn("would run: ", output)
        self.assertEqual(before, self.snapshot())
        self.assertEqual([], [call for call in self.calls() if not call.startswith(READ_ONLY)])


@macos_test
class BrewTest(ScriptTest):
    """The Homebrew package lists."""

    def packages(self, name):
        """Returns the packages in one list, separated by spaces."""
        return " ".join((self.repo / f"brew/{name}.txt").read_text().split())

    def test_only_installs_in_the_usual_order(self):
        self.run_script("brew", "--only", "extras,leaves")
        self.assertEqual(
            [f"brew install {self.packages(name)}" for name in ("leaves", "extras")],
            self.calls("brew install"),
        )

    def test_a_failure_does_not_stop_the_rest(self):
        (self.stand_ins / "failing").write_text("wget\n")
        self.run_script("brew", "--only", "leaves,extras", status=1)
        self.assertEqual(2, len(self.calls("brew install")))

    def choose_devtools(self, keys):
        """Runs the script and types keys at its list of development tools."""
        return self.run_in_terminal("brew", "Escape cancels", keys, "--only", "devtools")

    def test_chosen_devtools_are_installed(self):
        self.choose_devtools(" \n")
        self.assertEqual(["brew install ansible"], self.calls("brew install"))
        (self.stand_ins / "log").write_text("")
        (self.stand_ins / "installed").write_text("ansible\n")
        down = "\x1bOB"
        # The first row is installed already, so checking it has no effect.
        output = self.choose_devtools(f" {down} {down}{down} \n")
        self.assertIn("installed", output)
        self.assertEqual(
            ["brew install claude-code@latest docker-desktop"], self.calls("brew install")
        )

    def test_no_devtools_are_installed_unasked(self):
        self.assertIn("no development tools chosen", self.choose_devtools("\n"))
        self.assertIn("no development tools chosen", self.choose_devtools(" \x1b"))
        self.assertIn("there is no terminal", self.run_script("brew", "--only", "devtools"))
        output = self.run_script("brew", "--only", "devtools", "--dry-run")
        self.assertIn("would ask which to install: ansible, claude-code@latest, ", output)
        self.assertEqual([], self.calls("brew install"))

    def test_nothing_to_ask(self):
        lines = (self.repo / "brew/devtools.txt").read_text().splitlines()
        names = [line.split()[0] for line in lines if line and line[0] != "#"]
        self.assertEqual(sorted(names), names)
        (self.stand_ins / "installed").write_text("\n".join(names))
        output = self.run_script("brew", "--only", "devtools")
        self.assertIn("every development tool is installed", output)

    def test_new_machine(self):
        # Hide the Homebrew of the machine that runs the test, and have the
        # Homebrew installer put the stand-in back.
        library = self.repo / "lib.py"
        library.write_text(library.read_text().replace('/bin/brew"', '/bin/no-brew"'))
        (self.stand_ins / "brew").rename(self.stand_ins / "new-brew")
        self.add_command("curl", "exit 22")
        self.run_script("brew", "--only", "leaves", status=1)
        self.assertEqual([], self.calls("brew"))
        self.add_command("curl", """echo 'mv "$STAND_INS/new-brew" "$STAND_INS/brew"'""")
        self.run_script("brew", "--only", "leaves")
        self.assertEqual([f"brew install {self.packages('leaves')}"], self.calls("brew"))


class FormulaTest(ScriptTest):
    """Installing the tool that a script sets up."""

    def test_a_failure_does_not_stop_the_rest(self):
        (self.stand_ins / "failing").write_text("git\n")
        self.run_script("git", status=1)
        self.assertEqual(["brew install git", "brew install git-delta"], self.calls("brew install"))

    def test_missing_formula_is_installed(self):
        self.run_script("tmux")
        self.assertEqual(["brew install tmux"], self.calls("brew install"))

    def test_present_formula_is_left_alone(self):
        (self.stand_ins / "installed").write_text("tmux\n")
        self.assertIn("ok: tmux is installed", self.run_script("tmux"))
        self.assertEqual([], self.calls("brew install"))

    @macos_test
    def test_app_installed_by_hand_is_left_alone(self):
        (self.home / "Applications/Karabiner-Elements.app").mkdir(parents=True)
        self.assertIn("Karabiner-Elements.app is installed", self.run_script("karabiner"))
        self.assertEqual([], self.calls("brew install"))


class GitTest(ScriptTest):
    """The configuration directory and the identity of this machine."""

    def identity(self):
        """Returns the lines of git/host that are not comments."""
        lines = (self.repo / "git/host").read_text().splitlines()
        return [line.strip() for line in lines if line and not line.startswith(";")]

    @macos_test
    def test_host_file_is_linked(self):
        host = self.repo / "git/host-testhost"
        host.write_text("[user]\n")
        (self.repo / "git/host").symlink_to(self.repo / "git/host-gone")
        self.run_script("git")
        self.assert_link("git", ".config/git")
        self.assertTrue((self.repo / "git/host").samefile(host))

    def test_identity_from_the_only_key(self):
        (self.stand_ins / "keys").write_text(ONE_KEY)
        self.run_script("git")
        identity = self.identity()
        self.assertEqual("[user]", identity[0])
        self.assertRegex(identity[1], '^name = ".+"$')
        self.assertEqual(
            ["email = ada@example.com", "signingkey = SIGNING!", "useConfigOnly = true"],
            identity[2:],
        )

    def test_identity_without_a_single_key(self):
        for keys in ("", ONE_KEY + ONE_KEY):
            (self.stand_ins / "keys").write_text(keys)
            (self.repo / "git/host").unlink(missing_ok=True)
            self.run_script("git")
            self.assertEqual(
                ["useConfigOnly = true", "[commit]", "gpgsign = false"], self.identity()[2:]
            )

    def test_identity_is_never_overwritten(self):
        (self.repo / "git/host").write_text("mine")
        self.run_script("git")
        self.assertEqual("mine", (self.repo / "git/host").read_text())


@macos_test
class GpgTest(ScriptTest):
    """The settings of gpg-agent."""

    def setUp(self):
        super().setUp()
        self.conf = self.home / ".gnupg/gpg-agent.conf"

    def test_new_file(self):
        self.run_script("gpg")
        self.assertEqual(
            f"pinentry-program {self.stand_ins}/pinentry-mac\n"
            "default-cache-ttl 3600\nmax-cache-ttl 28800\n",
            self.conf.read_text(),
        )
        self.assertEqual(0o700, self.conf.parent.stat().st_mode & 0o777)
        self.assertEqual(["gpgconf --kill gpg-agent"], self.calls("gpgconf"))
        self.assertIn("has every setting", self.run_script("gpg"))

    def test_only_missing_settings_are_appended(self):
        self.conf.parent.mkdir()
        mine = "pinentry-program /mine\n  max-cache-ttl 5"
        self.conf.write_text(mine)
        self.run_script("gpg")
        self.assertEqual(f"{mine}\ndefault-cache-ttl 3600\n", self.conf.read_text())
        (backup,) = self.conf.parent.glob("gpg-agent.conf-*")
        self.assertEqual(mine, backup.read_text())


class ZshTest(ScriptTest):
    """Oh My Zsh and the prompts."""

    def test_install(self):
        output = self.run_script("zsh")
        self.assert_link("zsh/zshrc", ".zshrc")
        self.assertIn("installer --keep-zshrc --unattended", output)
        self.assertTrue((self.home / ".oh-my-zsh").is_dir())
        self.assertEqual([], self.calls("git"))
        self.assertIn(".oh-my-zsh exists", self.run_script("zsh"))
        self.assertEqual(1, len(self.calls("curl")))

    def test_failed_download(self):
        self.add_command("curl", "exit 22")
        output = self.run_script("zsh", "--p10k", status=1)
        self.assertNotIn("installer --keep-zshrc", output)
        self.assertIn("skip: powerlevel10k needs Oh My Zsh", output)
        self.assertFalse((self.home / ".oh-my-zsh").exists())
        self.assertEqual([], self.calls("git clone"))

    @macos_test
    def test_login_shell(self):
        self.assertIn("the login shell stays as it is", self.run_script("zsh"))
        self.assertEqual([], self.calls("sudo"))
        zsh = self.stand_ins / "zsh"
        self.add_command("zsh", "")
        self.run_script("zsh")
        user = pwd.getpwuid(os.getuid()).pw_name
        self.assertEqual(
            [f'sudo sh -c echo "$1" >>/etc/shells sh {zsh}', f"sudo chsh -s {zsh} {user}"],
            self.calls("sudo"),
        )
        # A shell that could not be added is not made the login shell.
        self.add_command("sudo", "exit 1")
        self.run_script("zsh", status=1)
        self.assertEqual(1, len(self.calls("sudo chsh")))

    @macos_test
    def test_login_shell_that_is_set_already(self):
        zsh = self.stand_ins / "zsh"
        self.add_command("zsh", "")
        script = self.repo / "zsh/install.py"
        # The shell is listed, and then the account uses it as well.
        shells = self.home / "shells"
        shells.write_text(f"/bin/zsh\n{zsh}\n")
        script.write_text(script.read_text().replace('"/etc/shells"', repr(str(shells))))
        self.run_script("zsh")
        (call,) = self.calls("sudo")
        self.assertTrue(call.startswith("sudo chsh"))
        script.write_text(script.read_text().replace("account.pw_shell", repr(str(zsh))))
        self.assertIn(f"ok: the login shell is {zsh}", self.run_script("zsh"))
        self.assertEqual([call], self.calls("sudo"))

    def test_p10k(self):
        self.run_script("zsh", "--p10k")
        (call,) = self.calls("git clone")
        self.assertTrue(call.endswith(f"{self.home}/.oh-my-zsh/custom/themes/powerlevel10k"))


@macos_test
class JavaTest(ScriptTest):
    """The links to the JDKs, and the JDK of a project."""

    # Prints JAVA_HOME after each step. The function stands in for the command.
    PROJECT_SCRIPT = """
        /usr/libexec/java_home() { [[ "$*" == "-F -v 25" ]] && print /jdk-25 }
        source "$1"
        show() { print "$1: ${JAVA_HOME-unset}" }
        cd project/src; show project
        zsh -fc 'cd /; source "$1"; print "nested: ${JAVA_HOME-unset}"' - "$1"
        cd ../..; show outside
        cd missing; show missing
        JAVA_HOME=/mine; cd ..; show mine
        mkdir deleted; cd deleted; rmdir ../deleted
        zsh -fc 'source "$1"; print "deleted: ${JAVA_HOME-unset}"' - "$1"
    """

    def test_each_jdk_is_linked_once(self):
        opt = self.stand_ins.parent / "opt"
        for formula in ("openjdk", "openjdk@25"):
            (opt / formula / "libexec/openjdk.jdk").mkdir(parents=True)
        (opt / "openjdk@27").symlink_to(opt / "openjdk")
        self.run_script("java")
        jvms = self.home / "Library/Java/JavaVirtualMachines"
        self.assertEqual(
            {
                "openjdk.jdk": opt / "openjdk/libexec/openjdk.jdk",
                "openjdk-25.jdk": opt / "openjdk@25/libexec/openjdk.jdk",
            },
            {link.name: link.readlink() for link in jvms.iterdir()},
        )

    def test_no_jdk(self):
        self.assertIn("skip: Homebrew has not installed a JDK", self.run_script("java"))

    def test_project_version(self):
        for name, version in (("project", "25"), ("missing", "99")):
            (self.home / name / "src").mkdir(parents=True)
            (self.home / name / ".java-version").write_text(f"{version}\n")
        script = self.home / "script.zsh"
        script.write_text(self.PROJECT_SCRIPT)
        result = subprocess.run(
            ["/bin/zsh", "-f", script, self.repo / "zsh/java-functions.sh"],
            cwd=self.home,
            env={"PATH": SYSTEM_PATH},
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(
            ["project: /jdk-25", "nested: unset", "outside: unset", "missing: unset", "mine: /mine"]
            + ["deleted: unset"],
            result.stdout.splitlines(),
        )
        self.assertEqual(
            f"There is no JDK 99, which {self.home}/missing/.java-version asks for.\n",
            result.stderr,
        )


@macos_test
class Iterm2Test(ScriptTest):
    """The iTerm2 settings, on their way there and back."""

    def setUp(self):
        super().setUp()
        self.profile = self.repo / "iterm2/profile.json"
        self.settings = self.repo / "iterm2/settings.sh"
        folder = self.home / "Library/Application Support/iTerm2/DynamicProfiles"
        self.live = folder / "dotfiles.json"
        # An iTerm2 that publishes one default, instead of the one of this machine.
        library = self.repo / "lib.py"
        library.write_text(library.read_text().replace('Path("/Applications")', 'Path("/no")'))
        resources = self.home / "Applications/iTerm.app/Contents/Resources"
        resources.mkdir(parents=True)
        defaults = plistlib.dumps({"Blinking Cursor": False})
        (resources / "DefaultBookmark.plist").write_bytes(defaults)

    def change(self, path, **values):
        """Changes settings in a profile file. None removes one."""
        profile = {**json.loads(path.read_text())["Profiles"][0], **values}
        profile = {key: value for key, value in profile.items() if value is not None}
        path.write_text(json.dumps({"Profiles": [profile]}))

    def set_opened_preferences(self, domain):
        """Sets the preferences of an iTerm2 that has been opened."""
        self.set_preferences({"iTerm Version": "3", **domain})

    def repository_value(self, key):
        """Returns one setting of the profile in the repository."""
        return json.loads(self.profile.read_text())["Profiles"][0].get(key)

    def capture(self, keys, name="iterm2/capture.py", **options):
        """Runs a script and types keys at its list of settings."""
        return self.run_in_terminal(name, "Escape cancels", keys, **options)

    def test_install(self):
        self.run_script("iterm2")
        self.assertFalse(self.live.is_symlink())
        self.assertEqual(self.profile.read_text(), self.live.read_text())
        self.assertIn(
            "defaults write com.googlecode.iterm2 PromptOnQuit -bool false", self.calls("defaults")
        )
        self.assertIn("dotfiles.json is up to date", self.run_script("iterm2"))

    def test_new_version_in_the_repository_is_installed(self):
        self.run_script("iterm2")
        self.change(self.profile, Rows=50)
        self.run_script("iterm2")
        self.assertEqual(self.profile.read_text(), self.live.read_text())

    def test_change_in_iterm2_stops_the_install_until_it_is_captured(self):
        self.run_script("iterm2")
        self.change(self.live, Columns=99, Rows=50, **{"New One": 1})
        changed = self.live.read_text()
        output = self.run_script("iterm2", status=1)
        self.assertIn("only iTerm2 has these changes: Columns, New One, Rows", output)
        self.assertEqual(changed, self.live.read_text())
        self.assertIn("no terminal", self.run_script("iterm2/capture.py", status=1))

        self.capture("\x1b", status=1)
        self.run_script("iterm2", status=1)

        self.assertIn("160 -> 99", self.capture(" \n"))
        self.assertEqual(99, self.repository_value("Columns"))
        self.assertEqual(80, self.repository_value("Rows"))
        self.assertIsNone(self.repository_value("New One"))
        self.run_script("iterm2")
        self.assertEqual(self.profile.read_text(), self.live.read_text())

    def test_what_iterm2_leaves_out_is_not_a_change(self):
        self.run_script("iterm2")
        profile = json.loads(self.live.read_text())["Profiles"][0]
        rows = profile.pop("Rows")
        profile["Ansi 0 Color"]["Alpha Component"] = 1
        self.live.write_bytes(plistlib.dumps({"Profiles": [profile]}))
        parent = {"Name": profile["Dynamic Profile Parent Name"], "Rows": rows}
        self.set_preferences({"New Bookmarks": [parent]})
        self.assertIn("nothing to capture", self.run_script("iterm2/capture.py"))

    def test_setting_turned_back_to_an_unpublished_default(self):
        key = "Show Rich Tab Content"
        self.run_script("iterm2")
        self.change(self.live, **{key: None})
        self.assertIn(f"changes: {key}", self.run_script("iterm2", status=1))
        self.assertIn("true -> not set", self.capture(" \n"))
        self.assertIsNone(self.repository_value(key))
        self.run_script("iterm2")

    def test_parent_profile(self):
        parent = {"Name": "Default", "Blinking Cursor": True, "Mine": 1}
        self.set_preferences({"New Bookmarks": [parent]})
        self.run_script("iterm2")
        self.assertIn("nothing to capture", self.run_script("iterm2/capture.py"))
        self.change(self.live, **{"Blinking Cursor": False})
        self.assertIn("changes: Blinking Cursor", self.run_script("iterm2", status=1))
        self.capture(" \n")
        self.assertIs(False, self.repository_value("Blinking Cursor"))
        self.run_script("iterm2")

    def test_general_setting_with_another_form(self):
        with self.settings.open("a") as file:
            file.write('defaults write "$ITERM" Fraction -float 0.3\n')
        self.set_opened_preferences({"Fraction": 0.30000001192092896, "PromptOnQuit": 0})
        self.run_script("iterm2")
        self.set_opened_preferences(
            {"Fraction": 0.30000001192092896, "GlobalKeyMap": {"a": 1}, "PromptOnQuit": 0}
        )
        output = self.run_script("iterm2/capture.py")
        self.assertIn("skip: GlobalKeyMap changed", output)
        self.assertIn("nothing to capture", output)

    def test_general_text_setting(self):
        self.set_opened_preferences({})
        self.run_script("iterm2")
        for text in ("Don't explain.\nJust do:", "It's\n\n'new'", "plain"):
            with self.subTest(text):
                self.set_opened_preferences({"AI Prompt": text})
                self.capture(" \n")
                self.assertIn("nothing to capture", self.run_script("iterm2/capture.py"))
                self.run_script("iterm2")
                log = (self.stand_ins / "log").read_text()
                self.assertIn(f" AI Prompt -string {text}\n", log)
                self.assertEqual(1, self.settings.read_text().count("AI Prompt"))
        self.assertNotRegex(self.settings.read_text(), "explain|Just do|new'")

    def test_general_settings_that_iterm2_stores_when_it_first_opens(self):
        self.run_script("iterm2")
        self.set_opened_preferences({"Own Accord": 1})
        output = self.run_script("iterm2/capture.py", "--dry-run")
        self.assertIn("Own Accord: 1", output)
        self.run_script("iterm2")
        self.assertIn("nothing to capture", self.run_script("iterm2/capture.py"))
        self.set_opened_preferences({"Own Accord": 2})
        self.assertIn("Own Accord", self.capture("\x1b", status=1))

    def test_capture_before_an_install_has_seen_iterm2_opened(self):
        self.run_script("iterm2")
        self.set_opened_preferences({"Own Accord": 1})
        output = self.run_script("iterm2/capture.py")
        self.assertIn("skip: can't tell yet", output)
        self.assertIn("nothing to capture", output)
        self.assertNotIn("skip:", self.run_script("iterm2/capture.py"))

    def test_general_settings(self):
        self.set_opened_preferences({"Own Accord": 1, "PromptOnQuit": False})
        self.run_script("iterm2")
        # An install in between doesn't hide a setting that settings.sh lacks.
        self.set_opened_preferences({"Brand New": 3, "Own Accord": 1, "PromptOnQuit": False})
        self.run_script("iterm2")
        self.set_opened_preferences({"Brand New": 3, "Own Accord": 1, "PromptOnQuit": True})
        self.assertIn("changes: PromptOnQuit", self.run_script("iterm2", status=1))
        output = self.capture(" \x1bOB \n")
        self.assertNotIn("Own Accord", output)
        text = self.settings.read_text()
        self.assertIn('defaults write "$ITERM" "Brand New" -int 3  # ', text)
        self.assertIn('PromptOnQuit -bool true                    # Quitting', text)
        self.run_script("iterm2")
        self.assertIn(
            "defaults write com.googlecode.iterm2 Brand New -int 3", self.calls("defaults")
        )

    def test_report(self):
        self.run_script("iterm2")
        self.change(self.live, Rows=50)
        self.set_preferences({"Own Accord": 1, "PromptOnQuit": False})
        before = self.snapshot()
        report = self.run_script("iterm2/capture.py", "--dry-run")
        self.assertIn("    Rows: 50 in iTerm2, 80 in the repository\n", report)
        different, uncertain, same = re.split("Not in the repository, and maybe|The same", report)
        self.assertIn("Own Accord: 1", uncertain)
        self.assertIn("Columns: 160", same)
        self.assertIn("PromptOnQuit: false", same)
        self.assertEqual(before, self.snapshot())

    def test_migration(self):
        self.live.parent.mkdir(parents=True)
        self.live.symlink_to(self.profile)
        self.run_script("iterm2", "--dry-run")
        self.assertTrue(self.live.is_symlink())
        backup = self.repo / "iterm2/profile.json-20260102"
        backup.write_text(self.profile.read_text())
        self.change(backup, Columns=99, Rows=50)
        (self.repo / "iterm2/profile.json-20260101").write_text("older")

        self.capture(" \n", "iterm2")
        self.assertFalse(self.live.is_symlink())
        self.assertEqual(99, self.repository_value("Columns"))
        self.assertEqual(80, self.repository_value("Rows"))
        self.assertEqual(self.profile.read_text(), self.live.read_text())
        self.assertIn("is not a link", self.run_script("iterm2/migrate.py"))

    def test_migration_without_differences_asks_nothing(self):
        self.live.parent.mkdir(parents=True)
        self.live.symlink_to(self.profile)
        self.run_script("iterm2")
        self.assertFalse(self.live.is_symlink())
        self.assertEqual(self.profile.read_text(), self.live.read_text())


@macos_test
class LoginAppTest(ScriptTest):
    """The apps that start at login."""

    def setUp(self):
        super().setUp()
        # Hide the apps of the machine that runs the test.
        library = self.repo / "lib.py"
        library.write_text(library.read_text().replace('Path("/Applications")', 'Path("/no")'))

    def test_flycut(self):
        self.add_command("mas", 'mkdir -p "$HOME/Applications/Flycut.app"')
        output = self.run_script("flycut")
        self.assertEqual(["brew install mas"], self.calls("brew install"))
        self.assertEqual(["mas get 442160987"], self.calls("mas"))
        self.assertEqual(["open -g -a Flycut"], self.calls("open"))
        self.assertIn('to do: turn on "Launch Flycut on login"', output)

        helper = '"com.generalarcade.flycuthelper"'
        (self.stand_ins / "login-items").write_text(f"{helper} => disabled\n")
        self.add_command("pgrep", "")
        self.assertIn("to do: ", self.run_script("flycut"))
        (self.stand_ins / "login-items").write_text(f"{helper} => enabled\n")
        self.assertIn("ok: Flycut starts at login", self.run_script("flycut"))
        self.assertEqual(1, len(self.calls("mas")))
        self.assertEqual(1, len(self.calls("open")))

    def test_flycut_that_cannot_be_installed(self):
        self.add_command("mas", "exit 1")
        self.assertNotIn("to do: ", self.run_script("flycut", status=1))

    def test_hammerspoon(self):
        self.run_script("hammerspoon")
        self.assertEqual([], self.calls("open"))
        (self.home / "Applications/Hammerspoon.app").mkdir(parents=True)
        self.run_script("hammerspoon")
        self.assertEqual(["open -g -a Hammerspoon"], self.calls("open"))


class OtherScriptTest(ScriptTest):
    """What the remaining scripts do besides linking one file."""

    def test_claude_setting_joins_the_others(self):
        settings = self.repo / ".claude/settings.local.json"
        self.run_script("claude")
        self.assertEqual({"worktree": {"bgIsolation": "none"}}, json.loads(settings.read_text()))
        settings.write_text('{"model": "opus", "worktree": {"baseRef": "head"}}')
        self.run_script("claude")
        self.assertEqual(
            {"model": "opus", "worktree": {"baseRef": "head", "bgIsolation": "none"}},
            json.loads(settings.read_text()),
        )
        self.assertIn("has the setting", self.run_script("claude"))

    def test_vim_undo_directory(self):
        self.run_script("vim")
        self.assertTrue((self.home / ".vim/undo").is_dir())

    @macos_test
    def test_sublime_links_every_settings_file(self):
        self.run_script("sublime")
        folder = "Library/Application Support/Sublime Text/Packages/User"
        for file in (self.repo / "sublime").glob("*.sublime-settings"):
            self.assert_link(f"sublime/{file.name}", f"{folder}/{file.name}")


if __name__ == "__main__":
    unittest.main()
