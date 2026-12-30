"""What every test starts from: a small project of its own, a terminal to type in, and no internet.

    class Opening(TestCase):
        def test_solve_shows_the_statement_beside_your_code(self):
            self.command("solve two sum")
            self.see("The statement of Two Sum.*│")

Each test gets a new folder with a copy of tools/, the files of example.py and an empty home. So it
can't touch your code, use your login or depend on your settings. When a test has passed, nothing
may still be running or lying around, which is checked for all of them.
"""

import atexit
import datetime
import functools
import importlib
import os
import random
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from example import EXAMPLE
from fake_leetcode import LeetCode

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent
REPO = TOOLS.parent
SIDES = {"main/": "src/main/java/org/kdklearns/", "test/": "src/test/java/org/kdklearns/"}
IMPORTS = "import java.util.*;\nimport java.util.function.*;\nimport java.util.stream.*;\n"
__unittest = True  # so that a failure shows the line of the test, not one in here
FIRST_DAY = 1767225600  # 2026-01-01
WAIT = 15  # seconds before a test gives up on something it wants to see

# Commands wait for LeetCode's verdict, and longer when it wants a break. Not in here. And set_time() decides how late it is.
FASTER = """import os, time
wait, real = time.sleep, time.time
time.sleep = lambda seconds: wait(seconds / 20)
if os.path.exists(ahead := os.path.join(os.path.dirname(__file__), "ahead")):
    ahead = float(open(ahead).read())
    time.time = lambda: real() + ahead
"""

STOPS = signal.SIGINT, signal.SIGTERM, signal.SIGHUP  # Ctrl+C, check's time limit, and the window that closes


def dice(number):
    """Random, but the same every time, so that a failure can be repeated. With SEED=7 before check it's others."""
    return random.Random(f"{number} {os.environ.get('SEED', '')}")


def stop(*_):
    """Python then ends in the normal way, so atexit cleans up. Once is enough: holding Ctrl+C can't interrupt that."""
    for number in STOPS:
        signal.signal(number, signal.SIG_IGN)
    raise KeyboardInterrupt


for number in STOPS:
    if signal.getsignal(number) != signal.SIG_IGN:  # as with nohup, which should go on
        signal.signal(number, stop)  # in check itself too, because it imports the tests


class Project:
    """A copy of tools/ with the example project, in a folder that is deleted afterwards."""

    def __init__(self, shell="bash"):
        self.shell = shell
        self.root = Path(tempfile.mkdtemp(prefix="dsa-test-")).resolve()
        atexit.register(self.delete)
        shutil.copytree(TOOLS, self.root / "tools", ignore=shutil.ignore_patterns("test", "__pycache__"))
        self.home, self.temp = self.root / "home", self.root / "tmp"
        for folder in (self.home, self.temp, self.root / "run", self.root / "bin", self.root / "python"):
            folder.mkdir(mode=0o700)
        for day, (path, text) in enumerate(EXAMPLE.items()):
            self.write(path, text, day)

        # The number goes up with every command. The terminal below your code in nvim says BELOW.
        self.write("home/.bashrc", "PS1='READY \\#> '\n[[ -z $NVIM ]] || PS1='BELOW \\#> '\n"
                                   f"source {self.root}/tools/shell.bash\n")
        self.write("home/.zshrc", "PS1='READY %!> '\n[[ -z ${NVIM:-} ]] || PS1='BELOW %!> '\n"
                                  f"source {self.root}/tools/shell.zsh\n")
        self.write("python/sitecustomize.py", FASTER)
        self.fake_program("curl", "exit 7")  # nvim downloads pictures with it
        self.connect_to("http://127.0.0.1:9")  # nobody answers there, so this is "no connection"

        installed = [p for p in os.environ["PATH"].split(":") if not Path(p, "flyto").exists()]
        self.env = {
            "HOME": str(self.home), "SHELL": shutil.which(shell), "LANG": "C.UTF-8", "TERM": "xterm-256color",
            "TMPDIR": str(self.temp), "XDG_RUNTIME_DIR": str(self.root / "run"),
            "PYTHONPATH": str(self.root / "python"), "FZF_DEFAULT_OPTS": "--pointer=➤", "PATH": ":".join([str(self.root / "bin"), *installed]),
        }
        os.environ["HOME"] = str(self.home)  # for tests that import a module of tools/lib

    # --- files ---

    def path(self, path):
        """main/... and test/... are the two sides of src, anything else starts at the top"""
        for short, long in SIDES.items():
            if str(path).startswith(short):
                return self.root / (long + str(path)[len(short):])
        return self.root / path

    def short(self, path):
        text = str(Path(path).relative_to(self.root))
        for short, long in SIDES.items():
            text = re.sub("^" + long, short, text)
        return text

    def write(self, path, text, day=None):
        """A .java file gets the package line that fits its folder."""
        file = self.path(path)
        file.parent.mkdir(parents=True, exist_ok=True)
        if file.suffix == ".java" and "src" in file.relative_to(self.root).parts and not text.startswith("package"):
            text = f"package {'.'.join(file.parent.relative_to(self.root).parts[3:])};\n\n{text.lstrip()}"
        file.write_text(text)
        if day is not None:
            os.utime(file, (FIRST_DAY + day * 86400,) * 2)
        return file

    def read(self, path):
        return self.path(path).read_text()

    def replace(self, path, old, new):
        text = self.read(path)
        assert old in text, f"{old!r} isn't in {path}"
        self.path(path).write_text(text.replace(old, new))

    def files(self):
        """Every file in src and what's in it, to see what a command changed"""
        return {self.short(f): f.read_bytes() for f in (self.root / "src").rglob("*") if f.is_file()}

    def set_time(self, moment):
        """For commands it's 2026-11-13 22:55 now, and time goes on from there. nvim and the prompt know better."""
        self.write("python/ahead", str(datetime.datetime.fromisoformat(moment).timestamp() - time.time()))

    def add_program(self, name):
        """Put programs/<name>.java into the project: Solution in main/programs/, Test in test/programs/.
        ListNode and TreeNode come along if it uses them. Returns what to type for it."""
        text = (HERE / f"programs/{name}.java").read_text()
        for node in ("ListNode", "TreeNode"):
            if re.search(rf"\b{node}\b", text):
                text += "\n" + (HERE / f"programs/{node}.java").read_text()
        for source in re.split(r"^(?=class )", text, flags=re.M)[1:]:
            title = re.match(r"class (\w+)", source)[1]
            side = "test" if title == "Test" else "main"
            source = "public " + source if title == "Test" else source
            self.write(f"{side}/{'programs/' + Path(name).name}/{title}.java", f"{IMPORTS}\n{source}")
        return f"programs/{Path(name).name}"

    # --- the world outside ---

    def fake_program(self, name, script):
        file = self.write(f"bin/{name}", f"#!/bin/sh\n{script}\n")
        file.chmod(0o755)

    def connect_to(self, address):
        """Everything that goes to LeetCode passes one line of leetcode.py, which gets this address."""
        file = self.root / "tools/lib/neetcode/leetcode.py"
        request = r'urllib\.request\.Request\(url(?:\.replace\("https://leetcode\.com", "[^"]*"\))?, data, headers\)'
        text, found = re.subn(request, "urllib.request.Request(url.replace("
                              f'"https://leetcode.com", "{address}"), data, headers)', file.read_text())
        if found != 1:
            raise RuntimeError("leetcode.py sends its requests in another way now. Change connect_to in harness.py to"
                               " fit, or the tests would talk to the real LeetCode")
        file.write_text(text)

    def sign_in(self, login="a-login"):
        file = self.write("home/.config/the-process/leetcode_session", login)
        file.chmod(0o600)

    # --- running things ---

    def run(self, command, folder="/"):
        """Run a command without a terminal. Returns (what it printed, its exit code)."""
        env = self.env | {"PATH": f"{self.root}/tools/bin:{self.env['PATH']}"}
        done = subprocess.run(["bash", "-c", command], cwd=self.path(folder), env=env, text=True, start_new_session=True,
                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=90)
        return done.stdout, done.returncode

    def load(self, module):
        """Import a module of this project's tools/lib, and forget those of an earlier project."""
        lib = str(self.root / "tools/lib")
        for name, loaded in list(sys.modules.items()):
            where = getattr(loaded, "__file__", None) or next(iter(getattr(loaded, "__path__", [])), "")  # a folder like neetcode/ is one too
            if "/tools/lib/" in where and not where.startswith(lib):
                del sys.modules[name]
        sys.path[:] = [lib, *(p for p in sys.path if not p.endswith("/tools/lib"))]
        return importlib.import_module(module)

    def running(self):
        """Every program that was started in here and is still running: their home is in this folder."""
        found = {}
        for folder in Path("/proc").glob("[0-9]*"):
            try:
                if f"\0HOME={self.root}/".encode() in b"\0" + (folder / "environ").read_bytes():
                    command = (folder / "cmdline").read_bytes().replace(b"\0", b" ").decode(errors="replace").strip()
                    if command and int(folder.name) != os.getpid():
                        found[int(folder.name)] = command
            except OSError:
                pass  # it has just ended, or isn't yours
        return found

    def left_behind(self):
        """Temporary files, and the __pycache__ folders that a missing dont_write_bytecode makes"""
        return [self.short(f) for f in [*self.temp.glob("*"), *(self.root / "tools").rglob("__pycache__")]
                if not f.name.startswith("nvim.")]  # nvim's own

    def delete(self):
        for number in self.running():
            try:
                os.kill(number, signal.SIGKILL)
            except OSError:
                pass
        shutil.rmtree(self.root, ignore_errors=True)


class Terminal:
    """A real terminal, thanks to tmux. The shell in it has loaded shell.bash, or shell.zsh."""

    def __init__(self, project, columns, rows):
        self.project, self.commands, self.last, self.typed = project, 0, "", "nothing"
        self.tmux("new-session", "-d", "-x", columns, "-y", rows, "-c", "/", project.shell)
        self.see("^READY 1>$")

    def tmux(self, *arguments):
        done = subprocess.run(["tmux", "-S", self.project.root / "terminal", "-f", "/dev/null", *map(str, arguments)],
                              env=self.project.env, capture_output=True, text=True)
        if done.returncode:
            raise AssertionError(f"the terminal is gone: {done.stderr.strip()}\nThe last thing in it:\n{self.last}")
        return done.stdout

    def screen(self, colours=False):
        text = self.tmux("capture-pane", "-p", *(["-e"] if colours else []))
        self.last = text if not colours else self.last
        return text

    def type(self, text, enter=True):
        if text.endswith(";"):
            text = text[:-1] + "\\;"  # tmux takes a ; at the end for itself
        self.tmux("send-keys", "-l", "--", text)
        if enter:
            self.tmux("send-keys", "Enter")

    def command(self, line):
        printed = self.screen().rpartition("READY")[0].strip()
        self.commands += 1
        self.typed = line
        self.type(f"clear; {line}")
        if printed:  # by the last one. It has to be gone, or see() could find something in there
            self.wait(lambda: f"READY {self.commands}>" not in (now := self.screen()) or not now.strip().startswith(printed),
                      "the screen should have been cleared")

    def back(self):
        prompt = f"READY {self.commands + 1}>"
        self.see(f"{prompt}$")
        return self.screen().rpartition(prompt)[0].rstrip("\n")

    def wait(self, ready, wanted, within=WAIT):
        """Look again and again until ready(), or give up and show the screen."""
        end = time.time() + within
        while not (result := ready()):
            if time.time() > end:
                rows = [row for row in self.screen().split("\n") if row.strip(" ~│")]  # without the empty ones
                raise AssertionError(f"{wanted}, but {within} seconds later this was on the screen, after: {self.typed}\n"
                                     + "\n".join(f"  ┃ {row}" for row in rows))
            time.sleep(0.03)
        return result

    def see(self, pattern, within=WAIT):
        return self.wait(lambda: re.search(pattern, self.screen(), re.M), f"wanted to see /{pattern}/", within)

    def gone(self, pattern):
        self.wait(lambda: not re.search(pattern, self.screen(), re.M), f"/{pattern}/ should have gone away")

    @staticmethod
    def wait_for(seconds):
        """Only where the time itself is the test. To wait for something, use see()."""
        time.sleep(seconds)

    def ask_nvim(self, expression):
        """The value of an expression in the nvim that's open, or '' if there is none"""
        sockets = sorted((self.project.root / "run").glob("nvim.*.0"), key=lambda f: f.stat().st_ctime)
        if not sockets:
            return ""
        return subprocess.run(["nvim", "--server", sockets[0], "--remote-expr", expression], env=self.project.env,
                              stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=10).stdout.strip()


class TestCase(unittest.TestCase):
    columns, rows = 170, 45
    online = False  # True: LeetCode answers, see fake_leetcode.py. Otherwise there's no connection
    shell = "bash"  # or zsh

    def setUp(self):
        self.project = Project(self.shell)
        self.addCleanup(self.project.delete)
        if self.online:
            self.leetcode = LeetCode()
            self.addCleanup(self.leetcode.close)
            self.project.connect_to(self.leetcode.address)

    def _callTestMethod(self, method):
        """unittest's own step between setUp and tearDown. If the test fails, the rest is skipped:
        the failure itself says more than what it left behind."""
        super()._callTestMethod(method)
        if "terminal" in vars(self):
            self.terminal.tmux("kill-server")
        end = time.time() + 5
        while (running := self.project.running()) and time.time() < end:
            time.sleep(0.05)
        self.assertEqual(running, {}, "these programs are still running")
        self.assertEqual(self.project.left_behind(), [], "these files were left behind")

    # --- without a terminal ---

    def says(self, command, *texts, folder="/", code=None):
        """Run a command and check that it prints all of this. Returns what it printed."""
        printed, status = self.project.run(command, folder)
        shown = "\n".join(f"  ┃ {line}" for line in printed.rstrip("\n").split("\n"))
        for text in texts:
            if text not in printed:
                self.fail(f"\n{text}\n... is missing from what this printed: {command}\n{shown}")
        if code is not None:
            self.assertEqual(status, code, f"is the exit code of: {command}\n{shown}")
        return printed

    # --- in a terminal, which starts when you first use it ---

    @functools.cached_property
    def terminal(self):
        return Terminal(self.project, self.columns, self.rows)

    def command(self, line):
        """Type a command at the prompt, on an empty screen."""
        self.terminal.command(line)

    def back(self):
        """Wait until that command is done. Returns what's on the screen above the prompt."""
        return self.terminal.back()

    def type(self, text, enter=True):
        """Type a line, wherever the cursor is."""
        self.terminal.type(text, enter)

    def pick(self, text):
        """Type this in a picker, and press Enter once the arrow is at a row that has it. Before, it would be another row."""
        self.type(text, enter=False)
        self.see(rf"(?i)➤.*{re.escape(text)}")
        self.press("Enter")

    def press(self, *keys):
        """Keys as tmux calls them: Escape, Down, Tab, C-d"""
        self.terminal.tmux("send-keys", *keys)

    def see(self, pattern, within=WAIT):
        """Wait until this is on the screen. Returns the match."""
        return self.terminal.see(pattern, within)

    def gone(self, pattern):
        """Wait until this is not on the screen."""
        self.terminal.gone(pattern)

    def landed_in(self, folder):
        """The shell has to be in this folder now, after the last command."""
        self.back()
        path = Path(self.terminal.tmux("display-message", "-p", "#{pane_current_path}").strip())
        self.assertEqual(self.project.short(path) if self.project.root in path.parents else str(path), folder)

    # --- in nvim ---

    def cursor_in(self, name):
        """Wait until the cursor is in this file's window, or in the 'terminal', ready to type."""
        where = ("mode() .. (&buftype == 'terminal' ? 'terminal' : '') .. ' ' .. expand('%:t')")
        pattern = "tterminal " if name == "terminal" else f"n {re.escape(name)}$"
        self.terminal.wait(lambda: re.match(pattern, self.terminal.ask_nvim(where)), f"wanted the cursor in {name}")

    def nvim(self, expression):
        return self.terminal.ask_nvim(expression)
