"""Installs gnupg and pinentry-mac with Homebrew, points gpg-agent at the macOS
passphrase dialog that pinentry-mac shows, and sets how long it remembers a
passphrase. See README.md beside it.

Each setting that gpg-agent.conf lacks is appended. A setting already there,
with any value, is left alone. The file is backed up before it changes.
"""

import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import lib

CONF = lib.ROOT / ".gnupg/gpg-agent.conf"


def main():
    """Appends the missing settings. Returns the exit status."""
    installer = lib.Installer(lib.argument_parser(__doc__).parse_args().dry_run)
    lib.require_macos()

    installer.install_formulas("gnupg", "pinentry-mac")
    if installer.exit_status:
        return installer.exit_status
    pinentry = shutil.which("pinentry-mac")
    if not pinentry and not installer.dry_run:
        lib.report("skip: pinentry-mac is not installed")
        return 0

    settings = {
        "pinentry-program": pinentry or "<path to pinentry-mac>",
        "default-cache-ttl": "3600",
        "max-cache-ttl": "28800",
    }
    text = CONF.read_text() if CONF.is_file() else ""
    present = {line.split()[0] for line in text.splitlines() if line.strip()}
    missing = [f"{name} {value}" for name, value in settings.items() if name not in present]
    if not missing:
        lib.report(f"ok: {CONF} has every setting")
        return 0

    if not CONF.parent.is_dir() and not installer.run("mkdir", "-m", "700", CONF.parent):
        return installer.exit_status
    if CONF.is_file() and not installer.run("cp", "-p", CONF, lib.backup_path(CONF)):
        return installer.exit_status
    for setting in missing:
        lib.report(f"{'would append' if installer.dry_run else 'append'} to {CONF}: {setting}")
    if installer.dry_run:
        return 0
    with CONF.open("a") as file:
        # A last line without a newline gets one, so that the settings start on
        # a line of their own.
        if text and not text.endswith("\n"):
            file.write("\n")
        file.writelines(f"{setting}\n" for setting in missing)
    if shutil.which("gpgconf"):
        installer.run("gpgconf", "--kill", "gpg-agent")
    return installer.exit_status


if __name__ == "__main__":
    sys.exit(main())
