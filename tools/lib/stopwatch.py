"""How long you've been at a solution. stopwatch.lua is the part you see, in nvim.

Every solution and every revision has its own file, with the seconds so far and the state:

    1450.3 paused
    1450.3 accepted
    1450.3 running 1798096671.5

nvim writes it every 30 seconds while it runs, with the moment it did. If that's more than
a minute ago, nvim was killed and the stopwatch with it. So nothing runs in the background.
"""

import re
import time

import find
from command import SETTINGS, die
from neetcode import problems as nc

FOLDER = SETTINGS / "stopwatch"
LIMITS = {"Easy": 15, "Medium": 25, "Hard": 40}  # minutes, and then it turns red
STILL_RUNNING = 60  # seconds, as in stopwatch.lua


def file_of(solution):
    """neetcode_250.m_01_arrays_and_hashing.q_04_two_sum.Solution"""
    return FOLDER / ".".join(solution.relative_to(find.MAIN).with_suffix("").parts)


def for_nvim(solution, problem):
    """What stopwatch.lua has to know. Your own packages have no limit."""
    limit = {"limit": LIMITS[problem.difficulty] * 60} if problem else {}
    return {"file": str(file_of(solution)), "blank": nc.is_starter(solution), **limit}


def read(solution):
    """The seconds so far. 0 if you didn't use it, or not since this solution was accepted."""
    file = file_of(solution)
    if not file.exists():
        return 0
    found = re.fullmatch(r"(\d+\.\d) (?:(paused|accepted)|running (\d+\.\d))\n", file.read_text(errors="replace"))
    if not found:
        die(f"the time of this solution is damaged, so nothing was sent."
            f"\n  to start over, type :Time 0 in nvim, or delete {file}")
    seconds, state, written = found.groups()
    if state == "accepted":
        return 0
    ago = time.time() - float(written or 0)
    return float(seconds) + (ago if ago < STILL_RUNNING else 0)


def stop(solution, seconds):
    """It's accepted. nvim looks at the file every second, so the stopwatch stops there too."""
    file = file_of(solution)
    draft = file.with_name(file.name + ".accepted")  # nvim could be reading it, so never half a file
    draft.write_text(f"{seconds:.1f} accepted\n")
    draft.replace(file)


def spoken(seconds):
    """24:10, or 1:02:33"""
    minutes, seconds = divmod(int(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours}:{minutes:02}:{seconds:02}" if hours else f"{minutes}:{seconds:02}"
