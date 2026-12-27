"""Tests of lib.py for what a real machine would not show the script tests."""

import contextlib
import io
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import lib


class InstallerTest(unittest.TestCase):
    """Steps on a machine that lacks something."""

    def setUp(self):
        self.installer = lib.Installer(dry_run=False)
        self.output = io.StringIO()
        redirect = contextlib.redirect_stdout(self.output)
        redirect.__enter__()
        self.addCleanup(redirect.__exit__, None, None, None)

    def test_without_homebrew(self):
        with mock.patch.object(lib, "find_brew", return_value=None), mock.patch.object(
            self.installer, "run"
        ) as run:
            self.installer.install_formulas("tmux", "zsh")
            self.installer.install_cask("signal")
        run.assert_not_called()
        self.assertEqual(3, self.output.getvalue().count("Homebrew is not installed"))
        self.assertEqual(0, self.installer.exit_status)

    def test_missing_command_is_a_failure(self):
        self.assertFalse(self.installer.run("/nowhere/command"))
        self.assertEqual(1, self.installer.exit_status)
        with mock.patch.dict(os.environ, PATH="/nowhere"):
            self.assertFalse(self.installer.run_download("a script", "https://example.com", "sh"))

    def test_require_macos(self):
        with mock.patch.object(lib, "MACOS", False), self.assertRaises(SystemExit) as raised:
            lib.require_macos()
        self.assertEqual(0, raised.exception.code)
        with mock.patch.object(lib, "MACOS", True):
            lib.require_macos()


class FindBrewTest(unittest.TestCase):
    """Finding Homebrew when the path does not have it."""

    def test_its_directories_join_the_path(self):
        with mock.patch.dict(os.environ, PATH="/bin"), mock.patch.object(
            lib, "BREW_LOCATIONS", ("/nowhere/bin/brew", "/usr/bin/true")
        ):
            self.assertEqual("/usr/bin/true", lib.find_brew())
            self.assertEqual("/usr/bin:/usr/sbin:/bin", os.environ["PATH"])


if __name__ == "__main__":
    unittest.main()
