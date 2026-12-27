"""Links the Cocoa key bindings and turns off the Mission Control hotkeys on
Control+arrow. See README.md beside it.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import lib

KEY_BINDINGS = "DefaultKeyBinding.dict"


def main():
    """Links the bindings and turns off the hotkeys. Returns the exit status."""
    installer = lib.Installer(lib.argument_parser(__doc__).parse_args().dry_run)
    lib.require_macos()
    installer.link(
        lib.REPO / "macos" / KEY_BINDINGS, lib.ROOT / "Library/KeyBindings" / KEY_BINDINGS
    )
    installer.run("sh", lib.REPO / "macos/hotkeys.sh")
    return installer.exit_status


if __name__ == "__main__":
    sys.exit(main())
