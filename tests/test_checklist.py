"""Tests of the checklist's keys and layout."""

import curses
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from checklist import ESCAPE, Checklist, Row

SPACE = ord(" ")
ENTER = ord("\n")


class ChecklistTest(unittest.TestCase):
    def setUp(self):
        rows = [Row("jq", "JSON", "installed"), Row("poppler", "PDF"), Row("typst"), Row("uv")]
        self.checklist = Checklist("Which?", rows)

    def press(self, *keys):
        """Presses the keys, and checks that only Enter and Escape end the list."""
        for key in keys:
            self.checklist.press(key)
            self.assertEqual(key in (ENTER, ESCAPE), self.checklist.done)

    def assert_chosen(self, *names):
        """Presses Enter and checks which rows that chooses."""
        self.press(ENTER)
        self.assertEqual(list(names), self.checklist.chosen())

    def test_checked_rows_are_chosen_in_order(self):
        self.press(curses.KEY_DOWN, curses.KEY_DOWN, SPACE, curses.KEY_UP, SPACE)
        self.assert_chosen("poppler", "typst")

    def test_nothing_starts_checked(self):
        self.assert_chosen()

    def test_space_again_unchecks(self):
        self.press(curses.KEY_DOWN, SPACE, SPACE)
        self.assert_chosen()

    def test_escape_cancels(self):
        self.press(curses.KEY_DOWN, SPACE, ESCAPE)
        self.assertIsNone(self.checklist.chosen())

    def test_row_with_a_status_cannot_be_checked(self):
        self.press(SPACE)
        self.assert_chosen()

    def test_cursor_stops_at_the_ends(self):
        self.press(curses.KEY_UP, *[curses.KEY_DOWN] * 9, SPACE)
        self.assert_chosen("uv")

    def test_layout(self):
        self.press(curses.KEY_DOWN, SPACE)
        self.assertEqual(
            [
                "  installed  jq       JSON",
                "> [x]        poppler  PDF",
                "  [ ]        typst    ",
                "  [ ]        uv       ",
            ],
            self.checklist.lines(7)[3:],
        )

    def test_rows_scroll_with_the_cursor(self):
        height = 6
        for keys, first, last, cursor in (
            ([], 1, 2, "jq"),
            ([curses.KEY_DOWN] * 3, 3, 4, "uv"),
            ([curses.KEY_UP], 3, 4, "typst"),
            ([curses.KEY_UP], 2, 3, "poppler"),
        ):
            self.press(*keys)
            self.checklist.scroll(height)
            lines = self.checklist.lines(height)
            self.assertEqual(height, len(lines))
            self.assertIn(f"Rows {first} to {last} of 4.", lines[-1])
            (row,) = [line for line in lines if line.startswith(">")]
            self.assertIn(cursor, row)


if __name__ == "__main__":
    unittest.main()
