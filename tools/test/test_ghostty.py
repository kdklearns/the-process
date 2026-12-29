"""nvim in a terminal like Ghostty, which sends some keys in another way than tmux and can show pictures.

tmux can't be asked to do that, so this is a small terminal of its own: it answers what nvim asks
at the start, and passes on what is typed. What nvim draws is only searched for pictures.
"""

import base64
import fcntl
import hashlib
import os
import pty
import re
import select
import struct
import termios
import threading
import time

from harness import TestCase, Terminal

ROWS, COLUMNS = 50, 170
PIXEL = ("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")


class Ghostty(Terminal):
    """keys: how it sends the ones that a plain terminal can't tell apart, like Ctrl+/ and Ctrl+_"""

    def __init__(self, project, command, keys):
        self.project, self.typed, self.last = project, command, ""
        self.kitty, self.drawn, self.answered = keys == "kitty", b"", 0
        self.process, self.window = pty.fork()
        if self.process == 0:
            os.chdir("/")
            time.sleep(0.2)  # until it has a size
            os.execvpe("bash", ["bash", "-c", f"{project.root}/tools/bin/{command}"], project.env)
        fcntl.ioctl(self.window, termios.TIOCSWINSZ, struct.pack("HHHH", ROWS, COLUMNS, COLUMNS * 9, ROWS * 20))
        threading.Thread(target=self.follow, daemon=True).start()

    def follow(self):
        """Read what nvim draws, and answer its questions."""
        while True:
            try:
                if select.select([self.window], [], [], 0.1)[0]:
                    self.drawn += os.read(self.window, 65536)
            except (OSError, ValueError):
                return
            questions = re.findall(rb"\x1b\[\?u|\x1b\[0?c|\x1b_G[^;\x1b]*a=q[^;\x1b]*", self.drawn)
            for question in questions[self.answered:]:
                if question == b"\x1b[?u":  # do you know the kitty keyboard protocol?
                    answer = b"\x1b[?0u" if self.kitty else b""
                elif question.endswith(b"c"):  # what are you?
                    answer = b"\x1b[?62;22c"
                else:  # can you show pictures?
                    answer = b"\x1b_Gi=" + re.search(rb"i=(\d+)", question)[1] + b";OK\x1b\\"
                os.write(self.window, answer)
            self.answered = len(questions)

    def press(self, *keys):
        for key in keys:
            if key.startswith("C-") and self.kitty:
                sent = b"\x1b[%d;5u" % ord(key[2])
            elif key.startswith("C-"):
                sent = {"/": b"\x1f", "_": b"\x1f", "6": b"\x1e"}.get(key[2]) or bytes([ord(key[2]) & 31])
            elif key == "Escape":
                sent = b"\x1b[27u" if self.kitty else b"\x1b"
            else:
                sent = key.encode()
            os.write(self.window, sent)

    def type(self, text, enter=True):
        os.write(self.window, text.encode() + b"\r" * enter)

    def mouse(self, button, column, row, ends="Mm"):
        for end in ends:
            os.write(self.window, b"\x1b[<%d;%d;%d%s" % (button, column, row, end.encode()))

    def screen(self, colours=False):
        """What the window with the cursor shows, for when a test fails"""
        return self.ask_nvim("expand('%:t') .. ', ' .. mode(1) .. \"\\n\" .. join(getline('w0', 'w$'), \"\\n\")")

    def pictures(self):
        """What happened to pictures since the last time: 'png', ('at', row, height) or 'gone'"""
        found = []
        for row, keys, data in re.findall(rb"(?:\x1b\[(\d+);\d+H)?\x1b_G([^;\x1b]*)(?:;([^\x1b]*))?\x1b\\", self.drawn):
            value = dict(pair.split(b"=") for pair in keys.split(b",") if b"=" in pair)
            if value.get(b"a") == b"t":
                found.append("png" if base64.b64decode(data + b"==")[1:4] == b"PNG" else "something else")
            elif value.get(b"a") == b"p":
                found.append(("at", int(row), int(value[b"r"])))
            elif value.get(b"a") == b"d":
                found.append("gone")
        self.drawn, self.answered = b"", 0
        return found

    def tmux(self, *arguments):
        assert arguments == ("kill-server",)
        os.close(self.window)  # as when you close the window


class GhosttyTest(TestCase):
    def open(self, command, keys):
        """Start this command in it, instead of a shell in tmux."""
        self.terminal = Ghostty(self.project, command, keys)

    def press(self, *keys):
        self.terminal.press(*keys)

    def windows(self, number):
        self.terminal.wait(lambda: self.nvim("winnr('$')") == str(number), f"wanted {number} windows")


class Keys(GhosttyTest):
    def from_everywhere(self, keys):
        self.open("solve two sum ii", keys)
        self.cursor_in("Solution.java")
        for slash in ("C-/", "C-_"):  # a Mac makes the second one of it
            for before in ("", "i", "v"):  # from normal, insert and visual mode
                self.press(*before)
                self.press(slash)
                self.cursor_in("terminal")
                self.press(slash)
                self.cursor_in("Solution.java")
                self.windows(3)  # it stays, to read
        self.press("C-w", "h")
        self.cursor_in("problem.md")
        self.press("C-/")
        self.cursor_in("terminal")
        self.press("C-/")
        self.cursor_in("problem.md")  # back where you were
        self.press("C-w", "l")
        self.cursor_in("Solution.java")
        self.press("C-w", "j")
        self.cursor_in("terminal")  # ready to type, this way too
        self.press("C-d")
        self.cursor_in("Solution.java")
        self.windows(2)
        self.press("C-6")
        self.cursor_in("Test.java")
        self.press("C-6")
        self.cursor_in("Solution.java")
        self.type(":qa")
        self.terminal.wait(lambda: not self.project.running(), "nvim should have closed")

    def test_ctrl_slash_the_way_ghostty_sends_it(self):
        self.from_everywhere("kitty")

    def test_ctrl_slash_the_way_other_terminals_send_it(self):
        self.from_everywhere("plain")

    def test_ctrl_t_starts_and_pauses_the_stopwatch(self):
        file = "home/.config/the-process/stopwatch/neetcode_250.m_01_arrays_and_hashing.q_04_two_sum.Solution"
        for keys in ("kitty", "plain"):
            with self.subTest(keys):
                self.open("solve two sum", keys)
                self.cursor_in("Solution.java")
                for before in ("", "O", "v"):  # from normal, insert and visual mode
                    for state in ("running", "paused"):
                        self.press(*before if state == "running" else "")
                        self.press("C-t")
                        self.terminal.wait(lambda: self.project.path(file).exists() and f" {state}" in self.project.read(file),
                                           f"wanted it to be {state}")
                    self.press("Escape")
                    self.cursor_in("Solution.java")
                self.assertEqual(self.nvim("getline(1)"), "")  # it typed nothing
                self.type(":qa!")
                self.terminal.wait(lambda: not self.project.running(), "nvim should have closed")
                self.project.path(file).unlink()

    def test_the_mouse(self):
        self.open("solve two sum ii", "kitty")
        self.cursor_in("Solution.java")
        self.press("C-/")
        self.cursor_in("terminal")
        self.type("seq 1 200")
        self.see("^200$")
        for _ in range(4):
            self.terminal.mouse(64, 40, 44, "M")  # two fingers on the trackpad, to scroll up
        self.gone("^200$")
        self.press("i")
        self.cursor_in("terminal")
        self.see("^200$")
        self.terminal.mouse(0, 130, 10)
        self.cursor_in("Solution.java")
        self.terminal.mouse(0, 40, 44)
        self.cursor_in("terminal")
        self.type("echo $((6 * 7))")
        self.see("^42$")
        for _ in range(4):
            self.terminal.mouse(64, 40, 44, "M")
        self.gone("^42$")
        self.press("C-/")
        self.cursor_in("Solution.java")
        self.press("C-/")
        self.see("^42$")  # not where you had scrolled to

    def test_ctrl_d_closes_the_terminal_after_using_the_mouse(self):
        """Any touch ends typing in there, even when it looks the same."""
        self.open("solve two sum ii", "kitty")
        self.cursor_in("Solution.java")
        scroll_up, scroll_down = ((64, 40, 44, "M"), "nt"), ((65, 40, 44, "M"), "nt")
        click, press, select = ((0, 3, 40), "nt"), ((0, 9, 42, "M"), "nt"), ((32, 2, 44, "M"), "v")
        for touches in ([scroll_up] * 4, [scroll_up] * 4 + [scroll_down] * 9, [click], [press, select]):
            self.press("C-/")
            self.cursor_in("terminal")
            self.type("seq 1 200")
            self.see("^200$")
            for touch, mode in touches:
                self.terminal.mouse(*touch)
                self.terminal.wait(lambda: self.nvim("mode(1)") == mode, f"wanted mode {mode}")
            self.press("C-d")
            self.cursor_in("Solution.java")
            self.windows(2)


class Pictures(GhosttyTest):
    def happens(self, wanted):
        """Wait until this has happened to the picture."""
        seen = []

        def ready():
            seen.extend(self.terminal.pictures())
            return wanted(seen)
        self.terminal.wait(ready, f"the picture should have changed, but only this happened: {seen}")
        return seen

    def test_a_picture_in_the_statement(self):
        self.project.fake_program("curl", f'''
while [ $# -gt 0 ]; do [ "$1" = -o ] || [ "$1" = --output ] && out=$2; shift; done
printf %s "{PIXEL}" | base64 -d > "${{out:-/dev/stdout}}"''')
        self.open("solve trapping rain water/extra_space", "kitty")
        self.cursor_in("Solution.java")
        seen = self.happens(lambda seen: any(what[0] == "at" for what in seen))
        self.assertIn("png", seen)
        _, row, height = next(what for what in seen if what[0] == "at")
        self.assertLessEqual(row + height, ROWS - 1)
        self.press("C-w", "h")
        self.type("/The text below the picture")
        self.see("The text below the picture")
        self.type(":tabnew")
        self.happens(lambda seen: "gone" in seen)  # it doesn't stay behind over other windows
        self.type(":q")
        self.happens(lambda seen: any(what[0] == "at" for what in seen))

    def test_a_picture_that_download_has_saved(self):
        """Without internet: curl never works in the tests, unless one of them changes that."""
        name = hashlib.sha256(b"https://assets.example/rain.png").hexdigest()
        saved = self.project.path(f"home/.local/share/the-process/pictures/{name}")
        saved.parent.mkdir(parents=True)
        saved.write_bytes(base64.b64decode(PIXEL))
        for _ in range(2):  # the second time it's converted already
            self.open("solve trapping rain water/extra_space", "kitty")
            self.cursor_in("Solution.java")
            self.assertIn("png", self.happens(lambda seen: any(what[0] == "at" for what in seen)))
            self.type(":qa")
            self.terminal.wait(lambda: not self.project.running(), "nvim should have stopped")
        self.assertEqual(saved.read_bytes(), base64.b64decode(PIXEL))
