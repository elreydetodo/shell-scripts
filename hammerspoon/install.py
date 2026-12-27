"""Links ~/.hammerspoon/init.lua to init.lua, installs Hammerspoon with Homebrew,
and opens it. See README.md beside it.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import lib


def main():
    """Links the configuration and installs the app. Returns the exit status."""
    installer = lib.Installer(lib.argument_parser(__doc__).parse_args().dry_run)
    lib.require_macos()
    installer.link(lib.REPO / "hammerspoon/init.lua", lib.ROOT / ".hammerspoon/init.lua")
    installer.install_cask("hammerspoon", "Hammerspoon.app")
    # init.lua has it start at login from then on.
    if installer.dry_run or lib.find_app("Hammerspoon.app"):
        installer.open_app("Hammerspoon")
    return installer.exit_status


if __name__ == "__main__":
    sys.exit(main())
