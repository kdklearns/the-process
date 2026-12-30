"""Weeks and months: journal/report/2026/10/26th_to_31st_OCT_2026.md, and OCT_2026.md for all of it.

A month's folder has only that month's own days, so a week ends where its month does, and the weeks add
up to the month. In the terminal, show week has all seven days.

They're made from the pages of the days, so nothing in them is written by hand and any of them can be
thrown away. In the files every project has its own grey, because Markdown has no colours.
"""

import calendar
import contextlib
import datetime
import functools
import itertools
import re

from clockme import clock, page, projects
from command import ROOT, say

REPORT = ROOT / "journal/report"
GREYS = "█▓▒░"
OTHER = "other"
DAY = datetime.timedelta(days=1)

# What refresh() may take away: a report by its name, also if that has two months in it, as until 30 December 2026,
# and by all that's in it. If you typed something in there, it stays.
NAMED = re.compile(r"(?:\d\d[a-z]{2}_(?:\w+_)?)?[A-Z]{3}_\d{4}\.md")
WRITTEN = re.compile(r"# .*\n\n\*\*.*\*\* on \d+ days?\n\n```text\n[^`]*```\n")


# --- which days, and where they are --------------------------------------------


def week_of(day):
    """All of it, Monday to Sunday"""
    monday = day - DAY * day.weekday()
    return tuple(monday + DAY * i for i in range(7))


def week_in_month(day):
    """Those of its week that are in the same month"""
    return tuple(other for other in week_of(day) if other.month == day.month)


def month_of(day):
    return tuple(day.replace(day=number) for number in range(1, calendar.monthrange(day.year, day.month)[1] + 1))


def week_path(days):
    """26th_to_31st_OCT_2026.md, or 01st_NOV_2026.md if the month has only one day of it"""
    first, last = days[0], days[-1]
    since = "" if first == last else page.name_of(first).partition("_")[0] + "_to_"
    return REPORT / f"{last:%Y}/{last:%m}/{since}{page.name_of(last)}_{last:%Y}.md"


def month_path(day):
    return REPORT / f"{day:%Y}/{day:%m}/{page.MONTHS[day.month - 1]}_{day:%Y}.md"


def week_name(days):
    """9 to 15 November 2026, 1 November 2026, or all of it: 28 December 2026 to 3 January 2027"""
    first, last = days[0], days[-1]
    since = first.day if first.month == last.month else f"{first.day} {first:%B}" if first.year == last.year else f"{first.day} {first:%B %Y}"
    return ("" if first == last else f"{since} to ") + f"{last.day} {last:%B %Y}"


# --- what's in them -----------------------------------------------------------


def minutes_on(day):
    """{project: minutes}, from the page of that day"""
    try:
        file = page.path_of(day).stat()
    except OSError:
        return {}
    return dict(read_minutes(day, file.st_mtime_ns, file.st_size))


@functools.cache
def read_minutes(day, *_):
    found = {}
    try:
        for entry in page.entries_of(day):
            found[entry.project] = found.get(entry.project, 0) + entry.minutes
    except page.Unreadable as error:
        say(f"{error}\n  so it isn't counted here")
    return {project: minutes for project, minutes in found.items() if minutes}


def together(days):
    """{project: minutes}, this project first, then the one you spent most time on, and `other` at the end"""
    found = {}
    for minutes in days:
        for project, number in minutes.items():
            found[project] = found.get(project, 0) + number
    return dict(sorted(found.items(), key=lambda row: (row[0] != clock.MAIN, row[0] == OTHER, -row[1])))


def lump(days):
    """There are only four greys. So if there are more projects, the smallest are one: other"""
    names = list(together(days))
    if len(names) <= len(GREYS):
        return days
    kept = names[:len(GREYS) - 1]
    return [{name: number for name, number in [*((n, m) for n, m in day.items() if n in kept),
                                               (OTHER, sum(m for n, m in day.items() if n not in kept))] if number} for day in days]


def painter(names, coloured):
    """draw(project, length): blocks in its colour, or in its grey"""
    if coloured:
        colours = projects.load()
        return lambda name, length: projects.paint("█" * length, colours.get(name))
    greys = dict(zip(names if clock.MAIN in names else ["", *names] if len(names) < len(GREYS) else names, GREYS))
    return lambda name, length: greys[name] * length


def cells(minutes, size):
    """{project: length}, with `size` minutes in every block. Everything shows, and together it's as long as it should be."""
    exact = {name: number / size for name, number in minutes.items()}
    found = {name: max(1, int(length)) for name, length in exact.items()}
    missing = max(0, int(sum(exact.values()) + 0.5) - sum(found.values()))
    for name in sorted(exact, key=lambda name: found[name] - exact[name])[:missing]:
        found[name] += 1
    return found


def sliders(total, draw):
    """revise  3h 27m  42%  ▓▓▓▓▓▓▓▓▓▓, the longest first"""
    percent, all_of_it = clock.shares(total), sum(total.values())
    said = {name: clock.spoken(number) for name, number in total.items()}
    return [f"{name:<{max(map(len, total))}}  {said[name]:>{max(map(len, said.values()))}}  {percent[name]:>2}%  "
            + draw(name, max(1, int(number * 24 / all_of_it + 0.5)))
            for name, number in sorted(total.items(), key=lambda row: (row[0] == OTHER, -row[1]))]


def summary(days):
    """8h 10m on 2 days"""
    worked = [sum(minutes.values()) for minutes in days if minutes]
    return clock.spoken(sum(worked)), f"on {len(worked)} day{'' if len(worked) == 1 else 's'}"


def week_lines(dates, coloured=False):
    days = [minutes_on(day) for day in dates]
    days = days if coloured else lump(days)
    if not (total := together(days)):
        return []
    draw = painter(list(total), coloured)
    hours = max(1, -(-max(sum(minutes.values()) for minutes in days) // 60))
    lines = [*sliders(total, draw), "", " " * 8 + "".join(f"{hour:<4}" for hour in range(hours)) + f"{hours}h"]
    for day, minutes in zip(dates, days):
        lengths = cells({name: minutes[name] for name in total if name in minutes}, 15)
        bar = "".join(draw(name, length) for name, length in lengths.items())
        gap = " " * (4 * hours + 2 - sum(lengths.values()))
        lines.append(f"{day:%a} {day.day:>2}  " + (f"{bar}{gap}{clock.spoken(sum(minutes.values()))}" if minutes else "·"))
    return lines


def month_lines(dates, coloured=False):
    """The projects, and a calendar. Everybody can read one."""
    found = dict(zip(dates, map(minutes_on, dates)))
    days = list(found.values()) if coloured else lump(list(found.values()))
    if not (total := together(days)):
        return []
    colours = projects.load() if coloured else {}
    lines = [*sliders(total, painter(list(total), coloured)), "", " " * 9 + "".join(f"{name:^8}" for name in calendar.day_abbr).rstrip()]
    for own in dict.fromkeys(map(week_in_month, dates)):
        row = f"{own[0].day:>2}" + (f" to {own[-1].day:<2} " if len(own) > 1 else " " * 7)
        for day in week_of(own[0]):
            minutes = found.get(day)
            cell = f"{clock.spoken(sum(minutes.values())) if minutes else '·' if day in found else '':^8}"
            row += projects.paint(cell, colours.get(max(minutes, key=minutes.get))) if minutes else cell
        whole = sum(sum(found[day].values()) for day in own)
        lines.append((row + (f" {clock.spoken(whole):>7}" if whole else "")).rstrip())
    return lines


# --- the files ----------------------------------------------------------------


def write(path, title, days, lines, stamp):
    """Without any lines there's nothing in it, so then it goes"""
    if not lines:
        path.unlink(missing_ok=True)
        return
    total, on = summary([minutes_on(day) for day in days])
    page.write(path, "\n\n".join([f"# {title}", f"**{total}** {on}", "\n".join(["```text", *lines, "```"])]) + "\n", stamp)


def changed_at(file):
    """A page or its folder. This also notices a page from a backup, that has its old date. 0 if it isn't there."""
    try:
        return file.stat().st_ctime_ns
    except FileNotFoundError:
        return 0


def up_to_date(path, changed):
    """A report has the time of the newest change in the pages of its month, but it was written after that. So if a page
    changes, comes or goes, or if git or somebody else writes in the report, this isn't true anymore."""
    try:
        found = path.stat()
    except FileNotFoundError:
        return False
    return found.st_mtime_ns == changed < found.st_ctime_ns  # git can write a page and a report at the same moment


def refresh():
    """Make those again that aren't up to date, and take away those without a page."""
    ours = set()
    for first, days in itertools.groupby(page.days(), lambda day: day.replace(day=1)):
        days = list(days)
        pages = [page.path_of(day) for day in days]
        changed = max(map(changed_at, (pages[0].parent, *pages)))
        reports = [(week_path(week), week_name(week), week, week_lines) for week in dict.fromkeys(map(week_in_month, days))]
        for path, title, dates, draw in (*reports, (month_path(first), f"{first:%B %Y}", month_of(first), month_lines)):
            ours.add(path)
            if not up_to_date(path, changed):
                write(path, title, dates, draw(dates), changed)
    for path in REPORT.glob("[0-9]*/[0-9]*/*.md"):
        if path not in ours and NAMED.fullmatch(path.name):
            with contextlib.suppress(FileNotFoundError):  # another show was first
                if WRITTEN.fullmatch(path.read_text(encoding="utf-8", errors="replace")):  # you didn't write in it
                    path.unlink()
