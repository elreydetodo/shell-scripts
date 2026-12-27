# Introduction

This repository contains all of my basic shell and software configuration
scripts. My goal is to facilitate rapid system setup and configuration
consistency across every computer I use and support.

Nothing in this repository is specific to one person except the
`git/host-<name>` files, which hold the name, email address and GPG key that git
signs commits with on one machine each. Most of them are mine. Everything else
is shared. On any other machine, `git/install.py` writes an identity from the
account and its GPG key instead, and the rest applies unmodified.

Anyone can clone this repo, run the install script, and get up and running
within 5 minutes (estimated). The clone does not have to live in
`~/src/shell-scripts/`. The setup symlinks what it needs into `~`, so the repo
itself can sit anywhere. It MUST stay where it was when the links were made.

The basic configurations here are designed for macOS, but effort has been made
everywhere to ensure support for GNU/Linux too. If you find anything that 
doesn't also work on linux, please submit a pull request. The most difficult 
thing in this regard has been using the gnu utilities for basic commands because
the command names are all prefixed with a "g" when installed via Homebrew.
Since these scripts are used to bootstrap a shell, I can't depend on "find" 
pointing to the correct one because the OMZ plugin that does that for me won't
have loaded yet. Homebrew won't do that on its own readily.

# Installing

Each directory holds the files of one tool and an `install.py` that sets the tool
up. Run the scripts from the top of the clone. Every script takes `--dry-run`,
which prints what it would do without changing anything, and `--help`.

The scripts need Python 3.9 or later. On macOS it comes with Apple's Command
Line Tools, which also provide the `git` that makes the clone. Where they are
missing, `xcode-select --install` installs them.

Most scripts also install their tool with Homebrew, when Homebrew is there and
the tool is not. They leave an app that is already in `/Applications` or
`~/Applications` alone, because Homebrew refuses to install over an app
installed by hand. Without Homebrew, a script says so and carries on.

These scripts run by default, in this order:

- `python3 brew/install.py` installs Homebrew and the packages in its lists, and
  asks which development tools to add. macOS only. See
  [brew/README.md](brew/README.md).
- `python3 java/install.py` links the JDKs from Homebrew to where macOS looks for
  them. macOS only. See [java/README.md](java/README.md).
- `python3 zsh/install.py` links `~/.zshrc` and installs Oh My Zsh. On macOS it
  also makes the zsh from Homebrew the login shell. See
  [zsh/README.md](zsh/README.md).
- `python3 gpg/install.py` points gpg-agent at the macOS passphrase dialog. macOS
  only. See [gpg/README.md](gpg/README.md).
- `python3 git/install.py` links `~/.config/git`. See [git/README.md](git/README.md).
- `python3 editorconfig/install.py` links `~/.editorconfig`. See
  [editorconfig/README.md](editorconfig/README.md).
- `python3 tmux/install.py` links `~/.config/tmux`. See
  [tmux/README.md](tmux/README.md).
- `python3 nvim/install.py` links `~/.config/nvim`. See
  [nvim/README.md](nvim/README.md).
- `python3 sublime/install.py` links the Sublime Text settings. macOS only. See
  [sublime/README.md](sublime/README.md).
- `python3 iterm2/install.py` copies the iTerm2 profile and applies its other
  settings. It stops when iTerm2 has changes that aren't in this clone. macOS
  only. See [iterm2/README.md](iterm2/README.md).
- `python3 macos/install.py` links the Cocoa key bindings and turns off the Mission
  Control hotkeys on Control+arrow. macOS only. See
  [macos/README.md](macos/README.md).
- `python3 hammerspoon/install.py` links `~/.hammerspoon/init.lua` and opens
  Hammerspoon, which then starts at login. macOS only. See
  [hammerspoon/README.md](hammerspoon/README.md).
- `python3 flycut/install.py` installs Flycut from the App Store. macOS only. See
  [flycut/README.md](flycut/README.md).

These are off by default:

- `python3 zsh/install.py --p10k` also installs powerlevel10k, the fallback prompt.
  See [zsh/README.md](zsh/README.md).
- `python3 vim/install.py` links `~/.vimrc` and creates `~/.vim/undo`. See
  [vim/README.md](vim/README.md).
- `python3 karabiner/install.py` links the Karabiner-Elements rules. macOS only. See
  [karabiner/README.md](karabiner/README.md).
- `python3 claude/install.py` lets background Claude Code sessions edit this
  clone. See [claude/README.md](claude/README.md).

A script marked "macOS only" skips itself on other systems.

`python3 install.py` runs every script of the first list, in order. Its options name
directories, plus `p10k` for the powerlevel10k option of `zsh/install.py`.
`--with` adds items from the second list, `--exclude` skips items, and `--only`
runs just the items it names, whether or not they are off by default. Separate
the names with commas:

```
python3 install.py --with vim
python3 install.py --exclude iterm2,sublime
python3 install.py --only git,tmux
```

`--list` prints the items, and `--dry-run` hands the option on to every script.

The scripts are safe to run again. A link that already points at the right file
is left alone. A link to anything else in this clone is replaced, even a
dangling one to a file that has moved. Anything else in the way is moved aside
to `<name>-yyyyMMdd`, with a letter added when that name is taken.

Some steps need a person, so the scripts leave them to you:

- Set the terminal's font to a Meslo Nerd Font, as described in
  [zsh/README.md](zsh/README.md).
- Create a GPG key, as described in [gpg/README.md](gpg/README.md).
- Check the name, email address and signing key in `git/host`, as
  described in [git/README.md](git/README.md).
- Turn on Hammerspoon's Accessibility permission, as described in
  [hammerspoon/README.md](hammerspoon/README.md).
- Sign in to the App Store before the scripts run, and turn on Flycut's login
  option afterwards, as described in [flycut/README.md](flycut/README.md).
- Turn on the Karabiner-Elements rules, as described in
  [karabiner/README.md](karabiner/README.md).

Each directory's README describes its script and gives the commands to do the
same by hand. Run them from the top of the clone.
