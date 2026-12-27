"""Links rules.json into the Karabiner-Elements rule library, under the name
karabiner-config.json, and installs Karabiner-Elements with Homebrew. See
README.md beside it.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import lib

RULES = lib.ROOT / ".config/karabiner/assets/complex_modifications/karabiner-config.json"


def main():
    """Links the rules and installs the app. Returns the exit status."""
    installer = lib.Installer(lib.argument_parser(__doc__).parse_args().dry_run)
    lib.require_macos()
    installer.link(lib.REPO / "karabiner/rules.json", RULES)
    installer.install_cask("karabiner-elements", "Karabiner-Elements.app")
    return installer.exit_status


if __name__ == "__main__":
    sys.exit(main())
