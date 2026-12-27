"""Installs Flycut from the App Store, and checks that it starts at login. See
README.md beside it.
"""

import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import lib

APP_STORE_ID = "442160987"

# The part of Flycut that macOS starts at login. Only Flycut can turn it on.
LOGIN_HELPER = "com.generalarcade.flycuthelper"


def starts_at_login():
    """Tells whether the login option of Flycut is on."""
    command = ["launchctl", "print-disabled", f"gui/{os.getuid()}"]
    states = subprocess.run(command, stdout=subprocess.PIPE, text=True).stdout
    return re.search(rf'"{re.escape(LOGIN_HELPER)}" => enabled', states) is not None


def main():
    """Installs Flycut and checks its login option. Returns the exit status."""
    installer = lib.Installer(lib.argument_parser(__doc__).parse_args().dry_run)
    lib.require_macos()
    app = lib.find_app("Flycut.app")
    if app:
        lib.report(f"ok: {app} is installed")
    else:
        installer.install_formulas("mas")
        if not installer.brew or not installer.run("mas", "get", APP_STORE_ID):
            return installer.exit_status
    if starts_at_login():
        lib.report("ok: Flycut starts at login")
    else:
        installer.open_app("Flycut")
        lib.report('to do: turn on "Launch Flycut on login" in the Preferences of Flycut')
    return installer.exit_status


if __name__ == "__main__":
    sys.exit(main())
