# Setup ZSH

ZSH is the coolest thing since git. Especially when you have a good plugin
manager and theme. We use [Oh My Zsh](https://ohmyz.sh/) with the
[Oh My Posh](https://ohmyposh.dev) prompt in `oh-my-posh/`, which
`zsh/install.py` installs. Where Oh My Posh is not installed, `zsh/zshrc` falls
back to [powerlevel10k](https://github.com/romkatv/powerlevel10k) with
`zsh/p10k.zsh`, and to the `agnoster` theme when powerlevel10k is not installed
either.

`zsh/install.py` does the steps below, and installs zsh and Oh My Posh with
Homebrew before Oh My Zsh. It installs powerlevel10k only with `--p10k`,
because a machine with Oh My Posh never loads it. `python3 install.py` passes that
option when `p10k` is named with `--with` or `--only`.

On macOS the script also makes the zsh from Homebrew your login shell, because
the one in macOS is usually older. That takes two changes, which `sudo` asks your
password for. It adds the shell to `/etc/shells`, which lists the shells that an
account can use, and then switches your account to it. A second run finds both
done and doesn't ask.

```
brew install zsh oh-my-posh

# Use Homebrew's zsh as the login shell. "chsh -s /bin/zsh" goes back.
echo "$(brew --prefix)/bin/zsh" | sudo tee -a /etc/shells
chsh -s "$(brew --prefix)/bin/zsh"

# Symlink rc files
ln -Fis $(pwd)/zsh/zshrc ~/.zshrc

# Install OMZ
sh -c \
    "$(curl -fsSL https://raw.githubusercontent.com/ohmyzsh/ohmyzsh/master/tools/install.sh)" \
    "" \
    --keep-zshrc \
    --unattended

# Install powerlevel10k
git clone \
    --depth=1 \
    https://github.com/romkatv/powerlevel10k.git \
    "${ZSH_CUSTOM:-$HOME/.oh-my-zsh/custom}/themes/powerlevel10k"

# Restart ZSH
exec zsh -l
```

The prompt draws Nerd Font icons, so the terminal MUST use a Nerd Font.
`zsh/install.py` installs the Meslo family on macOS, and
[oh-my-posh/README.md](../oh-my-posh/README.md) says which member to pick.

`zsh/zshrc` also sources `~/.zsh-local-extras-early.sh` before Oh My Zsh loads,
and `~/.zsh-local-extras-late.sh` at the very end. Neither is in this
repository. They hold settings for one machine, and each is skipped when it
does not exist.
