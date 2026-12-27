"""Links ~/.config/git to this directory, where git reads config as its global
configuration and ignore as its global ignore file. Links git/host to the
identity file for this machine, or writes one when there is none. Installs git
and delta, the pager that config names, with Homebrew. See README.md beside it.
"""

import os
import pwd
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import lib

# git/config includes this file. It holds the identity of this machine.
HOST_FILE = lib.REPO / "git/host"

IDENTITY = """\
; This machine's git identity, written by git/install.py because
; git/host-{host} does not exist. It is gitignored, and git/install.py
; never overwrites it, so edit it in place. To track it instead, move it
; to git/host-{host}.
;
; useConfigOnly makes git refuse to commit without user.email, rather
; than make one up from the login and host name.

[user]
    name = "{name}"
{key}
    useConfigOnly = true
"""

UNSIGNED = """
; No single gpg key with a signing subkey was found, so commits go
; unsigned. See gpg/README.md to create a key.
[commit]
    gpgsign = false
"""


def short_host_name():
    """Returns the machine's short host name, in lowercase.

    On macOS that is the local host name, which stays put when a network hands
    the machine another.
    """
    name = ""
    if lib.MACOS:
        command = ["scutil", "--get", "LocalHostName"]
        name = subprocess.run(command, capture_output=True, text=True).stdout.strip()
    return (name or os.uname().nodename.split(".")[0]).lower()


def full_name():
    """Returns the full name of the account, or its login without one."""
    account = pwd.getpwuid(os.getuid())
    return account.pw_gecos.split(",")[0] or account.pw_name


def signing_identity():
    """Returns the email address and signing key of the only usable secret key.

    The email address is that of the key's first user ID. The signing key is
    the fingerprint of the newest signing key or subkey whose secret part is on
    this machine. Returns None when gpg has no such key, or several.
    """
    if not shutil.which("gpg"):
        return None
    listing = subprocess.run(
        ["gpg", "--list-secret-keys", "--with-colons"],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        encoding="utf-8",
        errors="replace",
    ).stdout
    keys = 0
    email = fingerprint = None
    signs = False
    for line in listing.splitlines():
        # gpg's doc/DETAILS file numbers these fields from 1. The validity is
        # field 2, the user ID or fingerprint 10, the capabilities 12, and
        # field 15 is "#" when the secret part is elsewhere.
        fields = line.split(":") + [""] * 15
        record = fields[0]
        # Disabled, expired, invalid and revoked keys do not count.
        usable = not set(fields[1]) & set("deir")
        if record == "sec" and usable:
            keys += 1
        if record in ("sec", "ssb"):
            signs = usable and "s" in fields[11] and fields[14] != "#"
        elif record == "fpr" and signs:
            fingerprint = fields[9]
            signs = False
        elif record == "uid" and usable and not email:
            address = re.search("<([^>]+)>", fields[9])
            email = address and address.group(1)
    return (email, fingerprint) if keys == 1 and email and fingerprint else None


def identity(host):
    """Returns the text of an identity file for this account."""
    found = signing_identity()
    if found:
        key = f"    email = {found[0]}\n    signingkey = {found[1]}!"
    else:
        key = ";   email = you@example.com"
    name = re.sub(r'([\\"])', r"\\\1", full_name())
    return IDENTITY.format(host=host, name=name, key=key) + ("" if found else UNSIGNED)


def install_identity(installer):
    """Links git/host to this machine's identity file, or writes git/host."""
    host = short_host_name()
    tracked = lib.REPO / f"git/host-{host}"
    if tracked.is_file():
        installer.link(tracked, HOST_FILE)
        return
    if HOST_FILE.exists():
        lib.report(f"ok: {HOST_FILE} exists, and git/host-{host} does not")
        return
    # A link whose target is gone is replaced like a missing file.
    if HOST_FILE.is_symlink() and not installer.run("rm", HOST_FILE):
        return
    if installer.dry_run:
        lib.report(f"would write: {HOST_FILE}")
        return
    lib.report(f"write: {HOST_FILE}")
    HOST_FILE.write_text(identity(host), encoding="utf-8")


def main():
    """Links the configuration and installs git. Returns the exit status."""
    installer = lib.Installer(lib.argument_parser(__doc__).parse_args().dry_run)
    installer.link(lib.REPO / "git", lib.ROOT / ".config/git")
    install_identity(installer)
    installer.install_formulas("git", "git-delta")
    return installer.exit_status


if __name__ == "__main__":
    sys.exit(main())
