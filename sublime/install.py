"""Links each Sublime Text settings file here into the User package, and installs
Sublime Text with Homebrew. See README.md beside it.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import lib

USER_PACKAGE = lib.ROOT / "Library/Application Support/Sublime Text/Packages/User"


def main():
    """Links the settings and installs the app. Returns the exit status."""
    installer = lib.Installer(lib.argument_parser(__doc__).parse_args().dry_run)
    lib.require_macos()
    for file in sorted((lib.REPO / "sublime").glob("*.sublime-settings")):
        installer.link(file, USER_PACKAGE / file.name)
    installer.install_cask("sublime-text", "Sublime Text.app")
    return installer.exit_status


if __name__ == "__main__":
    sys.exit(main())
