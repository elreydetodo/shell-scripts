"""Lets background Claude Code sessions edit this clone directly, through its
.claude/settings.local.json. See README.md beside it.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import lib

SETTINGS_FILE = lib.REPO / ".claude/settings.local.json"


def main():
    """Adds the setting to the file. Returns the exit status."""
    options = lib.argument_parser(__doc__).parse_args()
    settings = json.loads(SETTINGS_FILE.read_text()) if SETTINGS_FILE.is_file() else {}
    worktree = settings.setdefault("worktree", {})
    if worktree.get("bgIsolation") == "none":
        lib.report(f"ok: {SETTINGS_FILE} has the setting")
        return 0
    if options.dry_run:
        lib.report(f"would write: {SETTINGS_FILE}")
        return 0
    lib.report(f"write: {SETTINGS_FILE}")
    worktree["bgIsolation"] = "none"
    SETTINGS_FILE.parent.mkdir(exist_ok=True)
    SETTINGS_FILE.write_text(json.dumps(settings, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
