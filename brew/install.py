"""Installs Homebrew when it is missing, then the packages in the lists beside
this script. README.md beside it describes the lists.

It runs only on macOS. Elsewhere the system's own packages serve, and the
directory scripts still use Homebrew where someone installed it.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import lib

# Every list, in the order they install. The basics come first.
LISTS = ("leaves", "extras", "devtools", "devtools-exotic", "apps")

HOMEBREW_INSTALLER = "https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh"


def packages(name):
    """Returns the packages in brew/<name>.txt, without blank lines and comments."""
    lines = (lib.REPO / "brew" / f"{name}.txt").read_text().splitlines()
    return [line.strip() for line in lines if line.strip() and not line.startswith("#")]


def main():
    """Installs Homebrew and the selected lists. Returns the exit status."""
    parser = lib.argument_parser(__doc__)
    parser.add_argument(
        "-o",
        "--only",
        action="extend",
        default=[],
        metavar="LISTS",
        type=lib.names_among(LISTS),
        help=f"install only these lists, separated by commas: {', '.join(LISTS)}",
    )
    options = parser.parse_args()
    lib.require_macos()

    installer = lib.Installer(options.dry_run)
    if installer.brew:
        lib.report(f"ok: {installer.brew} is installed")
    elif not installer.run_download("the Homebrew installer", HOMEBREW_INSTALLER, "/bin/bash"):
        return installer.exit_status

    for name in LISTS:
        if name in (options.only or LISTS):
            # A dry run on a machine without Homebrew has no path to print.
            installer.run(installer.brew or "brew", "install", *packages(name))
    return installer.exit_status


if __name__ == "__main__":
    sys.exit(main())
