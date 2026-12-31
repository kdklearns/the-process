"""How long you've been at a solution. stopwatch.lua is the part you see, in nvim.

Every solution and every revision has its own file, with the seconds so far and the state:

    1450.3 paused
    1450.3 accepted
    1450.3 running 1798096671.5

nvim writes it every 30 seconds while it runs, with the moment it did. If that's more than
a minute ago, nvim was killed and the stopwatch with it. So nothing runs in the background.

When you worked on it is on the clock, which track uses too: see clockme/clock.py. It's only loaded
where it's needed, because every command that opens nvim comes through here.
"""

import re
import time

import find
from command import SETTINGS, die
from neetcode import problems as nc

FOLDER = SETTINGS / "stopwatch"
LIMITS = {"Easy": 15, "Medium": 25, "Hard": 40}  # minutes, and then it turns red
STILL_RUNNING = 60  # seconds, as in stopwatch.lua
STATE = re.compile(r"(\d+\.\d) (?:(paused|accepted)|running (\d+\.\d))\n")


def name_of(solution):
    """neetcode_250/m_01_arrays_and_hashing/q_04_two_sum/Solution, its name on the clock"""
    return "/".join(solution.relative_to(find.MAIN).with_suffix("").parts)


def file_of(solution):
    """neetcode_250.m_01_arrays_and_hashing.q_04_two_sum.Solution"""
    return FOLDER / name_of(solution).replace("/", ".")


def for_nvim(solution, problem):
    """What stopwatch.lua has to know. Your own packages have no limit."""
    from clockme import clock, projects
    limit = {"limit": LIMITS[problem.difficulty] * 60} if problem else {}
    name = name_of(solution)
    return {"file": str(file_of(solution)), "blank": nc.is_starter(solution), **limit,
            "folder": str(clock.FOLDER), "night": clock.NIGHT, "name": name, "label": clock.Burst(0, "solve", name, "").label,
            "colour": projects.rgb(projects.load()[clock.MAIN])}


def read(solution):
    """The seconds so far. 0 if you didn't use it, or not since this solution was accepted."""
    file = file_of(solution)
    if not file.exists():
        return 0
    found = STATE.fullmatch(file.read_text(errors="replace"))
    if not found:
        die(f"the time of this solution is damaged, so nothing was sent."
            f"\n  to start over, type :Time 0 in nvim, or delete {file}")
    seconds, state, written = found.groups()
    if state == "accepted":
        return 0
    ago = time.time() - float(written or 0)
    return float(seconds) + (ago if ago < STILL_RUNNING else 0)


def look(solution):
    """(the seconds in its file, the state, when that was), also once it's accepted. None if there's nothing to read"""
    try:
        found = STATE.fullmatch(file_of(solution).read_text(errors="replace"))
    except OSError:
        return None
    return found and (float(found[1]), found[2] or "running", float(found[3] or time.time()))


def correct(solution, seconds, state, when):
    """You changed how long you've been at it, on a page or in attempts.md. If it's running in nvim, that sees this within a second."""
    file = file_of(solution)
    draft = file.with_name(file.name + ".corrected")  # never half a file
    draft.write_text(f"{seconds:.1f} {state}" + (f" {when:.1f}\n" if state == "running" else "\n"))
    draft.replace(file)


def last_seen(burst):
    """When the nvim of a question that's still on the clock was last alive, or None if it is"""
    file = FOLDER / burst.what.replace("/", ".")
    try:
        found = STATE.fullmatch(file.read_text(errors="replace"))
        alive = float(found[3]) if found and found[3] else None
        if alive and time.time() - alive < STILL_RUNNING:
            return None
        return max(burst.start, alive or file.stat().st_mtime)
    except OSError:
        return burst.start


def parts(solution, seconds):
    """[15, 20, 10]: the bursts in which you spent these seconds, in whole minutes. What isn't on
    the clock, because you set it with :Time, comes first."""
    from clockme import clock
    found, now = [], time.time()
    for burst in reversed(clock.read(clock.months())):
        if seconds < 1:
            break
        if burst.kind == "solve" and burst.what == name_of(solution):
            found.append(min(seconds, (burst.end or now) - burst.start))
            seconds -= found[-1]
    found.append(seconds)
    return [minutes for part in reversed(found) if (minutes := clock.minutes(part))]


def stop(solution, seconds, when):
    """It's accepted. nvim looks at the file every second, so the stopwatch stops there too."""
    from clockme import clock
    current = clock.running(clock.recent())
    file = file_of(solution)
    draft = file.with_name(file.name + ".accepted")  # nvim could be reading it, so never half a file
    draft.write_text(f"{seconds:.1f} accepted\n")
    draft.replace(file)  # and only then off the clock, so that nvim knows why
    if current and current.kind == "solve" and current.what == name_of(solution):
        clock.add((max(when, current.start), "stop", current.stamp))
        clock.tell_prompt()


def spoken(seconds, bursts=()):
    """45m 21s, or 45m 21s [15m, 20m, 10m] if you did it in several bursts"""
    minutes, seconds = divmod(int(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    text = f"{hours}h {minutes:02}m {seconds:02}s" if hours else f"{minutes}m {seconds:02}s" if minutes else f"{seconds}s"
    return text + (f" [{', '.join(f'{burst}m' for burst in bursts)}]" if len(bursts) > 1 else "")
