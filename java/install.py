"""Links the JDKs that Homebrew installed into ~/Library/Java/JavaVirtualMachines,
where macOS and its apps look for them. See README.md beside it.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import lib

JVMS = lib.ROOT / "Library/Java/JavaVirtualMachines"


def find_jdks(brew):
    """Returns the JDK of each openjdk formula that is installed, by formula name.

    The paths go through Homebrew's opt directory, so they survive an upgrade.
    An alias such as openjdk@27 leads to the same JDK as openjdk, and is left
    out.
    """
    jdks = {}
    found = set()
    for formula in sorted((Path(brew).parent.parent / "opt").glob("openjdk*")):
        jdk = formula / "libexec/openjdk.jdk"
        if jdk.is_dir() and jdk.resolve() not in found:
            found.add(jdk.resolve())
            jdks[formula.name] = jdk
    return jdks


def main():
    """Links each JDK. Returns the exit status."""
    installer = lib.Installer(lib.argument_parser(__doc__).parse_args().dry_run)
    lib.require_macos()
    jdks = find_jdks(installer.brew) if installer.brew else {}
    if not jdks:
        lib.report("skip: Homebrew has not installed a JDK")
    for formula, jdk in jdks.items():
        installer.link(jdk, JVMS / f"{formula.replace('@', '-')}.jdk")
    return installer.exit_status


if __name__ == "__main__":
    sys.exit(main())
