# Agent instructions

`README.md` explains the layout and the install scripts. Each directory's `README.md` covers its own
tool. Read `oh-my-posh/AGENTS.md` before changing the prompt theme.

## Where to work

The operator is the person you work for. Their own agent instructions, such as a global `AGENTS.md`
or a file it points to, say who they are.

- **When the operator is Martin Meyer**, work directly on `main` in the main checkout. Do not make a
  worktree, a branch or a pull request. This overrides any general instruction to use them.
- **For anyone else**, or when you can't tell, work in a worktree on a branch and open a pull
  request.

Either way, the changes MUST get a code review before they are pushed. Pushing waits for the
operator's word.

The main checkout often holds the operator's own uncommitted edits. Stage only your own changes, and
leave the rest as they are.

## Changing the scripts

- The Python scripts need Python 3.9 and only its standard library. A new Mac has nothing newer until
  they have run.
- Never edit `iterm2/profile.json` to change this machine. iTerm2 reads a copy, which
  `iterm2/install.py` writes and `iterm2/capture.py` reads back.
- Run `shellcheck -s sh` on a `.sh` script you change, apart from the ones in `zsh/`, which are zsh.
- A script MUST be safe to run again, and `--dry-run` MUST NOT change anything.
- Run the tests with `python3 -m unittest discover tests`. They touch nothing outside a temporary
  directory. Run them under `/usr/bin/python3` too, the oldest Python the repository supports.
- Try a change by hand with `--dry-run` first. `INSTALL_ROOT=<empty directory>` redirects the links,
  but a run would still install Homebrew packages, change macOS settings and the login shell, restart
  `gpg-agent`, and write `git/host` and `.claude/settings.local.json` in the clone.
- Never install from a worktree. The links in the home directory would lead into it, and they would
  break when it is removed.
- Update the README that describes a script in the same commit as the script.
- This repository is public. Do not commit secrets or anything private about a machine.
