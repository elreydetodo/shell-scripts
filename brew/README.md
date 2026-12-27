# Homebrew packages

There are a number of basic software bits you should install first. Let's start
with Homebrew and things installable by Homebrew. This is mostly for macOS
for obvious reasons. Maybe later I'll add sections for linux distros.

The packages come in four lists:

- `brew/leaves.txt` holds the basics, which you MUST install.
- `brew/extras.txt` holds fun extras, which you SHOULD install.
- `brew/devtools.txt` holds software development tools, desktop apps such as
  Docker Desktop among them, which you MAY install. Each has a description.
- `brew/apps.txt` holds the other desktop apps, which you MAY install.

A tool with a directory of its own, such as tmux or Hammerspoon, is not in these
lists. The script in its directory installs it. `zsh/install.py` also installs
the Oh My Posh prompt and the Meslo Nerd Font. Java is the exception.
`brew/devtools.txt` has the JDKs, and `java/install.py` only links them.

`brew/install.py` installs Homebrew when it is missing, and then the lists. Use
`--only` to install some of them, as in
`python3 brew/install.py --only leaves,extras`. It runs only on macOS, and skips
itself elsewhere.

For the development tools it shows a list with checkboxes, where nothing is
checked at first. Move with the arrow keys and press Space to check a tool. Enter
installs the checked tools, and Escape installs none. A tool that Homebrew has
already installed is marked `installed` and can't be checked. To pick more tools
later, run `python3 brew/install.py --only devtools` again. After a JDK, run
`python3 java/install.py` too. When there is no terminal to ask on, the script
skips the development tools and says so.

```
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

cat brew/leaves.txt | xargs brew install
cat brew/extras.txt | xargs brew install
cat brew/apps.txt | xargs brew install

# Pick the development tools you want from brew/devtools.txt
brew install gh jq
```
