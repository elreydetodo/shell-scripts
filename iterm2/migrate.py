"""Moves a machine from a linked iTerm2 profile to a copied one.

iTerm2 used to read the profile through a link into this repository, and wrote
its changes to profile.json. This script replaces the link with a copy, and then
runs capture.py when this machine has settings that the repository doesn't.

install.py runs it when it finds the link. It is safe to run again, and does
nothing once the link is gone. README.md beside it says what to do first on a
machine where iTerm2 has rewritten profile.json.
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import capture
import lib

BACKUP_NAME = re.compile(r"profile\.json-\d{8}[a-z]?")


def machine_profile():
    """Returns the file that holds the profile of this machine.

    That is the newest dated backup of profile.json, where a person moved
    iTerm2's version of it, or else the file that the link leads to.
    """
    folder = capture.PROFILE_FILE.parent
    backups = [path for path in folder.iterdir() if BACKUP_NAME.fullmatch(path.name)]
    return max(backups, default=capture.LIVE_FILE.resolve())


def main():
    """Replaces the link with a copy. Returns the exit status."""
    installer = lib.Installer(lib.argument_parser(__doc__).parse_args().dry_run)
    lib.require_macos()
    if not capture.LIVE_FILE.is_symlink():
        lib.report(f"ok: {capture.LIVE_FILE} is not a link")
        return 0
    profile = machine_profile()
    if not profile.is_file():
        # The link leads to a clone that has moved, so iTerm2 has no profile.
        installer.run("rm", capture.LIVE_FILE)
        return installer.exit_status
    if not capture.replace_live_file(installer, profile) or installer.dry_run:
        return installer.exit_status
    if capture.InstalledSettings().uncaptured(None):
        installer.run(sys.executable, lib.REPO / "iterm2/capture.py")
    return installer.exit_status


if __name__ == "__main__":
    sys.exit(main())
