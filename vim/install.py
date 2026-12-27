"""Links ~/.vimrc to vimrc and creates ~/.vim/undo, where vimrc keeps undo files
and which Vim does not create. Installs Vim with Homebrew only where no vim
command exists, because the system's own Vim serves. See README.md beside it.
"""

import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import lib

UNDO = lib.ROOT / ".vim/undo"


def main():
    """Links the file and creates the directory. Returns the exit status."""
    installer = lib.Installer(lib.argument_parser(__doc__).parse_args().dry_run)
    installer.link(lib.REPO / "vim/vimrc", lib.ROOT / ".vimrc")
    if not UNDO.is_dir():
        installer.run("mkdir", "-p", UNDO)
    vim = shutil.which("vim")
    if vim:
        lib.report(f"ok: {vim} is installed")
    else:
        installer.install_formulas("vim")
    return installer.exit_status


if __name__ == "__main__":
    sys.exit(main())
