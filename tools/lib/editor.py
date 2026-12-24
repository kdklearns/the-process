"""Opens nvim with the statement on the left and your code on the right.

editor.lua does the rest, like the terminal below them. In a terminal inside nvim,
that nvim opens the files in a new tab, so you never get an nvim within an nvim.
"""

import fcntl
import json
import os
import struct
import subprocess
import sys
import termios
from pathlib import Path

import find
import java
import stopwatch
from command import ROOT, die, say
from neetcode import problems as nc

LUA = Path(__file__).with_suffix(".lua")
OPEN = "lua dofile(vim.env.DSA_EDITOR).start()"


def work_on(place, file=None, kind=""):
    """The statement beside a solution, its test (-t) or a revision (-r). Without a
    file it's a new question, so this creates both first."""
    say(f"{place.dir.relative_to(nc.PROBLEMS)}  #{place.problem.number} {place.problem.difficulty}"
        if place.problem else place.dir.relative_to(find.MAIN))
    statement = place.dir / "problem.md"
    if not file:
        file = nc.create(place.problem)
    elif place.problem and not statement.exists():
        try:
            nc.create(place.problem, code=False)
        except SystemExit as error:  # no connection is no reason to keep your own code from you
            say(error)

    test = find.test_for_revision(find.Hit(place)) if kind == "-r" else find.test_of(file)
    right, other = (test, file) if kind == "-t" else (file, test)
    left = statement if statement.exists() else file if kind == "-t" else None
    show(right, left=left, other=None if other == left else other, folder=file.parent,
         new={str(test): java.empty_test(test)} if test and not test.exists() else {},
         view="neetcode/view.lua", stopwatch=stopwatch.for_nvim(file, place.problem))


def show(right, folder, **panes):
    """Replaces this process with nvim. nvim works in the folder, so commands need no name there."""
    if not sys.stdout.isatty():
        die("opening it needs a terminal")
    panes |= {"right": right, "folder": folder}
    panes = {name: str(value) if isinstance(value, Path) else value for name, value in panes.items() if value}
    if hand_over("open", panes):
        return
    land(folder)
    width, height = cell_size()
    os.environ.update(DSA_EDITOR=str(LUA), DSA_PANES=json.dumps(panes),
                      CELL_WIDTH=str(width), CELL_HEIGHT=str(height))
    os.chdir(folder)
    os.execvp("nvim", ["nvim", "-c", OPEN])


def full_screen(command, env):
    """Replaces this process with a program that needs the whole screen, from the top of the repo."""
    if hand_over("full_screen", {"command": command, "env": env, "folder": str(ROOT)}):
        return
    os.environ.update(env)
    os.chdir(ROOT)
    os.execvp(command[0], command)


def hand_over(action, details):
    """In a terminal inside nvim: let that nvim do it. False if there is none."""
    address = os.environ.get("NVIM")
    if not address:
        return False
    call = "luaeval('dofile(_A[1])[_A[2]](_A[3])', json_decode(%s))"
    values = json.dumps([str(LUA), action, {**details, "inside": True}])
    asked = subprocess.run(["nvim", "--headless", "--server", address, "--remote-expr",
                            call % ("'" + values.replace("'", "''") + "'")],
                           stdin=subprocess.DEVNULL, capture_output=True, text=True)
    return asked.returncode == 0


def land(folder):
    """Where shell.bash should go when this command is done"""
    if note := os.environ.get("DSA_LAND"):
        Path(note).write_text(str(folder))
        return True
    return False


def cell_size():
    """Pixels per character cell, so pictures keep their proportions."""
    try:
        packed = fcntl.ioctl(1, termios.TIOCGWINSZ, b"\0" * 8)
        rows, cols, width, height = struct.unpack("HHHH", packed)
        if width and height:
            return width / cols, height / rows
    except (OSError, ZeroDivisionError):
        pass
    return 10, 20
