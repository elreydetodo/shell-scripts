"""Links ~/.editorconfig to editorconfig. See README.md beside it."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import lib


def main():
    """Links the file. Returns the exit status."""
    installer = lib.Installer(lib.argument_parser(__doc__).parse_args().dry_run)
    installer.link(lib.REPO / "editorconfig/editorconfig", lib.ROOT / ".editorconfig")
    return installer.exit_status


if __name__ == "__main__":
    sys.exit(main())
