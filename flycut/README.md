# Flycut

[Flycut](https://github.com/TermiT/Flycut) keeps a history of what you copied,
and pastes older entries with Shift+Command+V.

`flycut/install.py` installs it from the App Store with
[mas](https://github.com/mas-cli/mas), which it gets from Homebrew. It is the
only app here that comes from the App Store. Before you run the script, sign in
to the App Store app. `mas` asks for the password of your Mac, and the App Store
may ask for the one of your Apple Account. An existing copy in `/Applications` or
`~/Applications` is left alone.

```
brew install mas
mas get 442160987
open -a Flycut
```

Turn on "Launch Flycut on login" in Flycut's Preferences, which open from its
icon in the menu bar. macOS lets only Flycut itself turn that on, so the script
opens Flycut and reminds you. Once the option is on, a later run says so.
