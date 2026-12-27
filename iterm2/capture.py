"""Captures iTerm2 settings changed in its Settings window into this repository.

It lists each setting whose value in iTerm2 differs from the one in profile.json
or settings.sh, and writes the ones you check. Review the result with
"git diff iterm2/". README.md beside it describes how the settings travel.

With --dry-run it changes nothing. It prints every setting that is not at
iTerm2's default, and says how each compares with the repository.
"""

import json
import plistlib
import re
import shlex
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import checklist
import lib

PROFILE_FILE = lib.REPO / "iterm2/profile.json"
SETTINGS_FILE = lib.REPO / "iterm2/settings.sh"
LIVE_FILE = lib.ROOT / "Library/Application Support/iTerm2/DynamicProfiles/dotfiles.json"

# What iTerm2 had when install.py last ran, or when a person last went through
# the list of this script.
SNAPSHOT_FILE = lib.ROOT / "Library/Caches/dotfiles/iterm2.plist"

DOMAIN = "com.googlecode.iterm2"
PROFILE_DEFAULTS = "iTerm.app/Contents/Resources/DefaultBookmark.plist"

# General settings that iTerm2 and macOS change on their own, such as window
# positions, update checks and the profiles themselves. They are never captured.
IGNORED_PREFIXES = ("NSSplitView", "NSToolbar", "NSWindow Frame", "NoSync", "SU", "com.apple.")
IGNORED_KEYS = ("CodeReviewSavedPrompts", "New Bookmarks", "Workgroups", "iTerm Version")

# The defaults type flag for each Python type a setting can have.
TYPE_FLAGS = {bool: "bool", float: "float", int: "int", str: "string"}

# Profile keys that say which profile it is, or that iTerm2 adds to describe the
# file it came from. They are not settings.
IDENTITY_KEYS = (
    "Dynamic Profile Filename",
    "Dynamic Profile Parent Name",
    "Guid",
    "Is Dynamic Profile",
    "Name",
    "Rewritable",
)

# Matches a setting of settings.sh, such as
#   defaults write "$ITERM" HideTab -bool false   # Comment.
# The value is a word in the form that shlex.quote gives it. A quoted one can
# span lines, and has "'" between its parts for each apostrophe.
SETTING = re.compile(
    r"""^(defaults write "\$ITERM" ("[^"]*"|\S+) -(bool|float|int|string) )"""
    r"""((?:'[^']*'|"'"|[^\s'"])+)(.*)$""",
    re.MULTILINE,
)


def read_profile(path):
    """Reads the first profile of a dynamic profile file, as JSON or a property list."""
    data = path.read_bytes()
    try:
        profiles = json.loads(data)["Profiles"]
    except ValueError:
        profiles = plistlib.loads(data)["Profiles"]
    return normalized(profiles[0])


def normalized(value):
    """Returns value in the form that profile.json keeps, so that equals compare equal.

    Floats are rounded to six decimal places, and an opaque color doesn't say
    that it is opaque.
    """
    if isinstance(value, float):
        return round(value, 6)
    if isinstance(value, dict):
        return {
            key: normalized(item)
            for key, item in value.items()
            if (key, item) != ("Alpha Component", 1)
        }
    if isinstance(value, list):
        return [normalized(item) for item in value]
    return value


def as_shell(value, kind):
    """Formats a preference value the way settings.sh writes one of this kind."""
    if kind == "bool":
        return "true" if value else "false"
    return shlex.quote(str(value))


def as_text(value):
    """Formats a value for a person, on one line. None means that there is none."""
    if value is None:
        return "not set"
    if isinstance(value, dict) and "Red Component" in value:
        parts = [value[f"{name} Component"] for name in ("Red", "Green", "Blue")]
        color = "#" + "".join(f"{round(part * 255):02x}" for part in parts)
        alpha = value.get("Alpha Component", 1)
        return color if alpha == 1 else f"{color} at {alpha:.0%}"
    text = value if isinstance(value, str) else json.dumps(value, sort_keys=True, default=str)
    text = " ".join(text.split())
    return text if len(text) <= 40 else f"{text[:37]}..."


def listed_settings():
    """Returns the kind and the value of each setting in settings.sh, as written there."""
    matches = SETTING.finditer(SETTINGS_FILE.read_text())
    return {match[2].strip('"'): (match[3], match[4]) for match in matches}


class InstalledSettings:
    """The settings that iTerm2 has on this Mac.

    profile holds the value in effect of each setting of the Dotfiles profile,
    and installed_profile what it would be after an install. general holds the
    settings outside a profile. opened says whether iTerm2 has ever run here,
    because it stores many general settings by itself when it does.

    iTerm2 leaves a setting out of the profile's file when the parent profile or
    its own defaults have the same value, so those fill the gaps. It publishes
    most of its defaults, but not all. A setting that has no value here is at a
    default that we don't know.
    """

    def __init__(self):
        command = ["defaults", "export", DOMAIN, "-"]
        exported = subprocess.run(command, stdout=subprocess.PIPE, check=True).stdout
        domain = plistlib.loads(exported)
        self.opened = "iTerm Version" in domain
        self.general = {
            key: normalized(value)
            for key, value in domain.items()
            if not key.startswith(IGNORED_PREFIXES) and key not in IGNORED_KEYS
        }

        files = [folder / PROFILE_DEFAULTS for folder in lib.APPLICATIONS]
        found = [plistlib.loads(file.read_bytes()) for file in files if file.is_file()]
        self.defaults = normalized(found[0]) if found else {}
        repository = read_profile(PROFILE_FILE)
        own = read_profile(LIVE_FILE) if LIVE_FILE.exists() else {}
        name = repository["Dynamic Profile Parent Name"]
        parents = [p for p in domain.get("New Bookmarks", []) if p.get("Name") == name]
        self.parent = normalized(parents[0]) if parents else {}
        self.profile = {**self.defaults, **self.parent, **own}
        self.installed_profile = {**self.defaults, **self.parent, **repository}

    def profile_keys(self):
        """Returns the names of the profile settings, sorted.

        That leaves out the keys that are not settings, and settings that have
        no effect because of another one.
        """
        keys = {*self.profile, *self.installed_profile}.difference(IDENTITY_KEYS)
        if not self.profile.get("Use Separate Colors for Light and Dark Mode", True):
            keys = {key for key in keys if not key.endswith(("(Dark)", "(Light)"))}
        if self.profile.get("Custom Directory") == "No":
            keys.discard("Working Directory")
        return sorted(keys)

    def profile_changes(self):
        """Returns the profile settings that an install would change.

        Each has the value that the install would give it, and the value that
        iTerm2 has now. None stands for iTerm2's own default.
        """
        return {
            key: (self.installed_profile.get(key), self.profile.get(key))
            for key in self.profile_keys()
            if self.installed_profile.get(key) != self.profile.get(key)
        }

    def general_changes(self):
        """Returns the settings whose value differs from the one in settings.sh.

        Each has the value there, and the value that iTerm2 has now.
        """
        return {
            key: (listed, self.general[key])
            for key, (kind, listed) in sorted(listed_settings().items())
            if key in self.general and as_shell(self.general[key], kind) != listed
        }

    def new_general(self, snapshot):
        """Returns the settings that settings.sh doesn't have and that changed
        since the snapshot, which must be one that is_baseline accepts.
        """
        listed = listed_settings()
        return {
            key: value
            for key, value in sorted(self.general.items())
            if key not in listed and snapshot["general"].get(key) != value
        }

    def uncaptured(self, snapshot):
        """Returns the names of settings that an install would undo.

        Those are the ones that the install would change and that changed in
        iTerm2 since the snapshot. Without a snapshot, every difference counts,
        except where the profile was never installed.
        """
        if not LIVE_FILE.exists():
            return []
        return [
            key
            for part, changes in (
                ("profile", self.profile_changes()),
                ("general", self.general_changes()),
            )
            for key, (_, value) in changes.items()
            if not snapshot or snapshot[part].get(key) != value
        ]

    def save_as_installed(self, snapshot):
        """Writes the snapshot after an install.

        A setting that settings.sh doesn't list keeps the value it had in the
        previous snapshot, because the install didn't touch it. capture.py can
        then still tell that it changed.
        """
        general = self.general
        if is_baseline(snapshot):
            listed = {key: value for key, value in general.items() if key in listed_settings()}
            general = {**snapshot["general"], **listed}
        self.write_snapshot(general)

    def write_snapshot(self, general):
        """Saves the profile and these general settings for the next comparison."""
        SNAPSHOT_FILE.parent.mkdir(parents=True, exist_ok=True)
        snapshot = {"general": general, "opened": self.opened, "profile": self.profile}
        SNAPSHOT_FILE.write_bytes(plistlib.dumps(snapshot))


def read_snapshot():
    """Returns the settings that write_snapshot saved, or None."""
    return plistlib.loads(SNAPSHOT_FILE.read_bytes()) if SNAPSHOT_FILE.is_file() else None


def is_baseline(snapshot):
    """Says whether the snapshot can show which unlisted general settings changed.

    One from before iTerm2 first ran can't, because it lacks everything that
    iTerm2 stores by itself.
    """
    return snapshot is not None and snapshot["opened"]


def replace_live_file(installer, source):
    """Puts a copy of source where iTerm2 reads the profile, or replaces the link there.

    The copy is moved into place in one step, because iTerm2 watches the folder
    and would drop a profile whose file is missing or incomplete.
    """
    folder = LIVE_FILE.parent
    copy = folder.parent / "dotfiles.json.new"
    return (
        (folder.is_dir() or installer.run("mkdir", "-p", folder))
        and installer.run("cp", source, copy)
        and installer.run("mv", "-f", copy, LIVE_FILE)
    )


def write_profile(values):
    """Puts the values into profile.json, sorted by name. None removes a setting."""
    profile = {**json.loads(PROFILE_FILE.read_text())["Profiles"][0], **values}
    profile = {key: value for key, value in profile.items() if value is not None}
    text = json.dumps({"Profiles": [profile]}, indent=4, sort_keys=True)
    PROFILE_FILE.write_text(f"{text}\n")


def write_settings(values):
    """Puts the values into settings.sh. A new setting gets a line at the end."""
    values = dict(values)

    def updated(match):
        """Returns the setting with its new value, or as it was without one."""
        head, name, kind, old, tail = match.groups()
        key = name.strip('"')
        if key not in values:
            return match[0]
        new = as_shell(values.pop(key), kind)
        # Pads or trims the spaces before the comment so that it stays in its column.
        spaces = len(tail) - len(tail.lstrip(" "))
        padding = " " * max(1, spaces + len(old) - len(new)) if tail else ""
        return f"{head}{new}{padding}{tail.lstrip(' ')}"

    text = SETTING.sub(updated, SETTINGS_FILE.read_text())
    for key, value in values.items():
        kind = TYPE_FLAGS[type(value)]
        name = f'"{key}"' if " " in key else key
        text += (
            f'defaults write "$ITERM" {name} -{kind} {as_shell(value, kind)}'
            "  # Captured from the Settings window. Describe it.\n"
        )
    SETTINGS_FILE.write_text(text)


def print_report(installed):
    """Prints every setting that is not at iTerm2's default, by how it compares."""
    listed = listed_settings()
    repository = read_profile(PROFILE_FILE)
    changes = {**installed.profile_changes(), **installed.general_changes()}
    same, missing, uncertain = {}, {}, {}
    for key in installed.profile_keys():
        value = installed.profile.get(key)
        if key in changes:
            continue
        if key in repository:
            same[key] = value
        elif key not in installed.defaults:
            uncertain[key] = value
        elif value != installed.defaults[key]:
            missing[key] = value
    for key, value in installed.general.items():
        if key not in changes:
            (same if key in listed else uncertain)[key] = value

    different = {
        key: f"{as_text(theirs)} in iTerm2, {as_text(ours)} in the repository"
        for key, (ours, theirs) in changes.items()
    }
    for title, group in (
        ("Different in iTerm2 and the repository", different),
        ("Only in the parent profile, not in the repository", missing),
        ("Not in the repository, and maybe at iTerm2's default, which it doesn't say", uncertain),
        ("The same in both", same),
    ):
        print(f"{title}:{'' if group else ' none'}")
        for key, value in sorted(group.items()):
            print(f"    {key}: {value if group is different else as_text(value)}")


def main():
    """Prints the report, or asks what to capture. Returns the exit status."""
    options = lib.argument_parser(__doc__).parse_args()
    lib.require_macos()
    if not LIVE_FILE.exists():
        sys.exit(f"{LIVE_FILE} does not exist. Run 'python3 iterm2/install.py' first.")
    installed = InstalledSettings()
    if options.dry_run:
        print_report(installed)
        return 0

    profile_changes = installed.profile_changes()
    general_changes = installed.general_changes()
    snapshot = read_snapshot()
    new_general = {}
    if is_baseline(snapshot):
        new_general = installed.new_general(snapshot)
    else:
        lib.report("skip: can't tell yet which settings are new to settings.sh. See README.md.")
    for key, value in new_general.items():
        if type(value) in TYPE_FLAGS:
            general_changes[key] = (None, value)
        else:
            lib.report(f"skip: {key} changed, but settings.sh can't hold a list or a dictionary")
    changes = {**profile_changes, **general_changes}
    chosen = []
    if changes:
        if not checklist.has_terminal():
            sys.exit(f"There is no terminal to ask which to capture: {', '.join(changes)}")
        rows = [
            checklist.Row(key, f"{as_text(ours)} -> {as_text(theirs)}")
            for key, (ours, theirs) in changes.items()
        ]
        title = "Which iTerm2 settings go into the repository? An install can undo the others."
        chosen = checklist.choose(title, rows)
        if chosen is None:
            lib.report("stopped: nothing was captured")
            return 1
    if any(key in profile_changes for key in chosen):
        write_profile({key: profile_changes[key][1] for key in chosen if key in profile_changes})
    if any(key in general_changes for key in chosen):
        write_settings({key: general_changes[key][1] for key in chosen if key in general_changes})
    installed.write_snapshot(installed.general)
    if chosen:
        lib.report(f"captured: {', '.join(chosen)}")
        lib.report(f"Review it with: git -C {lib.REPO} diff iterm2/")
    else:
        lib.report("ok: nothing to capture")
    return 0


if __name__ == "__main__":
    sys.exit(main())
