# Homebrew packages

There are a number of basic software bits you should install first. Let's start
with Homebrew and things installable by Homebrew. This is mostly for macOS
for obvious reasons. Maybe later I'll add sections for linux distros.

The packages come in five lists:

- `brew/leaves.txt` holds the basics, which you MUST install.
- `brew/extras.txt` holds fun extras, which you SHOULD install.
- `brew/devtools.txt` holds software development tools, desktop apps such as
  Docker Desktop among them, which you MAY install.
- `brew/devtools-exotic.txt` holds development tools needed less often, which
  you MAY install.
- `brew/apps.txt` holds the other desktop apps, which you MAY install.

A tool with a directory of its own, such as tmux or Hammerspoon, is not in these
lists. The script in its directory installs it. `zsh/install.py` also installs
the Oh My Posh prompt and the Meslo Nerd Font. Java is the exception.
`brew/devtools.txt` has the JDKs, and `java/install.py` only links them.

`brew/install.py` installs Homebrew when it is missing, and then every list. Use
`--only` to install some of them, as in
`python3 brew/install.py --only leaves,extras`. It runs only on macOS, and skips
itself elsewhere.

```
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

cat brew/leaves.txt | xargs brew install
cat brew/extras.txt | xargs brew install
cat brew/devtools.txt | xargs brew install
cat brew/devtools-exotic.txt | xargs brew install
cat brew/apps.txt | xargs brew install
```
