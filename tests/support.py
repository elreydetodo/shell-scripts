"""The base class of the install script tests.

Each test runs a script as a command, the way a person would. It gets a copy of
the repository, an empty home directory, and stand-ins for the commands that
would change the machine or need a network, so that nothing outside a temporary
directory changes.
"""

import contextlib
import os
import plistlib
import pty
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SYSTEM_PATH = "/usr/bin:/bin:/usr/sbin:/sbin"

# What each stand-in does after it logs its arguments. brew keeps the names it
# has installed in one file, and fails on any name listed in another. defaults
# exports the preferences in a file, and doesn't store what it is told to write.
# The script that curl prints stands for the Oh My Zsh installer.
STAND_INS = {
    "brew": """
        for last; do :; done
        case $1 in
            list)
                if [ "$last" = -1 ]; then
                    cat "$STAND_INS/installed"
                else
                    grep -qx -- "$last" "$STAND_INS/installed"
                fi
                ;;
            install)
                shift
                for name; do
                    case $name in -*) continue ;; esac
                    ! grep -qx -- "$name" "$STAND_INS/failing" || exit 1
                    echo "$name" >>"$STAND_INS/installed"
                done
                ;;
        esac
    """,
    "curl": """echo 'mkdir -p "$ZSH"; echo "installer $*"'""",
    "defaults": """
        case $1 in export) cat "$STAND_INS/domain.plist" ;; esac
    """,
    "git": "",
    "gpg": 'cat "$STAND_INS/keys"',
    "gpgconf": "",
    "launchctl": 'cat "$STAND_INS/login-items"',
    "mas": "",
    "open": "",
    "pgrep": "exit 1",
    "pinentry-mac": "",
    "scutil": "echo TestHost",
    "sudo": "",
}

# The commands above that a dry run may call, because they only read.
READ_ONLY = (
    "brew list ",
    "defaults export ",
    "gpg --list-secret-keys",
    "launchctl print-disabled ",
    "pgrep ",
    "scutil --get ",
)

macos_test = unittest.skipUnless(sys.platform == "darwin", "the script runs only on macOS")


class ScriptTest(unittest.TestCase):
    """A test with a copy of the repository and a home directory of its own."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        top = Path(temporary.name).resolve()
        self.home = top / "home"
        self.home.mkdir()
        self.repo = top / "repo"
        shutil.copytree(
            REPO,
            self.repo,
            symlinks=True,
            ignore=shutil.ignore_patterns(
                ".claude",
                ".git",
                ".idea",
                "*-[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9]*",  # Dated backups.
                "__pycache__",
                "host",
                "screenshots",
                "work",
            ),
        )
        self.stand_ins = top / "stand-ins"
        self.stand_ins.mkdir()
        for name in ("failing", "installed", "keys", "log", "login-items"):
            (self.stand_ins / name).touch()
        self.set_preferences({})
        for name, body in STAND_INS.items():
            self.add_command(name, body)

    def add_command(self, name, body):
        """Puts a command on the path that logs its arguments and runs body."""
        command = self.stand_ins / name
        command.write_text(f'#!/bin/sh\necho "{name} $*" >>"$STAND_INS/log"\n{body}\n')
        command.chmod(0o700)

    def set_preferences(self, domain):
        """Sets the preferences that the defaults command exports."""
        (self.stand_ins / "domain.plist").write_bytes(plistlib.dumps(domain))

    def script(self, name):
        """Returns the path of a script: a directory's install.py, or a file by its path."""
        path = self.repo / name
        return path / "install.py" if path.is_dir() else path

    def run_script(self, name, *arguments, status=0, **environment):
        """Runs a script by the name that script() takes. "." is the top one.

        Checks its exit status and returns what it printed.
        """
        result = subprocess.run(
            [sys.executable, self.script(name), *arguments],
            env=self.environment(**environment),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        self.assertEqual(status, result.returncode, result.stdout)
        return result.stdout

    def run_in_terminal(self, name, prompt, keys, *arguments, status=0):
        """Runs a script in a terminal, and types keys at the prompt.

        Another key and Enter are typed before the script starts, which must
        have no effect. Checks the exit status of the script, and returns
        everything the terminal received.
        """
        ours, theirs = pty.openpty()
        self.addCleanup(os.close, ours)
        os.write(ours, b" \n")
        process = subprocess.Popen(
            [sys.executable, self.script(name), *arguments],
            env=self.environment(TERM="xterm"),
            stdin=theirs,
            stdout=theirs,
            stderr=theirs,
        )
        os.close(theirs)
        output = ""
        with contextlib.suppress(OSError):  # Linux reports the end as an error.
            while data := os.read(ours, 4096):
                output += data.decode()
                if keys and prompt in output:
                    os.write(ours, keys.encode())
                    keys = ""
        self.assertEqual(status, process.wait(), output)
        return output

    def environment(self, **extra):
        """Returns the environment that a script runs in."""
        return {
            "HOME": str(self.home),
            "PATH": f"{self.stand_ins}:{SYSTEM_PATH}",
            # Apple's Python would keep its bytecode in the home directory.
            "PYTHONDONTWRITEBYTECODE": "1",
            "STAND_INS": str(self.stand_ins),
            **extra,
        }

    def calls(self, prefix=""):
        """Returns the calls of the stand-ins that start with prefix, in order."""
        lines = (self.stand_ins / "log").read_text().splitlines()
        return [line for line in lines if line.startswith(prefix)]

    def assert_link(self, target, path):
        """Checks that path, relative to the home directory, links into the repository."""
        self.assertEqual(str(self.repo / target), os.readlink(self.home / path))

    def snapshot(self):
        """Describes every file in the home directory and the repository."""
        files = {}
        for top in (self.home, self.repo):
            for path in top.rglob("*"):
                if "__pycache__" in path.parts:
                    continue
                if path.is_symlink():
                    files[path] = os.readlink(path)
                else:
                    files[path] = path.read_bytes() if path.is_file() else None
        return files
