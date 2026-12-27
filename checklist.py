"""A list with checkboxes, drawn in the terminal.

Like lib.py, it needs Python 3.9 or later and nothing outside the standard
library.
"""

import contextlib
import curses
import os
import sys
from typing import NamedTuple

HELP = "Space checks a row, Enter accepts the checked ones, Escape cancels."
ENTER = (curses.KEY_ENTER, ord("\n"), ord("\r"))
ESCAPE = 27


class Row(NamedTuple):
    """One line of a checklist. A row with a status shows it instead of a
    checkbox, and can't be checked."""

    name: str
    description: str = ""
    status: str = ""


class Checklist:
    """The rows, which of them are checked, and which ones the screen shows.

    done turns true when the person accepts or cancels.
    """

    def __init__(self, title, rows):
        self.title = title
        self.rows = rows
        self.checked = set()
        self.cursor = 0
        self.top = 0
        self.done = False
        self.cancelled = False

    def press(self, key):
        """Handles one key."""
        if key == ESCAPE:
            self.done = self.cancelled = True
        elif key in ENTER:
            self.done = True
        elif key == curses.KEY_UP:
            self.cursor = max(self.cursor - 1, 0)
        elif key == curses.KEY_DOWN:
            self.cursor = min(self.cursor + 1, len(self.rows) - 1)
        elif key == ord(" ") and not self.rows[self.cursor].status:
            self.checked ^= {self.cursor}

    def chosen(self):
        """Returns the names of the checked rows, or None after a cancel."""
        if self.cancelled:
            return None
        return [row.name for i, row in enumerate(self.rows) if i in self.checked]

    def visible_rows(self, height):
        """Returns how many rows fit on a screen of this height.

        The title, the help and an empty line come first. When the rows don't
        all fit, a line below them says so.
        """
        room = height - 3
        return len(self.rows) if len(self.rows) <= room else max(room - 1, 1)

    def scroll(self, height):
        """Scrolls just enough to have the cursor on a screen of this height."""
        visible = self.visible_rows(height)
        self.top = min(max(self.top, self.cursor - visible + 1), self.cursor)

    def lines(self, height):
        """Returns the lines to show on a screen of this height."""
        end = self.top + self.visible_rows(height)
        names = max(len(row.name) for row in self.rows)
        boxes = max(3, *(len(row.status) for row in self.rows))
        lines = [self.title, HELP, ""]
        for i, row in enumerate(self.rows[self.top : end], self.top):
            box = row.status or ("[x]" if i in self.checked else "[ ]")
            pointer = ">" if i == self.cursor else " "
            lines.append(f"{pointer} {box:<{boxes}}  {row.name:<{names}}  {row.description}")
        if end - self.top < len(self.rows):
            shown = f"Rows {self.top + 1} to {end} of {len(self.rows)}."
            lines.append(f"{shown} The arrow keys scroll.")
        return lines

    def show(self, screen):
        """Draws the list and handles keys until the person is done."""
        with contextlib.suppress(curses.error):  # Some terminals can't hide the cursor.
            curses.curs_set(0)
        # Keys typed before the list was there are not an answer to it.
        curses.flushinp()
        while not self.done:
            height, width = screen.getmaxyx()
            self.scroll(height)
            screen.erase()
            for y, line in enumerate(self.lines(height)[:height]):
                screen.addnstr(y, 0, line, width - 1)
            screen.refresh()
            self.press(screen.getch())


def has_terminal():
    """Tells whether there is a person at a terminal to ask."""
    return sys.stdin.isatty() and sys.stdout.isatty()


def choose(title, rows):
    """Shows the rows as a checklist.

    Returns the names of the checked ones, or None when the person cancels.
    """
    # Without this, curses waits a second to see whether Escape starts a longer
    # sequence, such as an arrow key.
    os.environ.setdefault("ESCDELAY", "25")
    checklist = Checklist(title, rows)
    curses.wrapper(checklist.show)
    return checklist.chosen()
