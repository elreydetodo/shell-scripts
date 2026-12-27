"""Sets up a machine from this repository.

It runs the install script of each directory. The README in each directory
describes its script.

The scripts are safe to run again. A link that already points at the right file
is left alone. A link to anything else in this repository is replaced, even a
dangling one to a file that has moved. Anything else in the way is moved aside
to <name>-yyyyMMdd, with a letter added when that name is taken.

Scripts for tools that exist only on macOS skip themselves elsewhere.
"""

import subprocess
import sys
from typing import NamedTuple

import lib


class Item(NamedTuple):
    """Something the options can select."""

    description: str
    macos_only: bool = False
    optional: bool = False


# Every item, in the order they run. A script may rely on the ones before it, so
# the Homebrew packages come first. Each item is a directory with an install
# script, except p10k, which is an option of zsh/install.py. An optional item
# runs only when --with or --only selects it.
ITEMS = {
    "brew": Item("Install Homebrew and its packages, and ask which tools to add", macos_only=True),
    "java": Item("Link the JDKs from Homebrew to where macOS looks for them", macos_only=True),
    "zsh": Item("Link ~/.zshrc, install Oh My Zsh and set the login shell"),
    "p10k": Item("Install powerlevel10k, the fallback prompt, with zsh", optional=True),
    "gpg": Item("Point gpg-agent at the macOS passphrase dialog", macos_only=True),
    "git": Item("Link ~/.config/git"),
    "editorconfig": Item("Link ~/.editorconfig"),
    "tmux": Item("Link ~/.config/tmux"),
    "vim": Item("Link ~/.vimrc", optional=True),
    "nvim": Item("Link ~/.config/nvim"),
    "sublime": Item("Link the Sublime Text settings", macos_only=True),
    "iterm2": Item("Copy the iTerm2 profile and apply its other settings", macos_only=True),
    "macos": Item(
        "Link the Cocoa key bindings and turn off the Mission Control hotkeys", macos_only=True
    ),
    "hammerspoon": Item("Link ~/.hammerspoon/init.lua and open Hammerspoon", macos_only=True),
    "flycut": Item("Install Flycut from the App Store", macos_only=True),
    "karabiner": Item("Link the Karabiner-Elements rules", macos_only=True, optional=True),
    "claude": Item("Let background Claude Code sessions edit this clone", optional=True),
}

EXAMPLES = """\
examples:
  python3 install.py --with vim
  python3 install.py --exclude iterm2,sublime
"""


def parse_options():
    """Reads the options from the command line."""
    parser = lib.argument_parser(__doc__, epilog=EXAMPLES)
    parser.add_argument(
        "-l", "--list", action="store_true", help="list the items, in the order they run"
    )
    items = {"action": "extend", "default": [], "metavar": "ITEMS", "type": lib.names_among(ITEMS)}
    parser.add_argument("-o", "--only", **items, help="run only these, separated by commas")
    parser.add_argument("-w", "--with", **items, dest="extra", help="also run these optional ones")
    parser.add_argument("-x", "--exclude", **items, help="skip these")
    return parser.parse_args()


def print_items():
    """Prints each item with its description."""
    for name, item in ITEMS.items():
        notes = [
            note
            for note, applies in (
                ("macOS only", item.macos_only),
                ("off by default", item.optional),
            )
            if applies
        ]
        suffix = f" ({', '.join(notes)})" if notes else ""
        print(f"{name:<14}{item.description}{suffix}")


def selected_items(options):
    """Returns the names of the items that the options select, in order."""
    return [
        name
        for name, item in ITEMS.items()
        if name not in options.exclude
        and (name in options.only if options.only else not item.optional or name in options.extra)
    ]


def main():
    """Runs the script of each selected item. Returns the exit status."""
    options = parse_options()
    if options.list:
        print_items()
        return 0

    selected = selected_items(options)
    if options.dry_run:
        print("Dry run. Nothing will change.")
    failed = []
    for name in ITEMS:
        arguments = ["--dry-run"] if options.dry_run else []
        if name == "zsh" and "p10k" in selected and "zsh" not in options.exclude:
            arguments.append("--p10k")
        elif name == "p10k" or name not in selected:
            continue
        print(f"==> {name}: {ITEMS[name].description}", flush=True)
        script = lib.REPO / name / "install.py"
        if subprocess.run([sys.executable, str(script), *arguments]).returncode != 0:
            failed.append(name)

    if failed:
        print(f"These scripts failed: {' '.join(failed)}", file=sys.stderr)
        return 1
    if options.dry_run:
        print("Dry run done. Nothing changed.")
    else:
        print("Done. Open a new terminal to load the shell configuration.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
