"""Helpers shared by the install scripts.

The scripts need Python 3.9 or later, the version in Apple's Command Line Tools,
and nothing outside its standard library.
"""

import argparse
import os
import shlex
import shutil
import string
import subprocess
import sys
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parent

# The home directory that the scripts install into. A test points INSTALL_ROOT
# at an empty directory instead.
ROOT = Path(os.environ.get("INSTALL_ROOT") or Path.home())

MACOS = sys.platform == "darwin"
APPLICATIONS = (Path("/Applications"), Path.home() / "Applications")

# Where Homebrew installs itself, for a shell whose path does not have it yet.
BREW_LOCATIONS = (
    "/opt/homebrew/bin/brew",
    "/usr/local/bin/brew",
    "/home/linuxbrew/.linuxbrew/bin/brew",
)


def argument_parser(description, **options):
    """Returns a parser that knows the options every script accepts."""
    parser = argparse.ArgumentParser(
        description=description,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        allow_abbrev=False,
        **options,
    )
    parser.add_argument(
        "-n", "--dry-run", action="store_true", help="print what would be done, and change nothing"
    )
    return parser


def names_among(choices):
    """Returns an argument type that reads names separated by commas.

    A name that is not among the choices is an error, and so is a value without
    any name, such as an unset shell variable.
    """

    def names(text):
        found = [name for name in text.split(",") if name]
        if not found:
            raise argparse.ArgumentTypeError(f"no name given. Choose from {', '.join(choices)}.")
        for name in found:
            if name not in choices:
                raise argparse.ArgumentTypeError(
                    f"unknown name: {name}. Choose from {', '.join(choices)}."
                )
        return found

    return names


def report(message):
    """Prints one line about a step, ahead of anything the step itself prints."""
    print(f"    {message}", flush=True)


def require_macos():
    """Exits, without an error, unless this is macOS."""
    if not MACOS:
        report("skip: macOS only")
        sys.exit(0)


def find_brew():
    """Returns the path of the brew command, or None when there is none.

    Puts Homebrew's directories on the path, so that what it installs is found.
    """
    brew = shutil.which("brew")
    if not brew:
        brew = next((path for path in BREW_LOCATIONS if os.access(path, os.X_OK)), None)
    if brew:
        prefix = Path(brew).parent.parent
        path = os.environ.get("PATH", "").split(os.pathsep)
        missing = [name for name in (f"{prefix}/bin", f"{prefix}/sbin") if name not in path]
        os.environ["PATH"] = os.pathsep.join(missing + path)
    return brew


def find_app(name):
    """Returns the path of an installed app, such as iTerm.app, or None."""
    return next((folder / name for folder in APPLICATIONS if (folder / name).is_dir()), None)


def backup_path(path):
    """Returns the first free backup name for path.

    That is <path>-yyyyMMdd, and then the same with a letter from a to z.
    """
    for letter in ("", *string.ascii_lowercase):
        candidate = Path(f"{path}-{date.today():%Y%m%d}{letter}")
        if not os.path.lexists(candidate):
            return candidate
    sys.exit(f"every backup name for {path} is taken")


class Installer:
    """Carries out the steps of one install script.

    Each step prints what it does. In a dry run it only prints what it would
    do. A step that fails does not stop the script. It returns False, and the
    script's exit status shows it.
    """

    def __init__(self, dry_run):
        self.dry_run = dry_run
        self.exit_status = 0
        self._brew = None

    @property
    def brew(self):
        """The path of the brew command, or None while Homebrew is not installed."""
        if not self._brew:
            self._brew = find_brew()
        return self._brew

    def run(self, *command):
        """Runs a command. Returns False when it fails."""
        words = [str(word) for word in command]
        if self.dry_run:
            report(f"would run: {shlex.join(words)}")
            return True
        report(f"run: {shlex.join(words)}")
        return self._run(words) is not None

    def run_download(self, name, url, shell, *arguments, **environment):
        """Downloads the shell script at url and runs it with the given shell.

        The arguments follow the script, so the first one is its $0. Returns
        False when the download or the script fails.
        """
        if self.dry_run:
            report(f"would run: {name}")
            return True
        report(f"run: {name}")
        download = self._run(["curl", "-fsSL", url], stdout=subprocess.PIPE, text=True)
        if not download:
            return False
        words = [shell, "-c", download.stdout, *arguments]
        return self._run(words, env={**os.environ, **environment}) is not None

    def _run(self, words, **options):
        """Runs a command, with the options of subprocess.run.

        Returns what subprocess.run returned. When the command fails or is not
        there, records that in the exit status and returns None.
        """
        try:
            return subprocess.run(words, check=True, **options)
        except OSError as error:
            report(f"error: {error}")
        except subprocess.CalledProcessError:
            pass  # The command has printed its own message.
        self.exit_status = 1
        return None

    def link(self, target, path):
        """Links path to target.

        A link that already leads to target is left alone. A link to anything
        else in the repository is replaced without a backup, even a dangling
        one to a file that has moved. Anything else at path is moved to a
        backup.
        """
        in_the_way = os.path.lexists(path)
        if path.is_symlink():
            current = Path(os.readlink(path))
            if current == target:
                report(f"ok: {path} already links here")
                return True
            if REPO in current.parents:
                if not self.run("rm", path):
                    return False
                in_the_way = False
            elif path.exists() and path.samefile(target):
                report(f"ok: {path} already leads here")
                return True
        if in_the_way and not self.run("mv", path, backup_path(path)):
            return False
        if not path.parent.is_dir() and not self.run("mkdir", "-p", path.parent):
            return False
        return self.run("ln", "-s", target, path)

    def install_formulas(self, *names):
        """Installs each Homebrew formula that Homebrew does not have yet.

        Without Homebrew, says so and installs nothing.
        """
        for name in names:
            if not self.brew:
                report(f"skip: Homebrew is not installed, so it cannot install {name}")
            elif self._has_package("--formula", name):
                report(f"ok: {name} is installed")
            else:
                self.run(self.brew, "install", name)

    def install_cask(self, name, app=None):
        """Installs a Homebrew cask unless its app is already there.

        Homebrew fails over an app in /Applications that was installed by hand,
        and installs a second copy beside one in ~/Applications. A cask without
        an app, such as a font, is skipped when Homebrew has it. Without
        Homebrew, says so and installs nothing.
        """
        if app and find_app(app):
            report(f"ok: {find_app(app)} is installed")
        elif not self.brew:
            report(f"skip: Homebrew is not installed, so it cannot install {name}")
        elif not app and self._has_package("--cask", name):
            report(f"ok: {name} is installed")
        else:
            self.run(self.brew, "install", "--cask", name)

    def open_app(self, name):
        """Opens an app in the background, unless it is running."""
        if subprocess.run(["pgrep", "-x", name], stdout=subprocess.DEVNULL).returncode == 0:
            report(f"ok: {name} is running")
        else:
            self.run("open", "-g", "-a", name)

    def _has_package(self, kind, name):
        """Tells whether Homebrew has installed a package of this kind."""
        command = [self.brew, "list", kind, "--versions", name]
        return subprocess.run(command, capture_output=True).returncode == 0
