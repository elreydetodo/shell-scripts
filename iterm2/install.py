"""Installs iTerm2 with Homebrew, copies the Dotfiles profile to where iTerm2 reads
it, and applies the settings that live outside a profile.

It stops when iTerm2 has changes that would be lost, and capture.py then saves
them. See README.md beside it. iTerm2 reloads the profile at once. The other
settings take effect when it restarts.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import capture
import lib


def main():
    """Copies the profile and applies the settings. Returns the exit status."""
    installer = lib.Installer(lib.argument_parser(__doc__).parse_args().dry_run)
    lib.require_macos()
    installer.install_cask("iterm2", "iTerm.app")

    if capture.LIVE_FILE.is_symlink():
        migrate = lib.REPO / "iterm2/migrate.py"
        if not installer.run(sys.executable, migrate) or installer.dry_run:
            return installer.exit_status

    snapshot = capture.read_snapshot()
    unsaved = capture.InstalledSettings().uncaptured(snapshot)
    if unsaved:
        lib.report(f"stop: only iTerm2 has these changes: {', '.join(unsaved)}")
        lib.report("Run 'python3 iterm2/capture.py' to keep or drop them, then run this again.")
        return 1

    if capture.LIVE_FILE.is_file() and (
        capture.LIVE_FILE.read_bytes() == capture.PROFILE_FILE.read_bytes()
    ):
        lib.report(f"ok: {capture.LIVE_FILE} is up to date")
    else:
        capture.replace_live_file(installer, capture.PROFILE_FILE)
    # The settings would name a profile that iTerm2 does not have.
    if installer.exit_status == 0:
        installer.run("sh", capture.SETTINGS_FILE)
    if installer.exit_status == 0 and not installer.dry_run:
        capture.InstalledSettings().save_as_installed(snapshot)
    return installer.exit_status


if __name__ == "__main__":
    sys.exit(main())
