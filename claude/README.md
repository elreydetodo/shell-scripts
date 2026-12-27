# Claude Code

By default, a background [Claude Code](https://code.claude.com/docs) session
can't edit files in the main checkout. It has to work in a worktree instead.
`AGENTS.md` tells agents to work in the main checkout for Martin, so on his
machines that check has to be off.

`claude/install.py` turns it off for this clone. It sets `worktree.bgIsolation`
to `none` in `.claude/settings.local.json`, and leaves any other setting in that
file alone. Git ignores the file, so nobody else's clone is affected.

The script is off by default. Run it on its own, or with the rest:

```
python3 claude/install.py
python3 install.py --with claude
```

To do the same by hand, put this in `.claude/settings.local.json`:

```json
{
  "worktree": {
    "bgIsolation": "none"
  }
}
```
