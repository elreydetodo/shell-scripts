"""Links ~/.config/tmux to this directory, where tmux 3.1 and later read
tmux.conf, and installs tmux with Homebrew. See README.md beside it.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import lib


def main():
    """Links the directory and installs tmux. Returns the exit status."""
    installer = lib.Installer(lib.argument_parser(__doc__).parse_args().dry_run)
    installer.link(lib.REPO / "tmux", lib.ROOT / ".config/tmux")
    installer.install_formulas("tmux")
    return installer.exit_status


if __name__ == "__main__":
    sys.exit(main())
