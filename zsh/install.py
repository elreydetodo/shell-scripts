"""Links ~/.zshrc to zshrc, installs zsh and the Oh My Posh prompt with Homebrew,
and installs Oh My Zsh. On macOS it also installs the Meslo Nerd Font, which the
prompt draws its icons from. See README.md beside it.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import lib

OH_MY_ZSH = lib.ROOT / ".oh-my-zsh"
OH_MY_ZSH_INSTALLER = "https://raw.githubusercontent.com/ohmyzsh/ohmyzsh/master/tools/install.sh"
P10K = OH_MY_ZSH / "custom/themes/powerlevel10k"
P10K_REPOSITORY = "https://github.com/romkatv/powerlevel10k.git"

# The installs below ignore the global git configuration. Once git/install.py
# has linked it, it rewrites GitHub URLs to SSH, which needs a key GitHub knows.
NO_GIT_CONFIG = {"GIT_CONFIG_GLOBAL": "/dev/null"}


def install_oh_my_zsh(installer):
    """Installs Oh My Zsh unless its directory exists."""
    if OH_MY_ZSH.is_dir():
        lib.report(f"ok: {OH_MY_ZSH} exists")
        return
    installer.run_download(
        "the Oh My Zsh installer",
        OH_MY_ZSH_INSTALLER,
        "sh",
        "",
        "--keep-zshrc",
        "--unattended",
        ZSH=str(OH_MY_ZSH),
        **NO_GIT_CONFIG,
    )


def install_p10k(installer):
    """Clones powerlevel10k into the Oh My Zsh themes unless it is there.

    Without Oh My Zsh it does nothing. The clone would create the directory of
    Oh My Zsh, and the next run would take that for an installed one.
    """
    if P10K.is_dir():
        lib.report(f"ok: {P10K} exists")
        return
    if not installer.dry_run and not OH_MY_ZSH.is_dir():
        lib.report("skip: powerlevel10k needs Oh My Zsh, which is not installed")
        return
    variables = [f"{name}={value}" for name, value in NO_GIT_CONFIG.items()]
    installer.run("env", *variables, "git", "clone", "--depth=1", P10K_REPOSITORY, P10K)


def main():
    """Links the configuration and installs what it uses. Returns the exit status."""
    parser = lib.argument_parser(__doc__)
    parser.add_argument(
        "--p10k", action="store_true", help="also install powerlevel10k, the fallback prompt"
    )
    options = parser.parse_args()
    installer = lib.Installer(options.dry_run)
    installer.link(lib.REPO / "zsh/zshrc", lib.ROOT / ".zshrc")
    installer.install_formulas("zsh", "oh-my-posh")
    if lib.MACOS:
        installer.install_cask("font-meslo-lg-nerd-font")
    install_oh_my_zsh(installer)
    if options.p10k:
        install_p10k(installer)
    return installer.exit_status


if __name__ == "__main__":
    sys.exit(main())
