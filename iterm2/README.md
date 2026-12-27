# iTerm2

[iTerm2](https://iterm2.com/) is the terminal we use. `iterm2/install.py`
installs it with Homebrew, unless it is already in `/Applications` or
`~/Applications`. Two files in `iterm2/` hold its settings.

`profile.json` is a
[dynamic profile](https://iterm2.com/documentation-dynamic-profiles.html)
named "Dotfiles". It holds only the settings that differ from iTerm2's
defaults, and takes the rest from the profile named "Default".

`settings.sh` applies the settings that live outside a profile, and makes
Dotfiles the default profile for new windows. Each setting has a comment
saying what it does. iTerm2 reads these when it starts, so restart it after
running the script.

## From the repository to iTerm2

`iterm2/install.py` copies `profile.json` to where iTerm2 reads it, and runs
`settings.sh`. Run it again after a `git pull` that changes either file.

The profile is a copy because iTerm2 saves changes from its Settings window to
the file it reads. With a link, those changes would land in this repository
unasked, in iTerm2's own form.

The script stops when it would overwrite a setting that you changed in iTerm2
and haven't captured. To tell, it remembers what iTerm2 had after the last
install, in `~/Library/Caches/dotfiles/iterm2.plist`. Without that file, it stops
for every difference. The first install on a machine doesn't stop, and replaces
the settings that `settings.sh` lists.

To do the same by hand:

```
mkdir -p ~/Library/Application\ Support/iTerm2/DynamicProfiles
cp iterm2/profile.json ~/Library/Application\ Support/iTerm2/DynamicProfiles/dotfiles.json
sh iterm2/settings.sh
```

## From iTerm2 to the repository

To change a setting for every machine, change it in iTerm2's Settings window,
then capture it:

```
python3 iterm2/capture.py
git diff iterm2/
```

`capture.py` lists each setting whose value in iTerm2 differs from the
repository, with both values. Press Space to check the ones to keep and Enter to
write them. The next install resets the ones you didn't check, where one of the
two files has them. Escape cancels, and decides nothing.

- A profile setting goes into `profile.json`. That includes one that you turned
  back to iTerm2's default, because the "Default" profile of another machine may
  have a different value. iTerm2 doesn't publish every default. Without one, the
  list shows `not set`, and capturing removes the setting from the file.
- A general setting goes into `settings.sh`. One that the file doesn't have yet
  gets a line at the end, and you write its comment. iTerm2 stores many of these
  by itself, so the list has only the ones that changed since the last install.
  That takes an install or a completed `capture.py` from after iTerm2 first ran.
  Until then, the script says that it can't tell, and `--dry-run` shows them all.
- A general setting that is a list or a dictionary, such as the global key map,
  doesn't fit in `settings.sh`. The script says which ones changed, and leaves
  them to you.

The profile takes the settings it doesn't have from the profile named "Default".
Changes to "Default" itself stay on the machine, and `capture.py` usually doesn't
offer them. The exception is a setting that `profile.json` has and that iTerm2
left out of its own file, which it does while "Default" has the same value.
Changing that one in "Default" changes Dotfiles too, so `capture.py` lists it.

`python3 iterm2/capture.py --dry-run` changes nothing. It prints every setting
that isn't at iTerm2's default, and says how each one compares with the
repository. iTerm2 publishes defaults for most profile settings, but not for
the general ones, so some of those may be at their default.

## Moving a machine off the link

The profile used to be a link into this repository. `iterm2/install.py` runs
`iterm2/migrate.py` when it finds that link. It replaces the link with a copy, and
then shows the settings that only this machine has, as `capture.py` does.

On a machine where iTerm2 has rewritten `profile.json`, git refuses to pull over
the change. Keep that version as a dated backup first. `migrate.py` finds the
backup and takes this machine's settings from it:

```
cp iterm2/profile.json iterm2/profile.json-$(date +%Y%m%d)
git checkout iterm2/profile.json
git pull
python3 iterm2/install.py
```
