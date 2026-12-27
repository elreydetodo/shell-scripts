"""Installs Homebrew when it is missing, then the packages in the lists beside
this script. It asks which of the development tools to install. README.md beside
it describes the lists.

It runs only on macOS. Elsewhere the system's own packages serve, and the
directory scripts still use Homebrew where someone installed it.
"""

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import checklist
import lib

# Every list, in the order they install. The basics come first.
LISTS = ("leaves", "extras", "devtools", "apps")

HOMEBREW_INSTALLER = "https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh"


def packages(name):
    """Returns the packages in brew/<name>.txt, each with its description.

    A package without one has an empty description.
    """
    lines = (lib.REPO / "brew" / f"{name}.txt").read_text().splitlines()
    fields = [line.split(maxsplit=1) for line in lines if line.strip() and line[0] != "#"]
    return {package: "".join(description) for package, *description in fields}


def installed_packages(brew):
    """Returns the names of the formulas and casks that Homebrew has installed."""
    if not brew:
        return []
    command = [brew, "list", "-1"]
    return subprocess.run(command, stdout=subprocess.PIPE, text=True).stdout.split()


def install_devtools(installer):
    """Asks which development tools to install, and installs those.

    Installs none when there is no terminal to ask on.
    """
    tools = packages("devtools")
    installed = installed_packages(installer.brew)
    missing = [name for name in tools if name not in installed]
    if not missing:
        lib.report("ok: every development tool is installed")
    elif installer.dry_run:
        lib.report(f"would ask which to install: {', '.join(missing)}")
    elif not checklist.has_terminal():
        lib.report("skip: there is no terminal to ask which development tools to install")
    else:
        rows = [
            checklist.Row(name, description, "installed" if name in installed else "")
            for name, description in tools.items()
        ]
        chosen = checklist.choose("Which development tools should Homebrew install?", rows)
        if chosen:
            installer.run(installer.brew, "install", *chosen)
        else:
            lib.report("ok: no development tools chosen")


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
        if name not in (options.only or LISTS):
            continue
        if name == "devtools":
            install_devtools(installer)
        else:
            # A dry run on a machine without Homebrew has no path to print.
            installer.run(installer.brew or "brew", "install", *packages(name))
    return installer.exit_status


if __name__ == "__main__":
    sys.exit(main())
