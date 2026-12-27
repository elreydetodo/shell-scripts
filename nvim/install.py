"""Links ~/.config/nvim to this directory, where Neovim reads init.lua, and
installs Neovim with Homebrew. See README.md beside it.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import lib


def main():
    """Links the directory and installs Neovim. Returns the exit status."""
    installer = lib.Installer(lib.argument_parser(__doc__).parse_args().dry_run)
    installer.link(lib.REPO / "nvim", lib.ROOT / ".config/nvim")
    installer.install_formulas("neovim")
    return installer.exit_status


if __name__ == "__main__":
    sys.exit(main())
