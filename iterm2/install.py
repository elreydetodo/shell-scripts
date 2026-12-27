"""Links the iTerm2 dynamic profile, installs iTerm2 with Homebrew, and applies
the settings that live outside a profile. See README.md beside it.

iTerm2 reloads the profile whenever the linked file changes. The other settings
take effect when it restarts.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import lib

PROFILES = lib.ROOT / "Library/Application Support/iTerm2/DynamicProfiles"


def main():
    """Links the profile and applies the settings. Returns the exit status."""
    installer = lib.Installer(lib.argument_parser(__doc__).parse_args().dry_run)
    lib.require_macos()
    installer.link(lib.REPO / "iterm2/profile.json", PROFILES / "dotfiles.json")
    installer.install_cask("iterm2", "iTerm.app")
    # The settings would name a profile that iTerm2 does not have.
    if installer.exit_status == 0:
        installer.run("sh", lib.REPO / "iterm2/settings.sh")
    return installer.exit_status


if __name__ == "__main__":
    sys.exit(main())
