"""Weeks and months: journal/report/2026/10/26th_OCT_to_01st_NOV_2026.md, and OCT_2026.md for all of it.

They're made from the pages of the days, so nothing in them is written by hand and any of them can be
thrown away. In the files every project has its own grey, because Markdown has no colours.
"""

import calendar
import datetime
import functools
import os

from clockme import clock, page, projects
from command import ROOT, say

REPORT = ROOT / "journal/report"
GREYS = "█▓▒░"
OTHER = "other"
DAY = datetime.timedelta(days=1)


# --- where they are -----------------------------------------------------------


def monday(day):
    return day - DAY * day.weekday()


def week_path(start):
    """A week stays with the month it began in."""
    end = start + DAY * 6
    first = f"{page.name_of(start)}_{start:%Y}" if start.year != end.year else page.name_of(start) if start.month != end.month \
        else page.name_of(start).partition("_")[0]
    return REPORT / f"{start:%Y}/{start:%m}/{first}_to_{page.name_of(end)}_{end:%Y}.md"


def month_path(first):
    return REPORT / f"{first:%Y}/{first:%m}/{page.MONTHS[first.month - 1]}_{first:%Y}.md"


def week_name(start):
    """9 to 15 November 2026, or 26 October to 1 November 2026"""
    end = start + DAY * 6
    first = f"{start.day} {start:%B %Y}" if start.year != end.year else f"{start.day} {start:%B}" if start.month != end.month else start.day
    return f"{first} to {end.day} {end:%B %Y}"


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


def week_lines(start, coloured=False):
    dates = [start + DAY * i for i in range(7)]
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


def month_lines(first, coloured=False):
    """The projects, and a calendar. Everybody can read one."""
    dates = [first + DAY * i for i in range(calendar.monthrange(first.year, first.month)[1])]
    found = dict(zip(dates, map(minutes_on, dates)))
    days = list(found.values()) if coloured else lump(list(found.values()))
    if not (total := together(days)):
        return []
    colours = projects.load() if coloured else {}
    lines = [*sliders(total, painter(list(total), coloured)), "", " " * 9 + "".join(f"{name:^8}" for name in calendar.day_abbr).rstrip()]
    for start in dict.fromkeys(map(monday, dates)):
        week = [start + DAY * i for i in range(7)]
        own = [day for day in week if day in found]
        row = f"{own[0].day:>2}" + (f" to {own[-1].day:<2} " if len(own) > 1 else " " * 7)
        for day in week:
            minutes = found.get(day)
            cell = f"{clock.spoken(sum(minutes.values())) if minutes else '·' if day in found else '':^8}"
            row += projects.paint(cell, colours.get(max(minutes, key=minutes.get))) if minutes else cell
        whole = sum(sum(found[day].values()) for day in own)
        lines.append((row + (f" {clock.spoken(whole):>7}" if whole else "")).rstrip())
    return lines


# --- the files ----------------------------------------------------------------


def write(path, title, days, lines):
    """Without any lines there's nothing in it anymore, so then it goes"""
    if not lines:
        path.unlink(missing_ok=True)
        return
    total, on = summary(days)
    if not page.write(path, "\n\n".join([f"# {title}", f"**{total}** {on}", "\n".join(["```text", *lines, "```"])]) + "\n"):
        os.utime(path)  # it's up to date, so there's no need to look at it the next time


def write_week(start):
    write(week_path(start), week_name(start), [minutes_on(start + DAY * i) for i in range(7)], week_lines(start))


def write_month(first):
    days = [minutes_on(first + DAY * i) for i in range(calendar.monthrange(first.year, first.month)[1])]
    write(month_path(first), f"{first:%B %Y}", days, month_lines(first))


def refresh():
    """Write those that are older than the page of one of their days"""
    newest = {}
    for day in page.days():
        changed = page.path_of(day).stat().st_mtime
        for report in ((week_path, write_week, monday(day)), (month_path, write_month, day.replace(day=1))):
            newest[report] = max(newest.get(report, 0), changed)
    for (path_of, write_it, start), changed in newest.items():
        path = path_of(start)
        if not path.exists() or path.stat().st_mtime < changed:
            write_it(start)
