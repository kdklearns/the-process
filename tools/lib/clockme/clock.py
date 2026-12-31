"""The clock: what you're doing, and since when. There's only one, so starting something stops the rest.

It's a text file per month in ~/.config/the-process/clock. Lines are only ever added, with tabs in them:

    1798096671.512  solve  neetcode_250/m_01_arrays_and_hashing/q_04_two_sum/Solution
    1798098121.204  track  core-java  L28 wildcards
    1798099191.501  stop   1798098121.204

Something lasts until the next thing starts, or until a stop with the moment it began. So two things
can never run at once, whoever writes at the same time, and a crash can't undo what's there. If you
say later that you stopped earlier, there's another stop, and the earliest one counts. Nothing runs in
the background. track adds its lines here, and stopwatch.lua does it for Ctrl+T and :Time.
"""

import datetime
import itertools
import os
import re
import sys
import time
from dataclasses import dataclass, field

from command import SETTINGS, die

FOLDER = SETTINGS / "clock"
PROMPT = FOLDER / "now"  # what your prompt shows, see shell.bash
MAIN = "the-process"  # the project that questions belong to
LONG = 3 * 3600  # seconds until it asks if you forgot to stop
NIGHT = 4  # a day ends at this hour, because you're often still at it after midnight
LINE = re.compile(r"(\d+\.\d{3})\t(solve|track|stop|sure|drop)\t(.*\S)\s*")


@dataclass
class Burst:
    """Something that was on the clock without a break"""

    start: float
    kind: str  # solve for a question, or track
    what: str  # the path of the solution, or the project and what you did with a tab in between
    stamp: str  # the start as it's written down, because that's what a stop refers to
    end: float | None = None  # None: it's still on the clock
    sure: float = 0  # you've said that it's right until here
    dropped: bool = False  # you took it off a page
    was: list = field(default_factory=list)  # when it ended before you corrected that. A page can still say so

    @property
    def project(self):
        return MAIN if self.kind == "solve" else self.what.partition("\t")[0]

    @property
    def label(self):
        """core-java · L28 wildcards, or two sum"""
        if self.kind == "track":
            return self.what.replace("\t", " · ")
        *folders, name = self.what.split("/")
        question = next((i for i, folder in enumerate(folders) if re.match(r"q_\d+_", folder)), None)
        if question is None:
            return name
        variant = [part for part in folders[question + 1:] if part != "revise"]
        return "/".join([re.sub(r"^q_\d+_", "", folders[question]).replace("_", " "), *variant])


# --- the files ----------------------------------------------------------------


def months():
    """The files, oldest first"""
    return sorted(FOLDER.glob("[0-9][0-9][0-9][0-9]-[0-9][0-9]"))


def read(files, everything=False, dropped=False):
    """Every burst in these files, oldest first. A line that makes no sense is skipped. `everything`: also those that were nothing after
    all, because a page can still have them. `dropped`: also those that you took off a page, because you can change your mind."""
    bursts, by_stamp = [], {}
    for file in files:
        for line in file.read_text(encoding="utf-8", errors="replace").split("\n"):
            if not (found := LINE.fullmatch(line)):
                continue
            stamp, kind, text = found.groups()
            when = float(stamp)
            if kind in ("solve", "track"):
                by_stamp[stamp] = Burst(when, kind, text, stamp)
                bursts.append(by_stamp[stamp])
            elif burst := by_stamp.get(text):
                burst.dropped |= kind == "drop"
                burst.sure = max(burst.sure, when)
                if kind == "stop":
                    after = itertools.takewhile(lambda other: other is not burst, reversed(bursts))
                    ended = min([other.start for other in after] + [burst.end] * (burst.end is not None), default=when)
                    burst.was += [ended] * (when < ended)
                    burst.end = min(ended, when)
    limit = None  # there's one clock, so nothing goes on after a later one began
    for burst in reversed(bursts):
        if limit is not None:
            burst.end = limit if burst.end is None else min(burst.end, limit)
        limit = burst.start if limit is None else min(limit, burst.start)
    return [b for b in bursts if (dropped or not b.dropped) and (b.end is None or b.end > b.start or everything and b.was)]


def recent(everything=False):
    """This month and the one before, which is all you need to know what's going on"""
    return read(months()[-2:], everything)


def around(day, dropped=False):
    """What began on that day, with what ended it, for its page. Lines are written later than they're about, but never earlier."""
    return read([file for file in months() if file.name >= f"{day:%Y-%m}"][:3], True, dropped)


def add(*events):
    """Write down [(when, kind, text)], all in one go"""
    lines = "".join(f"{when:.3f}\t{kind}\t{text}\n" for when, kind, text in events).encode()
    try:
        FOLDER.mkdir(mode=0o700, parents=True, exist_ok=True)
        month = datetime.datetime.fromtimestamp(time.time()).strftime("%Y-%m")
        file = max([FOLDER / month, *months()])  # never an older one, also if the computer's date goes back
        with open(os.open(file, os.O_RDWR | os.O_APPEND | os.O_CREAT, 0o600), "rb+", buffering=0) as book:
            if book.seek(0, os.SEEK_END):
                book.seek(-1, os.SEEK_END)
                if book.read(1) != b"\n":
                    lines = b"\n" + lines  # the last line was cut off, when the disk was full
            if book.write(lines) != len(lines):
                raise OSError("the disk is full")
    except OSError as error:
        die(f"can't write to {FOLDER}: {error.strerror or error}")


# --- what's on it -------------------------------------------------------------


def running(bursts):
    """The one that's on the clock now, or None. A question isn't if its nvim was killed."""
    last = bursts[-1] if bursts else None
    return last if last and last.end is None and last_seen(last) is None else None


def last_seen(burst):
    """When the nvim of an open question was last alive, or None if it still is. track needs no program."""
    if burst.kind == "track":
        return None
    import stopwatch  # only now: it needs this file too
    return stopwatch.last_seen(burst)


def loose_end(bursts):
    """What to write down before something new starts: the end of a question whose nvim was killed"""
    last = bursts[-1] if bursts else None
    seen = last_seen(last) if last and last.end is None else None
    return [] if seen is None else [(seen, "stop", last.stamp)]


def free_from(bursts):
    """From when on something else could have been on the clock"""
    last = bursts[-1] if bursts else None
    return 0 if not last else last.start if last.end is None else last.end


def tell_prompt(burst=None, colour=None):
    """● core-java 45m. The prompt only reads this, so it doesn't have to start a program."""
    from clockme.projects import rgb
    try:
        if not burst:
            PROMPT.unlink(missing_ok=True)
            return
        draft = PROMPT.with_name(f"now.{os.getpid()}")
        draft.write_text(f"{burst.stamp}\t{rgb(colour or '#c6d0f5')}\t{burst.project}\n", encoding="utf-8")
        draft.replace(PROMPT)
    except OSError:
        pass  # it's on the clock either way


# --- days and times -----------------------------------------------------------


def local(moment):
    return datetime.datetime.fromtimestamp(moment)


def today():
    return day_of(local(time.time()))


def day_of(moment):
    """The day a moment belongs to. At 1 in the morning that's still yesterday."""
    return (moment - datetime.timedelta(hours=NIGHT)).date()


def morning(day):
    """When a day begins"""
    return datetime.datetime.combine(day, datetime.time(NIGHT))


def minutes(seconds):
    """Whole ones. Every total is a sum of these, so the numbers you see always add up."""
    return int(seconds + 30) // 60


def spoken(minutes):
    """45m, or 1h 05m"""
    return f"{minutes // 60}h {minutes % 60:02}m" if minutes >= 60 else f"{minutes}m"


def shares(numbers):
    """{name: percent}, which always add up to 100"""
    total = sum(numbers.values())
    exact = {name: number * 100 / total if total else 0 for name, number in numbers.items()}
    found = {name: int(percent) for name, percent in exact.items()}
    for name in sorted(exact, key=lambda name: found[name] - exact[name])[:100 - sum(found.values()) if total else 0]:
        found[name] += 1
    return found


def time_in(text):
    """9:05 -> a time of day, or None"""
    found = re.fullmatch(r"([01]?\d|2[0-3]):([0-5]\d)", text)
    return found and datetime.time(int(found[1]), int(found[2]))


# --- when you forgot to stop --------------------------------------------------


def doubtful(bursts, now):
    """Those that went on so long that you may have forgotten them. nvim asks this itself for questions."""
    return [b for b in bursts if b.kind == "track" and (b.end or now) - max(b.start, b.sure) > LONG]


def ask_about(burst, now, going_on=False):
    """When you really stopped, or None if all of it counts"""
    end = burst.end or now
    length = f"{burst.label} {'was' if burst.end else 'has been'} on the clock for {spoken(minutes(end - burst.start))}"
    if not (sys.stdin.isatty() and sys.stderr.isatty()):
        die(f"{length}. Did you forget to stop it? Run this in a terminal, and it will ask.")
    whole_day = end - burst.start >= 86400
    enter = "" if whole_day else ", or Enter if you're still at it" if going_on else ", or Enter if all of it counts"
    print(f"{length}, since {local(burst.start):%H:%M}.", file=sys.stderr)
    while True:
        print(f"When did you really stop? Like {local(burst.start + 3600):%H:00}{enter}: ", end="", file=sys.stderr, flush=True)
        answer = sys.stdin.readline()
        if not answer:  # Ctrl+D
            die("nothing was changed")
        if not answer.strip() and enter:
            return None
        if at := time_in(answer.strip()):
            moment = datetime.datetime.combine(local(burst.start), at)
            if moment < local(burst.start).replace(second=0, microsecond=0):
                moment += datetime.timedelta(days=1)
            if burst.start - 60 < moment.timestamp() <= end:
                return max(moment.timestamp(), burst.start + 0.001)
        print(f"  that's no time between {local(burst.start):%H:%M} and {local(end):%H:%M}", file=sys.stderr)


def settle(bursts, now, stopping=False):
    """Ask about everything doubtful, and write down the answers. Returns the bursts as they are then."""
    events = []
    for burst in doubtful(bursts, now):
        stopped = ask_about(burst, now, going_on=burst.end is None and not stopping)
        if stopped is not None:
            events.append((stopped, "stop", burst.stamp))
        else:
            events.append((burst.end or now, "stop" if burst.end else "sure", burst.stamp))
    if not events:
        return bursts
    add(*events)
    bursts = recent()
    if not running(bursts):
        tell_prompt()
    return bursts
