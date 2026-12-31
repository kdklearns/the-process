"""The page of a day, like journal/log/2026/11/13th_NOV_2026.md.

show paints it from the clock, attempts.md and git. It only writes the lines that are its own: the
total and the picture at the top, the line of facts under a heading, and the commits. Everything else
is yours and stays as it is. What you write under a question is in attempts.md too, see notes.py.

The page of an older day only gets what came later, see fill_in(), and its commits in the order of git
log. Your code and its folders are those of now, so about that day the page knows best. Most complexities
of the first weeks are nowhere else.

The exact times are in a comment at the bottom, which GitHub doesn't show. That's the record: what is
there counts, also after you changed it, and the clock only adds what's new.
"""

import contextlib
import datetime
import functools
import itertools
import json
import os
import re
import subprocess
import time
from collections import Counter
from dataclasses import dataclass, field

import find
import stopwatch
from clockme import clock, projects
from command import NAME, ROOT, SETTINGS, say
from leet import attempts
from leet.attempts import in_code
from leet.attempts import width as wide
from neetcode import problems as nc

LOG = ROOT / "journal/log"
SEEN = SETTINGS / "notes.json"  # what you had written about each question when show was last done with it
MONTHS = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()
COMMENT = "<!-- clock: the exact times. Change one here if it's wrong, and show does the rest."
CLOCKED = re.compile(r"^<!-- clock\b[^\n]*\n(.*?)^-->[ \t]*(?:\n|\Z)", re.M | re.S)
ENTRY = re.compile(r"(\d?\d:\d\d(?::\d\d)?)\s+(\d?\d:\d\d(?::\d\d)?)(\+?)\s+(solve|track)\s+(\S+)(?:\s+(\S.*?))?\s*")
HEADING = re.compile(r"(#{1,3}) +(.*\S)")
QUARTER = datetime.timedelta(minutes=15)

# The lines that are ours. Nobody writes the first three by hand. For the others see paint()
SPENT = r"(?:(?:\d+h )?\d+m|no time)"
BURSTS = r"(?: \[\d+m(?:, \d+m)+\])?"
TOTAL = re.compile(rf"\*\*{SPENT}\*\* (?:between \d\d:\d\d and \d\d:\d\d|on the clock)")
ROW = re.compile(rf"\S+  {SPENT}  \d+%")  # of a project, in the picture
LANE = re.compile(r"([·▐▌█]+) +((?:\d+h )?\d+m)$")  # of something you did, without its name
SOLVED = re.compile(r"(?:Easy|Medium|Hard) · (?:(?P<mark>[✓✗]) (?P<tries>\d+) tr(?:y|ies)|not submitted) · (?P<time>(?P<spent>\d[^·\[\]]*?|no time)"
                    r"(?: of (?P<limit>\d+m))?(?P<bursts> *\[[^·\[\]]*\])?)(?: · (?P<complexity>.+))?")  # you can change the time and the complexity
TRACKED = re.compile(rf"{SPENT}{BURSTS}")
OUR_TIME = re.compile(r"(?:(?:\d+h )?(?:\d+m ?)?(?:\d+s)?(?: ?\[\d+m(?:, \d+m)*\])?)")  # in attempts.md
MAYBE_TIME = re.compile(r"(?:\d[^·\[\]]*?|no time)(?: *\[[^·\[\]]*\])?")  # and here you can too
COUNTED = r"([A-Z0-9][\w ]*): \d+ (?:question|revision)s?(?:, \d+ (?:solution|revision)s?)*"
COMMIT = re.compile(r"- `([0-9a-f]{7,40})` ")
CONFLICT = re.compile(r"^<{7} .*?^={7}\n.*?^>{7} ", re.M | re.S)  # from git: two pages in one


@dataclass
class Entry:
    """One line of the exact times"""

    start: datetime.datetime
    end: datetime.datetime
    kind: str  # solve or track, as on the clock
    what: str
    goes_on: bool = False  # it was still on the clock when this was written
    old: bool = False  # the clock said this, until you corrected it. Never on a page

    @property
    def minutes(self):
        return clock.minutes((self.end - self.start).total_seconds())

    @property
    def project(self):
        return clock.MAIN if self.kind == "solve" else self.what.partition("\t")[0]


@dataclass
class Part:
    """A heading and what's under it"""

    title: str
    lines: list = field(default_factory=list)  # until the next heading
    parts: list = field(default_factory=list)  # the smaller headings
    facts: str = ""  # the line under it that is ours
    before: str = ""  # what that said before


@dataclass
class Thing:
    """Something you did that day: a solution or an activity, with a row in the picture and a heading"""

    title: str
    project: str
    first: datetime.datetime
    entries: list = field(default_factory=list)
    place: find.Place | None = None
    file: object = None
    attempts: list = field(default_factory=list)
    last: str = ""  # the complexity that show painted the last time
    said: str = ""  # and the one it paints now, unless that's yours

    @property
    def minutes(self):
        return sum(entry.minutes for entry in self.entries)


class Unreadable(SystemExit):
    """Ends the program like die(), unless there are other pages to go on with"""


# --- where it is --------------------------------------------------------------


def ordinal(number):
    """1st, 2nd, 3rd, 11th"""
    return "th" if number % 100 in (11, 12, 13) else {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")


def name_of(day):
    """13th_NOV, with a zero before the 4th, so that they stay in order"""
    return f"{day.day:02}{ordinal(day.day)}_{MONTHS[day.month - 1]}"


def path_of(day):
    return LOG / f"{day:%Y}/{day:%m}/{name_of(day)}_{day:%Y}.md"


def day_of(path):
    """The day of a page, or None if it's another file"""
    found = re.fullmatch(r"(\d\d)[a-z]{2}_([A-Z]{3})_(\d{4})\.md", path.name)
    try:
        day = datetime.date(int(found[3]), MONTHS.index(found[2]) + 1, int(found[1]))
    except (TypeError, ValueError):
        return None
    return day if path_of(day) == path else None


def days():
    """Every day that has a page, oldest first"""
    return sorted(filter(None, map(day_of, LOG.glob("[0-9]*/[0-9]*/*.md"))))


# --- reading it ---------------------------------------------------------------


def split(text):
    """(the part between the two ---, a Part for the whole page). Headings in a code block are no headings."""
    front = re.match(r"---\n.*?^---\n", text, re.M | re.S)
    page = section = part = Part("")
    lines = text[front.end() if front else 0:].split("\n")
    for line, code in zip(lines, in_code(lines)):
        if not code and (heading := HEADING.match(line)):
            size, title = len(heading[1]), heading[2]
            if size == 1 and not page.title:
                page.title, part = title, page
                continue
            if size == 2:
                section = part = Part(title)
                page.parts.append(part)
                continue
            if size == 3 and section is not page:
                part = Part(title)
                section.parts.append(part)
                continue
        part.lines.append(line)
    return front[0] if front else "", page


def cut(text):
    """(the page without the comment, the lines in the comment)"""
    found = CLOCKED.search(text)
    if not found:
        return text, []
    after = text[found.end():].strip("\n")  # what you typed below it belongs to the page
    return text[:found.start()].rstrip("\n") + "\n" + (f"\n{after}\n" if after else ""), found[1].split("\n")


def keep_times(day, was):
    """The comment with the exact times is gone, and it was there on `was`, the page before you changed it. You hardly see it, so nobody
    means to take away all of it: then it comes back. What you can do is delete its lines."""
    text = text_of(day)
    if (found := CLOCKED.search(was)) and not CLOCKED.search(text) and not CONFLICT.search(text):
        write(path_of(day), f"{text.rstrip()}\n\n{found[0].rstrip()}\n")


def times_on(text, day):
    """The exact times on a page with this text"""
    if CONFLICT.search(text):
        raise Unreadable(f"{NAME}: git left a conflict in {path_of(day).name}, so I left the page alone."
                         "\n  What to do about it is in tools/README.md, under: On two computers")
    return entries_in(cut(text)[1], day)


def entries_in(lines, day):
    """The exact times. Stops if one can't be right, because a guess would be wrong in every total."""
    morning, found = clock.morning(day), []

    def wrong(line, why):
        raise Unreadable(f"{NAME}: {path_of(day).name} has a time I can't use, so I left the page alone:\n  {line.strip()}\n  {why}")

    def moment(text):
        hours, minutes, *seconds = map(int, text.split(":"))
        try:
            at = datetime.datetime.combine(day, datetime.time(hours, minutes, *seconds))
        except ValueError:
            return None
        return at if at >= morning else at + datetime.timedelta(days=1)

    for line in filter(str.strip, lines):
        if not (parts := ENTRY.fullmatch(line.strip())):
            wrong(line, "it should look like: 14:10:00  14:55:00  track  core-java  L28 wildcards")
        start, end = moment(parts[1]), moment(parts[2])
        if not start or not end:
            wrong(line, "there's no such time")
        if end == morning:
            end += datetime.timedelta(days=1)  # until the very end of the day
        if end < start or end > morning + datetime.timedelta(days=1):
            wrong(line, "it ends before it starts, or after 4 in the morning")
        found.append(Entry(start, end, parts[4], "\t".join(filter(None, parts.group(5, 6))), bool(parts[3])))
    found.sort(key=lambda entry: entry.start)
    for one, after in zip(found, found[1:]):
        if after.start < one.end:
            wrong(f"{one.start:%H:%M:%S} to {one.end:%H:%M:%S}, and {after.start:%H:%M:%S} to {after.end:%H:%M:%S}",
                  "these overlap, and there's only one clock")
    return found


def entries_of(day):
    """The exact times on the page of a day, without looking at the rest of it"""
    try:
        text = path_of(day).read_text(encoding="utf-8")
    except FileNotFoundError:
        return []
    return times_on(text, day)


# --- what the clock says ------------------------------------------------------


def from_clock(bursts, now):
    """{day: its entries}, and the old ones that you corrected. What goes on after 4 in the morning is split, so a day never has more
    than 24 hours."""
    found = {}
    for burst in bursts:
        for moment in [*burst.was, None]:
            end = clock.local(moment or burst.end or clock.last_seen(burst) or now).replace(microsecond=0)
            start = clock.local(burst.start).replace(microsecond=0)
            while start < end:
                day = clock.day_of(start)
                night = clock.morning(day) + datetime.timedelta(days=1)
                found.setdefault(day, []).append(Entry(start, min(end, night), burst.kind, burst.what, burst.end is None and end <= night, bool(moment)))
                start = night
    return found


def on_clock(day, now):
    """What the clock says about one day"""
    return from_clock(clock.around(day), now).get(day, [])


def merge(page, new):
    """What's on the page counts, unless it's only there because the clock said so before you corrected that. The clock adds what isn't
    there yet, and the end of what was still going on."""
    old, new = [entry for entry in new if entry.old], [entry for entry in new if not entry.old]
    kept = [entry for entry in page if not entry.goes_on and not any(is_from(entry, other) for other in old)]
    for entry in new:
        if not any(same(entry, other) for other in kept):
            kept = sorted([*kept, *filter(None, [fit_in(entry, kept)])], key=lambda one: one.start)
    for entry in page:  # what was going on on another computer. This clock can't say how it ended
        if entry.goes_on and not any(overlap(entry, other) for other in [*kept, *old]):
            kept.append(entry)
    return sorted(kept, key=lambda entry: entry.start)


def is_from(entry, old):
    """Did you leave this line of a page as the clock had it?"""
    return (entry.start, entry.end, entry.what) == (old.start, old.end, old.what)


def overlap(one, other):
    return max(datetime.timedelta(), min(one.end, other.end) - max(one.start, other.start))


def same(entry, other):
    """Is that this burst, maybe with other times because you corrected them?"""
    shorter = min(entry.end - entry.start, other.end - other.start)
    return entry.start == other.start or (entry.kind, entry.what) == (other.kind, other.what) and overlap(entry, other) * 2 > shorter


def fit_in(entry, others):
    """What's left of it between the others, because there's one clock. Or None"""
    start, end = entry.start, entry.end
    for other in others:  # in order of time
        if other.start <= start < other.end:
            start = other.end
        elif start < other.start < end:
            end = other.start
    return Entry(start, end, entry.kind, entry.what, entry.goes_on and end == entry.end) if start < end else None


# --- what you did -------------------------------------------------------------


def attempts_on(day):
    """{problem: attempts}"""
    morning, found = clock.morning(day), {}
    night = morning + datetime.timedelta(days=1)
    for problem, text in attempts.texts(morning.timestamp()):
        if f"| {day} " not in text and f"| {night.date()} 0" not in text:
            continue
        if made := [attempt for attempt in readable(problem) if day_of_attempt(attempt) == day]:
            found[problem] = made
    return found


def readable(problem):
    """The attempts at a question, or none if something is wrong with the file. Then you hear what."""
    try:
        return attempts.load(problem)[2]
    except SystemExit as error:
        complain(str(error))
        return []


@functools.cache
def complain(error):
    """say(), but only once"""
    say(error)


def at_work_on(things, when):
    """The solution you were at when you handed something in on the website, which doesn't say"""
    began = [(entry.start, i) for i, thing in enumerate(things) for entry in thing.entries if entry.start < when]
    return things[max(began)[1]] if began else next(iter(things), None)


def things_of(day, entries, made_today, everything=False):
    """Everything you did, in the order in which you began it. Also questions you never put on the clock. With `everything` also what
    took less than half a minute, which isn't on the page."""
    found = {}
    for entry in entries:
        if (entry.kind, entry.what) in found:
            found[entry.kind, entry.what].entries.append(entry)
            continue
        if entry.kind == "track":
            thing = Thing(entry.what.partition("\t")[2], entry.project, entry.start, [entry])
        else:
            file = find.MAIN / f"{entry.what}.java"
            hits, _ = find.at(file) or ([], "")
            place = hits[0].place if len(hits) == 1 else None
            thing = Thing(title_of(place, file, day) if place else clock.Burst(0, "solve", entry.what, "").label,
                          clock.MAIN, entry.start, [entry], place, file)
        found[entry.kind, entry.what] = thing

    solutions = [thing for thing in found.values() if thing.place]
    for problem, made in made_today.items():
        place = find.Place(problem.dir, problem)
        mine = [thing for thing in solutions if thing.place.dir == place.dir]
        for attempt in made:
            when = datetime.datetime.fromisoformat(attempt.when)
            thing = next((t for t in mine if place.label(t.file) == attempt.code), None)
            if not thing and attempt.code == "website":
                thing = at_work_on(mine, when)
            if not thing:
                file = file_of(place, attempt.code)
                thing = Thing(title_of(place, file, day), clock.MAIN, when, [], place, file)
                mine.append(thing)
                found["solve", str(file)] = thing
            thing.attempts.append(attempt)
    last = seen().get(str(day), {})
    for thing in found.values():
        thing.last = last.get(thing.title, {}).get("painted", "")
    return sorted((t for t in found.values() if everything or t.minutes or t.attempts), key=lambda thing: thing.first)


def file_of(place, label):
    """The solution that attempts.md calls: Solution, stack, MyHashSet or revise 2026-12-23. Also if you've renamed it."""
    if label.startswith("revise "):
        return place.dir / f"revise/{label[7:].replace('-', '_')}_Revision.java"
    if label == "website":
        label = "Solution"
    is_class = label.rpartition("/")[2][:1].isupper()  # and otherwise a folder
    was = place.dir / (f"{label}.java" if is_class else f"{label}/Solution.java")
    return next((file for file in place.solutions if place.label(file) == label), was)


def title_of(place, file, day):
    """Two Sum, Reverse Linked List / stack, or Two Sum / revision"""
    if file.parent.name == "revise":
        made = place.label(file).removeprefix("revise ")
        return f"{place.title} / revision" + ("" if made == str(day) else f" of {made}")
    title = place.describe(file)
    if place.problem and file.parent == place.dir and file.stem != "Solution" and sum(f.parent == place.dir for f in place.solutions) < 2:
        # The name of a class like MyHashSet is in there once there's another solution. But a heading on a page stays
        there = questions(lines_of(day))
        title = next((name for name in (title, place.title, f"{place.title} / {file.stem}") if name in there), title)
    return title


def time_of(thing, limit=""):
    """23m [20m, 3m], or 23m of 15m [20m, 3m]"""
    bursts = [entry.minutes for entry in thing.entries if entry.minutes]
    return ((clock.spoken(thing.minutes) + limit if thing.entries else "no time")
            + (f" [{', '.join(f'{minutes}m' for minutes in bursts)}]" if len(bursts) > 1 else ""))


def facts_of(thing, before="", past=False):
    """Medium · ✓ 1 try · 1h 15m of 25m [42m, 15m, 18m] · T.C. O(N), S.C. O(1). `before` is what it was. About a day that's
    `past` it never says less than that, because attempts.md could still be on your other computer."""
    said, limit, was = [], "", SOLVED.fullmatch(before)
    if problem := thing.place and thing.place.problem:
        handed_in = [attempt for attempt in thing.attempts if attempt.what == "submit"]
        passed = next((i for i, attempt in enumerate(handed_in, 1) if attempt.passed), None)
        tries, limit = passed or len(handed_in), f"{stopwatch.LIMITS[problem.difficulty]}m"
        if past and was:
            passed, tries = max((bool(passed), tries), (was["mark"] == "✓", int(was["tries"] or 0)))
            limit = was["limit"] or limit
        said += [problem.difficulty, f"{'✓' if passed else '✗'} {tries} {'try' if tries == 1 else 'tries'}" if tries else "not submitted"]
        limit = f" of {limit}"
    said.append(time_of(thing, limit))
    if problem and passed:
        on_page = said_on(before)
        said.append(complexity_of(thing, on_page, past))
        thing.said = "" if changed(thing, on_page) else said[-1]
    return " · ".join(said)


def complexity_of(thing, page, past):
    """From your last accepted attempt, else your code as it is now, else what the page said already. On a day that's past, the
    page goes before your code. If you changed it on the page yourself, that one goes first, and notes.py takes it to attempts.md.
    A ? in it is filled in by the next one that begins the same."""
    code = attempts.complexity(thing.file.read_text(encoding="utf-8", errors="replace")) if thing.file.exists() else ""
    said, there = attempts.UNKNOWN, said_by(thing)[1]
    for one in (page, there, code) if changed(thing, page) else (there, page, code) if past else (there, code, page):
        if one and "?" in said and one.startswith(said.partition("?")[0]):
            said = one
    return said


def changed(thing, page):
    """Isn't this complexity what show painted the last time? Then it's yours."""
    return bool(page and thing.last and page != thing.last)


def said_by(thing):
    """(the attempt that a complexity belongs to, what it says there): the last one that passed, if possible one that has it"""
    passed = [attempt for attempt in reversed(thing.attempts) if attempt.passed]
    said = [(attempt, found[0].rstrip()) for attempt in passed if (found := attempts.COMPLEXITY.search(attempt.details))]
    return next(iter(said), (next((attempt for attempt in passed if attempt.accepted), None), attempts.UNKNOWN))


def said_on(line):
    """The complexity on our line about a question. You can write O(N) there too, or take it away."""
    found = SOLVED.fullmatch(line.strip())
    if not found:
        return ""
    said = (found["complexity"] or "").strip() or attempts.UNKNOWN
    return said if said.startswith("T.C. ") else attempts.spelled_out([said]) or f"T.C. {said}"


def count(things):
    """Sliding Window: 3 questions, 5 solutions · Two Pointers: 1 revision"""
    modules = {}
    for thing in things:
        if thing.place and thing.place.problem:
            modules.setdefault(thing.place.module, []).append(thing)
    said = []
    for module, done in modules.items():
        revised = {t.place.dir for t in done if t.file.parent.name == "revise"}
        solved = [t for t in done if t.file.parent.name != "revise"]
        questions, solutions = len({t.place.dir for t in solved}), len(solved)
        parts = [attempts.count(questions, "question")] * bool(questions) + [f"{solutions} solutions"] * (solutions > questions) \
            + [attempts.count(len(revised), "revision")] * bool(revised)
        said.append(f"{spelled(module)}: {', '.join(parts)}")
    return " · ".join(said)


def spelled(module):
    """arrays_and_hashing -> Arrays and Hashing"""
    return " ".join(word if word == "and" else word.capitalize() for word in module.split("_"))


# --- the picture --------------------------------------------------------------


def lane(entries, first, halves):
    """·▐█········▐··  with half an hour in every character. A burst of minutes shows too."""
    on = [datetime.timedelta()] * (halves * 2)
    spans = []
    for entry in entries:
        quarters = range(int((entry.start - first) / QUARTER), min(len(on), int((entry.end - first) / QUARTER) + 1))
        shares = {q: min(entry.end, first + QUARTER * (q + 1)) - max(entry.start, first + QUARTER * q) for q in quarters}
        for q, share in shares.items():
            on[q] += share
        spans.append(shares)
    marked = [time >= datetime.timedelta(minutes=5) for time in on]
    for entry, shares in zip(entries, spans):
        if entry.minutes and not any(marked[q] for q in shares):
            marked[max(shares, key=shares.get)] = True
    return "".join("·▐▌█"[marked[i] * 2 + marked[i + 1]] for i in range(0, len(marked), 2))


def total_of(things):
    """**3h 18m** between 09:10 and 20:03"""
    times = [entry for thing in things for entry in thing.entries]
    if not times:
        return "**no time** on the clock"
    return f"**{clock.spoken(sum(entry.minutes for entry in times))}** between {min(e.start for e in times):%H:%M} and {max(e.end for e in times):%H:%M}"


def picture(things):
    """A row for everything you did, across the hours of the day"""
    times = [entry for thing in things for entry in thing.entries]
    first = min((entry.start for entry in times), default=datetime.datetime.min).replace(minute=0, second=0)
    halves = -(-(max((entry.end for entry in times), default=first) - first) // (QUARTER * 2))
    rows, projects = [], {}
    for thing in things:
        projects.setdefault(thing.project, []).append(thing)
    totals = {project: sum(thing.minutes for thing in done) for project, done in projects.items()}
    shares = clock.shares(totals)
    for project, done in projects.items():
        rows.append((f"{project}  {clock.spoken(totals[project])}  {shares[project]}%", None))
        groups = {}
        for thing in done:
            name = thing.title.split(" / ")[0] if thing.place else thing.title or project
            groups.setdefault((name, bool(thing.place)), []).append(thing)
        for (name, _), group in groups.items():
            if len(group) == 1:
                rows.append((f"  {group[0].title or project}", group[0]))
            else:
                rows += [(f"  {name}", None), *((f"    {t.title.partition(' / ')[2] or 'solution'}", t) for t in group)]
    rows = [(shorten(name) if thing else name, thing) for name, thing in rows]
    width = max((wide(name) for name, thing in rows if thing), default=0) + 2
    said = {id(thing): clock.spoken(thing.minutes) if thing.entries else "no time" for thing in things}
    longest = max(map(len, said.values()), default=0)
    hours = "".join(f"{(first.hour + hour) % 24:<4}" for hour in range(0, (halves + 1) // 2, 2))
    lines = [f"{' ' * width}{hours}".rstrip()] if times else []
    for name, thing in rows:
        if not thing:
            lines.append(name)
            continue
        when = lane(thing.entries, first, halves) + "  " if times else ""
        lines.append(f"{name}{' ' * (width - wide(name))}{when}{said[id(thing)]:>{longest}}")
    return lines


def drawn(lines):
    """The times in a total and a picture. Not the names, because a folder could have another one by now"""
    lines = [line.strip() for line in lines]
    return [line for line in lines if TOTAL.fullmatch(line)], sorted(row.groups() for line in lines if (row := LANE.search(line)))


def shorten(name):
    """To 40 columns, where a 日 takes two"""
    if wide(name) <= 40:
        return name
    while wide(name) > 39:
        name = name[:-1]
    return f"{name}…"


# --- the commits --------------------------------------------------------------


def git(*arguments):
    try:
        return subprocess.run(["git", "-C", str(ROOT), *arguments], capture_output=True, text=True, errors="replace", timeout=20)
    except (OSError, subprocess.TimeoutExpired) as error:
        return subprocess.CompletedProcess(arguments, 128, "", str(error))


def commits(day):
    """[(number, date, subject)], the last one first. Without those that only changed the journal. A commit is of the day on which you first
    made it. --since goes by when git last wrote it, which is later if you amended or rebased it."""
    begin, end = (int(clock.morning(one).timestamp()) for one in (day, day + datetime.timedelta(days=1)))
    made = git("log", f"--since=@{begin}", "--abbrev=7", "--format=%h\t%at\t%s", "--", ".", ":!journal", ":!log")
    rows = [tuple(line.split("\t", 2)) for line in made.stdout.splitlines()] if made.returncode == 0 else []
    return [row for row in rows if begin <= int(row[1]) < end]


def commits_in(lines):
    """([(number, [its line, what you indented under it])], every other line), of the lines under Commits"""
    found, others, under = [], [], False
    for line, code in zip(lines, in_code(lines)):
        if not code and (commit := COMMIT.match(line)):
            found.append((commit[1], [line]))
            under = True
        elif under and line[:1].isspace() and line.strip():
            found[-1][1].append(line)
        else:
            others.append(line)
            under = False
    return found, others


def places(numbers, rows):
    """{first seven digits: place in git log}, where the last commit has the lowest. It only takes the whole history if a number isn't in
    these rows. That one is from another day then, or it only changed the journal."""
    found = {number[:7]: place for place, (number, *_) in enumerate(rows)}
    if all(number[:7] in found for number in numbers):
        return found
    wanted = {number[:7]: number for number in sorted([*(number for number, *_ in rows), *numbers], key=len)}
    history = git("rev-list", "HEAD").stdout.split()
    return {number[:7]: place for place, number in enumerate(history) if number.startswith(wanted.get(number[:7], "-"))}


def renumbered(there, place, rows):
    """What you amended or rebased has another number now, and the same date. If you did that on another computer, git doesn't know the
    old number, but it has the same words as one that isn't on the page yet. What you wrote behind it or under it stays."""
    old, on_page, found = [number for number, _ in there if number[:7] not in place], {number[:7] for number, _ in there}, []
    dates = git("log", "--no-walk=unsorted", "--ignore-missing", "--format=%H %at", *old, "--").stdout.split("\n") if old and rows else []
    for number, lines in there:
        if number in old:
            words = lines[0].partition("` ")[2]
            date = next((line.partition(" ")[2] for line in dates if line.startswith(number)), "")
            same = [row for row in rows if (row[1] == date if date else row[2] == words and row[0][:7] not in on_page)]
            if same:
                number, _, subject = max(same, key=lambda row: words.startswith(row[2]) * len(row[2]))
                lines = [f"- `{number}` {words if words.startswith(subject) else subject}", *lines[1:]]
        found.append((number, lines))
    return found


def with_commits(lines, rows):
    """The lines under Commits, in the order of git log: the last commit on top. One that isn't in there is from another repo, or you
    haven't pulled it yet. It stays above the one it was above. Whatever else you wrote goes below them."""
    there, others = commits_in(lines)
    place = places([number for number, _ in there], rows)
    there = renumbered(there, place, rows)
    known = [place[number[:7]] for number, _ in there if number[:7] in place]
    if known and known[0] > known[-1]:  # show used to paint the oldest one first
        there.reverse()
    order, below, on_page = [], float("inf"), {number[:7] for number, _ in there}
    for number, commit in reversed(there):
        below = place.get(number[:7], below)
        order.insert(0, ((below, number[:7] in place), number, commit))
    order += [((place.get(number[:7], -1), True), number, [f"- `{number}` {words}"]) for number, _, words in rows if number[:7] not in on_page]
    order.sort(key=lambda one: one[0])
    same = itertools.groupby(order, lambda one: (one[1][:7], one[2][0].partition("` ")[2], one[2][1:]))  # git can put one there twice
    found = [line for _, (first, *_) in same for line in first[2]]
    others = "\n".join(others).strip("\n")
    return [*found, *(["", *others.split("\n")] if others else [])] if found else lines


# --- painting it --------------------------------------------------------------


def paint(day, text, entries, things, before=None):
    """The page as it should be. `text` is what's there now, or None. `before` are the entries it had when that
    was painted. They tell which lines are ours, because you could write 45m or Linked List: 2 questions too."""
    front, page = split(cut(text)[0]) if text is not None else ("", Part(""))
    past = day < clock.today()
    was = {(thing.project, thing.title): thing for thing in things_of(day, entries if before is None else before, {})}
    gone = was.keys() - {(thing.project, thing.title) for thing in things}  # you took them off the page
    modules = {spelled(thing.place.module) for thing in [*things, *was.values()] if thing.place and thing.place.problem}

    # First take our own lines out, wherever you moved them. Then put them where they belong.
    for part in [page, *page.parts, *(part for section in page.parts for part in section.parts)]:
        part.lines = without_total(part.lines)
        part.before = take_facts(part.lines)
    by_project = {}
    for thing in things:
        by_project.setdefault(thing.project, []).append(thing)
    known = {*projects.load(), *by_project, *(project for project, _ in gone)}
    for project, done in by_project.items():
        section = next((section for section in page.parts if section.title == project), None) or Part(project)
        plain = next((thing for thing in done if not thing.title), None)  # track gym, without saying what
        if plain:
            take_time(section.lines, was.get((project, "")))
        take_count(section.lines, modules)
        section.facts = count(done) or (facts_of(plain) if plain else "")
        for thing in done:
            if thing.title:
                write_facts(thing, was.get((project, thing.title)), past, section, [section, *(s for s in page.parts if s.title not in known)])
        if section not in page.parts and (section.facts or section.parts):  # after the projects that are there
            page.parts.insert(max((i for i, s in enumerate(page.parts, 1) if s.title in known), default=0), section)
    for section in [section for section in page.parts if section.title in known]:
        for part in [part for part in section.parts if not part.facts and (section.title, part.title) in gone]:
            take_time(part.lines, was[section.title, part.title])
            if not any(map(str.strip, part.lines)):
                section.parts.remove(part)
        if (section.title, "") in gone:
            take_time(section.lines, was[section.title, ""])
        if section.title not in by_project:
            take_count(section.lines, modules)
        if section.title not in by_project and not section.parts and not any(map(str.strip, section.lines)):
            page.parts.remove(section)
    add_commits(day, page)
    if not any(section.title == "Notes" for section in page.parts):
        page.parts.append(Part("Notes"))

    blocks = [front.rstrip("\n") or new_front(day), f"# {page.title or f'{day.day}<sup>{ordinal(day.day)}</sup> {day:%B %Y}'}", total_of(things),
              "\n".join(["```text", *picture(things), "```"]) if things else "", "\n".join(page.lines).strip("\n")]
    for section in page.parts:
        if section.title in by_project:
            blocks += [f"## {section.title}", section.facts, "\n".join(section.lines).strip("\n")]
        else:
            blocks.append("\n".join([f"## {section.title}", *section.lines]))
        blocks += ["\n".join([f"### {part.title}", *([part.facts] if part.facts else []), *part.lines]) for part in section.parts]
    blocks.append(comment(entries))
    return "\n\n".join(filter(None, map(str.rstrip, blocks))) + "\n"


def comment(entries):
    lines = [f"{e.start:%H:%M:%S}  {e.end:%H:%M:%S}{'+' if e.goes_on else ' '} {e.kind}  " + e.what.replace("\t", "  ") for e in entries]
    return "\n".join([COMMENT, *lines, "-->"])


def without_total(lines):
    """Without the total and the picture"""
    kept = []
    for code, group in itertools.groupby(zip(in_code(lines), lines), key=lambda pair: pair[0]):
        block = [line for _, line in group]
        if not code:
            kept += [line for line in block if not TOTAL.fullmatch(line.strip())]
        elif not (block[0].startswith("```text") and any(map(ROW.fullmatch, block))):
            kept += block
    return kept


def take_facts(lines):
    """Take out the line about a question, and return it"""
    found = [i for i, (line, code) in enumerate(zip(lines, in_code(lines))) if not code and SOLVED.fullmatch(line.strip())]
    return [lines.pop(i).strip() for i in reversed(found)][-1] if found else ""


def take_count(lines, modules):
    """Take out how many questions it were, but only for modules that you worked on"""
    for i, line in enumerate(lines):
        found = [re.fullmatch(COUNTED, part) for part in line.strip().split(" · ")]
        if all(found) and {part[1] for part in found} <= modules:
            del lines[i]
            return


def take_time(lines, was):
    """Take out how long an activity took: what it `was`, or else a time in the first lines"""
    first = lines[:next((i for i, line in enumerate(lines) if not line.strip() and any(map(str.strip, lines[:i]))), len(lines))]
    ours = facts_of(was) if was else None
    for fits in (lambda line: line.strip() == ours, lambda line: TRACKED.fullmatch(line.strip())):
        if (found := next((i for i, (line, code) in enumerate(zip(first, in_code(first))) if not code and fits(line)), None)) is not None:
            del lines[found]
            return


def write_facts(thing, was, past, section, sections):
    """Under its heading in one of these, because you may have moved it. Or else under a new one in its own section."""
    part = next((part for s in sections for part in s.parts if part.title == thing.title and not part.facts), None)
    if not part:
        part = Part(thing.title)
        section.parts.append(part)
    if not part.before and not any(map(str.strip, part.lines)):  # new here, so with your note. From now on that's yours
        part.lines[:0] = [f"> {line}".rstrip() for attempt in thing.attempts for line in attempts.note_of(attempt)]
    if not thing.place or not thing.place.problem:
        take_time(part.lines, was)
    part.facts = facts_of(thing, part.before, past)


def add_commits(day, page):
    section = next((section for section in page.parts if section.title == "Commits"), None)
    if lines := with_commits(section.lines if section else [], commits(day)):
        if not section:
            section = Part("Commits")
            page.parts.insert(next((i for i, part in enumerate(page.parts) if part.title == "Notes"), len(page.parts)), section)
        section.lines = lines


# --- what's where on a page -----------------------------------------------------


def day_of_attempt(attempt):
    return clock.day_of(datetime.datetime.fromisoformat(attempt.when))


def end_of(lines):
    """Where the comment with the exact times begins"""
    return next((i for i, line in enumerate(lines) if line.startswith("<!-- clock")), len(lines))


def headings(lines):
    """[("##", "Commits", from, to)], with the lines under each heading on a page"""
    end = end_of(lines)
    found = [(i, heading) for i, (line, code) in enumerate(zip(lines[:end], in_code(lines))) if not code and (heading := HEADING.match(line))]
    return [(heading[1], heading[2], start + 1, after) for (start, heading), (after, _) in zip(found, [*found[1:], (end, None)])]


def questions(lines):
    """{title: (from, to)}: the lines under each question on a page, which are those with our line of facts"""
    found = {}
    for size, title, start, after in headings(lines):
        if size == "###" and facts_in(lines[start:after]) is not None:
            found.setdefault(title, (start, after))
    return found


def facts_in(part):
    """The number of our own line, in the lines under a heading. None if there isn't one: you can quote it in a block of code"""
    return next((i for i, (line, code) in enumerate(zip(part, in_code(part))) if not code and SOLVED.fullmatch(line.strip())), None)


def our_line(part):
    return {facts_in(part)}


def times_in(lines):
    """{(section, heading, whether it's a question): what could be a time under it, like 23m [20m, 3m]}. The heading is "" for what's right
    under a section. One of them is ours, unless you typed over it."""
    found, section = {}, ""
    for size, title, start, after in headings(lines):
        section, part = title if size == "##" else section, lines[start:after]
        if (at := facts_in(part)) is not None:
            was = SOLVED.fullmatch(part[at].strip())
            times = [was["spent"] + (was["bursts"] or "")]
        else:
            times = [line.strip() for line, code in zip(part, in_code(part)) if not code and MAYBE_TIME.fullmatch(line.strip())]
        if times:
            found.setdefault((section, title if size == "###" else "", at is not None), times)
    return found


def note_in(part):
    """What you wrote under a question, line by line"""
    return attempts.yours(part, our_line)[1]


def said_in(part):
    """The complexity under a question"""
    return said_on(part[facts_in(part)])


def change_note(day, title, changed):
    """Under a question on the page of that day. `changed` makes the new note of the one that's there now."""
    lines = lines_of(day)
    if where := questions(lines).get(title):
        part = lines[slice(*where)]
        lines[slice(*where)] = attempts.put(part, our_line, changed(note_in(part)), facts_in(part) + 1)
        write(path_of(day), "\n".join(lines))


def change_times(day, entries):
    """The exact times on the page. Nothing else: that follows when it's painted"""
    text, new = path_of(day).read_text(encoding="utf-8"), comment(entries)
    entries_in(new.split("\n")[1:-1], day)  # stops here if nobody could read them any more
    found = CLOCKED.search(text)
    write(path_of(day), f"{text[:found.start()]}{new}\n{text[found.end():]}" if found else f"{text.rstrip()}\n\n{new}\n")


def correct(day, known, entries, now):
    """The page with other exact times, and the clock with it. If they're no other ones, nothing happens. Returns whether they were.
    `known` is what you made them of. Something could have begun since then, and that stays."""
    was = merge(entries_of(day), on_clock(day, now))
    for new in [entry for entry in was if not any(same(entry, other) for other in [*known, *entries])]:
        entries = sorted([*entries, *filter(None, [fit_in(new, entries)])], key=lambda entry: entry.start)
    if entries == was:
        return False
    tell_clock(day, was, entries)
    if path_of(day).exists():
        change_times(day, entries)
        refresh(day, was)
    else:
        update(day, entries)
    return True


def tell_clock(day, was, entries):
    """What you corrected, because the stopwatch and :Time go by the clock. All it can know is that something ended earlier, or that it
    wasn't there. In any other case the page counts."""
    bursts, now, events = clock.around(day), time.time(), []
    old = [entry for entry in from_clock(bursts, now).get(day, []) if entry.old]
    for burst in bursts:
        start = clock.local(burst.start).replace(microsecond=0)
        before, after = (next((entry for entry in some if entry.start == start), None) for some in (was, entries))
        if not before or before == after:
            continue
        if not after or any(is_from(after, one) for one in old):  # you took it away, or put back what it was
            events.append((now, "drop", burst.stamp))
        elif not after.goes_on and (burst.end is None or after.end < clock.local(burst.end).replace(microsecond=0)):
            events.append((max(after.end.timestamp(), burst.start + 0.001), "stop", burst.stamp))
    if events:
        clock.add(*events)
        if not clock.running(clock.recent()):
            clock.tell_prompt()


def change_complexity(day, title, said):
    """The one on the page. Nothing else on that line changes."""
    lines = lines_of(day)
    if where := questions(lines).get(title):
        at = where[0] + facts_in(lines[slice(*where)])
        found = SOLVED.fullmatch(lines[at].strip())
        lines[at] = f"{found[0][:found.end('time')]} · {said}"
        write(path_of(day), "\n".join(lines))


@functools.cache
def seen():
    """{day: {title: {page: your note there, attempts: the one in attempts.md, painted: the complexity on the page, said: the
    one in attempts.md, times: when you were at it, took: how long each attempt says that was}}}, as it was the last time. Not
    everything has to be in there."""
    try:
        found = json.loads(SEEN.read_text(encoding="utf-8"))
        return {day: {title: dict(what) for title, what in titles.items()} for day, titles in found.items()}
    except (OSError, ValueError, TypeError, AttributeError):  # there's none yet, or it's damaged. Then it starts again
        return {}


def remember(day, now):
    """{title: what's different, as in seen()}"""
    known = seen().get(str(day))
    if known is not None and all(known.get(title, {}) | what == known.get(title) for title, what in now.items()):
        return
    SEEN.parent.mkdir(parents=True, exist_ok=True)
    with attempts.alone(SEEN.parent):
        seen.cache_clear()  # another show could have written something in the meantime
        stamp = SEEN.stat().st_mtime_ns if seen() else 0
        known = seen().setdefault(str(day), {})
        for title, what in now.items():
            known[title] = known.get(title, {}) | what
        write(SEEN, json.dumps(seen(), ensure_ascii=False), stamp)


def last_look():
    """(when show last looked at everything you wrote, what time it is now), both by the clock that files get their time from. The
    first one is the time of notes.json itself."""
    if not (SEEN.exists() and seen()):  # there's none yet, or it's damaged
        write(SEEN, "{}", stamp=0)
    last = SEEN.stat().st_mtime_ns
    looked(last)
    now = SEEN.stat().st_ctime_ns
    return last if last <= now else 0, now  # if the clock was ahead then, it says nothing


def looked(moment):
    os.utime(SEEN, ns=(moment, moment))


def changed_at(file):
    """This also notices one from a backup, that has its old date. It works for folders too. 0 if it isn't there."""
    try:
        return file.stat().st_ctime_ns
    except FileNotFoundError:
        return 0


def typed_over(day):
    """Is a time of ours not there any more, under its heading? Then maybe you typed over it, and times.py finds out. It's only loaded
    for that, because it takes as long to load as all the rest does."""
    there = times_in(lines_of(day))
    ours = {(thing.title, bool(thing.place and thing.place.problem)): time_of(thing) for thing in things_of(day, entries_of(day), {}, everything=True)}
    return (any(question and ours.get((title, True), "no time") not in found for (_, title, question), found in there.items())
            or any(not question and not any(time in found for key, found in there.items() if key[1:] == (title, False)) for (title, question), time in ours.items()))


def which(attempt):
    """For notes.json"""
    return f"{attempt.when} {attempt.what} {attempt.code}"


def times_of(thing, on_clock):
    """What the page and attempts.md say about how long it took, for notes.json"""
    entries = [entry for entry in merge(thing.entries, on_clock) if (entry.kind, entry.what) == ("solve", stopwatch.name_of(thing.file))]
    return {"times": [clocked(entry) for entry in entries], "took": [[which(attempt), attempt.time] for attempt in thing.attempts]}


def times_changed(day, things):
    """Does it say something else about these questions than the last time? Or something that show wouldn't write?"""
    things, last = [thing for thing in things if thing.place and thing.place.problem], seen().get(str(day), {})
    clocked_now = on_clock(day, time.time()) if things else []
    return any(last.get(thing.title, {}) | times_of(thing, clocked_now) != last.get(thing.title)
               or not all(OUR_TIME.fullmatch(attempt.time) for attempt in thing.attempts) for thing in things)


def text_of(day):
    """Empty if there's no page"""
    try:
        return path_of(day).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def lines_of(day):
    """[] if there's no page, or if it can't be read. show says what's wrong with it."""
    try:
        return lines_in(path_of(day).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        return []


def lines_in(text):
    """[] if git left a conflict in this page, because then it says two things at once"""
    return [] if CONFLICT.search(text) else text.split("\n")


def new_front(day):
    """The first lines of a new page. Your name is the one on your last page."""
    author = ""
    for earlier in reversed(days()):
        if found := re.search(r'^author: *"?(.*?)"? *$', path_of(earlier).read_text(encoding="utf-8", errors="replace"), re.M):
            author = found[1]
            break
    author = author or git("config", "user.name").stdout.strip()
    return f'---\ndate: {day:%d-%m-%Y}\nauthor: "{author}"\nwork model: ""\n---'


def write(path, text, stamp=None):
    """Whole or not at all. Returns whether anything changed. With a stamp, that's the time it gets."""
    if stamp is None and path.exists() and path.read_text(encoding="utf-8") == text:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    draft = path.with_name(f"{path.name}.{os.getpid()}")  # two shows at once don't get in each other's way
    try:
        draft.write_text(text, encoding="utf-8")
        if stamp is not None:
            os.utime(draft, ns=(stamp, stamp))
        draft.replace(path)
    finally:
        draft.unlink(missing_ok=True)
    return True


def update(day, new, before=None):
    """Paint the page of a day, with these entries from the clock. Returns whether it changed. `before` are the
    entries it had, if you changed them since."""
    path = path_of(day)
    text = path.read_text(encoding="utf-8") if path.exists() else None
    there, made_today = times_on(text or "", day), attempts_on(day)
    entries = merge(there, new)
    if text is None and not entries and not made_today:
        return False
    things = things_of(day, entries, made_today)
    changed = write(path, paint(day, text, entries, things, there if before is None else before))
    painted(day, things)
    return changed


def refresh(day, was=None, again=False):
    """Paint it again, because something else than the clock changed. Returns whether the page did. The rest: see fill_in()"""
    return update(day, [], was) if day == clock.today() else fill_in(day, attempts_on(day), was, again)


def fill_in(day, made_today, was=None, again=False):
    """The page of an older day gets what came after it was painted: a complexity, another try or a commit, and the last commit goes
    on top. Only those lines change. What else was right that day, you can't tell from your code as it is now. Returns whether there
    was anything. `was`: the exact times it had, if you've changed them since. `again`: all of it, because you typed over
    something."""
    path = path_of(day)
    text = path.read_text(encoding="utf-8")
    entries, lines = times_on(text, day), text.split("\n")
    things, where, done = things_of(day, entries, made_today), questions(lines), []

    # These two are all over the page, so then it's painted. Not if it has a question that nobody here knows, which would get lost
    there, right = drawn(lines), drawn([total_of(things), *picture(things)])
    corrected = (entries or was) and there[0] and there != right  # a time, and it could have been the last one
    titles = {title.partition(" / ")[0] for size, title, *_ in headings(lines) if size == "###"}
    another = any(problem.title not in titles for problem in made_today)  # a question, from the website
    if (corrected or another or again) and where.keys() <= {thing.title for thing in [*things, *things_of(day, was or [], made_today)]}:
        return update(day, [], was)

    for thing in things:
        if thing.title in where:
            at = where[thing.title][0] + facts_in(lines[slice(*where[thing.title])])
            was = SOLVED.fullmatch(lines[at].strip())
            now = SOLVED.fullmatch(facts_of(thing, was[0], past=True))
            if now and now["time"] == was["time"]:  # another time: it's something else with that name, or its folder moved
                done.append(thing)
                if now[0] != was[0]:
                    lines[at] = now[0]

    under = {title: (start, after) for size, title, start, after in reversed(headings(lines)) if size == "##"}
    above_notes = under["Notes"][0] - 1 if "Notes" in under else end_of(lines)
    start, after = under.get("Commits", (above_notes, above_notes))
    right = with_commits(lines[start:after], commits(day))
    if commits_in(right)[0] != commits_in(lines[start:after])[0]:
        lines[start:after] = [*["## Commits"] * ("Commits" not in under), *right, ""]
    changed = write(path, "\n".join(lines))
    painted(day, done)
    return changed


def clocked(entry):
    """For notes.json. The end of what's still going on would be different every time"""
    return f"{entry.start:%H:%M:%S}" + ("+" if entry.goes_on else f"  {entry.end:%H:%M:%S}")


def painted(day, things):
    """From now on, another complexity than this one is one that you changed"""
    with contextlib.suppress(OSError):  # the page is right. If this can't be saved, notes.py says so
        remember(day, {thing.title: {"painted": thing.said} for thing in things if thing.said})
