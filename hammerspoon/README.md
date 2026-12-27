# Hammerspoon

`hammerspoon/init.lua` gives the cursor key behavior of
[macos/](../macos/README.md) through
[Hammerspoon](https://www.hammerspoon.org/), for apps that never consult
`DefaultKeyBinding.dict`. Its header comment explains which apps those are.
It holds the same rules as `karabiner/rules.json`, and a machine runs one or
the other. Hammerspoon needs no driver, only the Accessibility permission.
`hammerspoon/install.py` links the file.

```
mkdir -p ~/.hammerspoon
ln -Fis $(pwd)/hammerspoon/init.lua ~/.hammerspoon/
```

`hammerspoon/install.py` also installs Hammerspoon with Homebrew, unless it is
already in `/Applications` or `~/Applications`, and opens it. Turn on its
Accessibility permission in System Settings, under Privacy & Security.

`init.lua` makes Hammerspoon start at login. It turns on the same option as
"Launch Hammerspoon at login" in Hammerspoon's Preferences, so the two always
agree. To stop it from starting, change `init.lua`, because the file turns the
option on again each time Hammerspoon loads it.
