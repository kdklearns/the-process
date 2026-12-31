"""What you write about a question is in two files: under an attempt in attempts.md, and on the page of that day. It's one
note. Whichever file you change, the other one follows. The same goes for the complexity, and for the time: see times.py.

After :w in nvim the other file gets the same change. What you changed in any other editor, show and stats find the next
time, whatever you open. notes.json has what both files said the last time, and that tells what you changed since. If
something of yours would disappear by that, you choose which of the two stays.
"""

import functools
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from clockme import clock, page
from command import pick, say
from leet import attempts


@dataclass
class Note:
    """What both files say about one question on one day"""

    thing: page.Thing
    here: list  # on the page, line by line
    under: list  # in attempts.md: the lines under each attempt of that day
    said: str  # the complexity on the page

    @property
    def there(self):
        return together(self.under)

    @property
    def best(self):
        """The attempt that gets a whole new note: the last one that was accepted, or else the last one"""
        return max(range(len(self.under)), key=lambda i: (self.thing.attempts[i].accepted, i))


def together(under):
    return [line for lines in under for line in lines]


def words(lines):
    return Counter(filter(None, lines))


# --- both files ---------------------------------------------------------------


def on_page(lines, things):
    """Those of these questions that you have attempts at, with what these lines of a page say about them"""
    where = page.questions(lines)
    for thing in things:
        if thing.attempts and thing.title in where:
            part = lines[slice(*where[thing.title])]
            yield Note(thing, page.note_in(part), [attempts.note_of(attempt) for attempt in thing.attempts], page.said_in(part))


def in_conflict(problem):
    """git can leave two versions in attempts.md. Until you've solved that, nobody knows what you wrote. Returns what to say then."""
    if page.CONFLICT.search(attempts.path_of(problem).read_text(encoding="utf-8", errors="replace")):
        return f"git left a conflict in attempts.md of {problem.title}. Solve that first"


def by_day(made):
    """{day: attempts}"""
    found = {}
    for attempt in made:
        found.setdefault(page.day_of_attempt(attempt), []).append(attempt)
    return found


def write(day, note, here, under):
    if here != note.here:
        page.change_note(day, note.thing.title, lambda _: here)
    if changes := [change for change in zip(note.thing.attempts, note.under, under) if change[1] != change[2]]:
        attempts.change_notes(note.thing.place.problem, changes)


# --- bringing them together ---------------------------------------------------


def common(lines, others):
    """Those of these lines that the others have too"""
    left, found = words(others), []
    for line in lines:
        if not line or left[line] > 0:
            found.append(line)
            left[line] -= 1
    return found


def merged(note, was_here, was_there):
    """(the note on the page, those under the attempts), once each has what you changed in the other"""
    def follow(here, under, was_here, was_there):
        return attempts.follow([here], was_there, together(under))[0], attempts.follow(under, was_here, here, note.best)

    here, under = follow(note.here, note.under, was_here, was_there)
    if words(here) != words(together(under)):  # they differed before that too, so each gets what it doesn't have
        here, under = follow(here, under, common(here, together(under)), common(together(under), here))
    if here != together(under):
        under = attempts.follow(under, together(under), here, note.best)  # in the same order
    return here, under


def agree(day, made=None, before=None, ask=False):
    """Make the page of this day and attempts.md say the same. `before` is what a file said before you changed it in nvim, just
    now: {title: {"page" or "attempts": note}}. With `ask` you choose if you have to. Returns how you still can."""
    if not page.lines_of(day):
        return ""  # git left a conflict in it, and show says so
    if made is None:  # the page itself could be different
        typed_on_page(day)
    things = page.things_of(day, page.entries_of(day), page.attempts_on(day) if made is None else made, everything=True)
    if made is not None:
        things = [thing for thing in things if thing.attempts]
    unsolved = {thing.title: problem for thing in things if thing.attempts and (problem := in_conflict(thing.place.problem))}
    things = [thing for thing in things if thing.title not in unsolved]
    two, now = [], {}
    if page.times_changed(day, things):
        from clockme import times
        two = times.agree(day, things, functools.partial(select, day, "time") if ask else None)
    known = page.seen().get(str(day), {})
    for note in on_page(page.lines_of(day), things):
        title = note.thing.title
        last = known.get(title, {})
        if new := decide(day, note, last, (before or {}).get(title, {}), ask):
            write(day, note, *new)
            now[title] = {"page": new[0], "attempts": together(new[1])}
        if said := agree_on_complexity(day, note, last, ask):
            now[title] = now.get(title, {}) | said
        if (new is None or said is None) and title not in two:
            two.append(title)
    page.remember(day, now)
    name = "today" if day == clock.today() else f"{day.day} {day:%b}".lower()
    return "\n".join([*unsolved.values(), *[f"{' and '.join(two)} differ{'s' * (len(two) == 1)} in attempts.md. To choose: show {name}"] * bool(two)])


def typed_on_page(day):
    """You typed over a time on this page, in another editor. That has to be done before it's painted. Returns whether you did."""
    if not page.typed_over(day):
        return False
    from clockme import times
    return times.typed_on_page(day)


def look(day, made=None, ask=False):
    """The same for a command that does something else too. If a file can't be changed it still can do that, so this returns why."""
    try:
        return agree(day, made, ask=ask)
    except (OSError, page.Unreadable) as error:
        return str(error)


def decide(day, note, last, before, ask):
    """(the note on the page, those under the attempts), as they should be. None if only you know."""
    now = {"page": note.here, "attempts": note.there}
    if now | before != now:  # you've just changed it, and that's how you want it
        return merged(note, *(now | before).values())
    if note.here == note.there:
        return note.here, note.under
    if "page" in last:
        was = last["page"], last["attempts"]
        replaced = (words(was[0]) - words(note.here)) & (words(was[1]) - words(note.there))  # the same line in both
    else:
        was, replaced = (common(note.here, note.there), common(note.there, note.here)), True  # nobody knows which is newer
    here, under = merged(note, *was)
    gone = words(note.here) - words(here) or words(note.there) - words(together(under))
    if gone or replaced and words(note.here) - words(note.there) and words(note.there) - words(note.here):
        return choose(day, note, was) if ask else None
    return here, under


def agree_on_complexity(day, note, last, ask):
    """What both say now, or None if you still have to choose. The one that you changed counts. The page can also have it from
    your code. attempts.md doesn't get that one, because submit puts it there."""
    if not note.said:  # it wasn't accepted yet when the page was painted
        return {}
    thing, past = note.thing, day < clock.today()
    attempt, there = page.said_by(thing)
    if note.said == there:
        return {"painted": there, "said": there}
    said, painted = page.complexity_of(thing, note.said, past), page.complexity_of(thing, "", past)
    if said != note.said:
        page.change_complexity(day, thing.title, said)
    taken_out = there == attempts.UNKNOWN and said == last.get("said") != painted
    if not attempt or said == there or not taken_out and not page.changed(thing, note.said):
        return {"painted": said, "said": there}
    if taken_out or there != last.get("said") and not said.startswith(there.partition("?")[0]):  # you changed both
        chosen = select(day, "complexity", thing.title, [("on the page", [said]), ("in attempts.md", [there])]) if ask else None
        if chosen is None:
            return None
        if chosen:
            page.change_complexity(day, thing.title, painted)
            return {"painted": painted, "said": there}
    attempts.change_complexity(thing.place.problem, attempt, said)
    return {"painted": said, "said": said}


# --- when only you know -------------------------------------------------------


def choose(day, note, was):
    """The same as decide(), after you've seen both. None if you'd rather do it later."""
    here, there = note.here, note.there
    options = [("on the page", here, (here, attempts.follow(note.under, there, here, note.best))),
               ("in attempts.md", there, (attempts.follow([here], here, there)[0], note.under))]
    if was[0] == here and was[1] != there:
        options.reverse()  # what you changed last goes first
    both = merged(note, common(here, there), common(there, here))
    if words(both[0]) not in (words(here), words(there)):
        options.append(("both", both[0], both))
    chosen = select(day, "note", note.thing.title, [option[:2] for option in options])
    return None if chosen is None else options[chosen][2]


def select(day, what, title, options):
    """The number of the one that you pick, or None for Esc"""
    import shutil
    import tempfile
    when = "" if day == clock.today() else f", {day.day} {day:%B}"
    rows = [f"{name:<16}{' / '.join(' '.join(line.split()) for line in lines if line) or '(nothing)'}" for name, lines in options]
    with tempfile.TemporaryDirectory() as folder:
        files = [None] * len(rows)
        if max(map(attempts.width, rows)) > shutil.get_terminal_size().columns - 4:  # then you see all of it below them
            files = [Path(folder) / f"{number}.md" for number in range(len(rows))]
            for file, (_, lines) in zip(files, options):
                file.write_text("\n".join(lines) + "\n", encoding="utf-8")
        try:
            return pick(f"{title}{when}: which {what} do you keep, in both files?  Esc: later", [*zip(rows, files)], below=True)[0]
        except SystemExit:
            return None


# --- what the commands use ----------------------------------------------------


def look_around(opened=None, ask=False):
    """look() at everything that was written since the last time, by whatever editor or by git: pages and attempts.md. And at the day
    or the question that you open now. Says what's left for you to do, and returns that too."""
    try:
        last, now = page.last_look()
    except OSError as error:  # then nobody can tell what you changed
        say(error)
        return str(error)
    said, days = [], {day: None for day in page.days() if day == opened or page.changed_at(page.path_of(day)) >= last}
    for problem, disk in attempts.files():
        if problem == opened or disk.st_ctime_ns >= last:
            try:
                made = by_day(attempts.load(problem)[2])
            except SystemExit as error:
                said.append(str(error))
                continue
            for day in made:
                if page.path_of(day).exists() and days.setdefault(day, {}) is not None:  # None is every question of that day
                    days[day][problem] = made[day]
    said += filter(None, [look(day, days[day], ask) for day in sorted(days)])
    if not said:  # or else it looks there again the next time
        page.looked(now)
    for one in said:
        page.complain(one)
    return "\n".join(said)


def about(problem):
    """look() at every day of one question, before submit shows you the note that you have"""
    for day, made in by_day(page.readable(problem)).items():
        if page.path_of(day).exists():
            look(day, {problem: made}, ask=True)


def gist_on_page(day, title):
    """The part of your note under a question that submit shows"""
    lines = page.lines_of(day)
    where = page.questions(lines).get(title)
    return attempts.gist(lines[slice(*where)], page.note_in(lines[slice(*where)])) if where else []


def saved_page(day, text):
    """{title: {"page": note}}, from the page as you saw it before your :w. A complexity that you changed goes to attempts.md right
    away, because show paints the page from there."""
    def said(lines):
        return {title: page.said_in(lines[slice(*part)]) for title, part in page.questions(lines).items()}

    old, now = page.lines_in(text), page.lines_of(day)
    then = said(old)
    changed = {title for title, complexity in said(now).items() if complexity != then.get(title, complexity)}
    for note in on_page(now, page.things_of(day, page.entries_of(day), page.attempts_on(day))) if changed else []:
        attempt, there = page.said_by(note.thing)
        if note.thing.title in changed and attempt and there != note.said and not in_conflict(note.thing.place.problem):
            attempts.change_complexity(note.thing.place.problem, attempt, note.said)
    return {title: {"page": page.note_in(old[slice(*part)])} for title, part in page.questions(old).items()}


def saved_attempts(problem, text):
    """{day: {title: {"attempts": note}}}, from attempts.md as you saw it before your :w. Only the days where something changed. A
    complexity that you changed goes to the page right away."""
    now, old, found = by_day(attempts.load(problem)[2]), {}, {}  # stops here if nobody can read it any more
    if unsolved := in_conflict(problem):
        say(unsolved)
        return {}
    if not page.CONFLICT.search(text):
        try:
            old = by_day(attempts.load(problem, text)[2])
        except SystemExit:
            pass  # nobody could read it, and that's what you've just corrected
    for day in now.keys() | old.keys():
        if old.get(day) == now.get(day) or not page.path_of(day).exists():
            continue
        try:
            entries = page.entries_of(day)
        except page.Unreadable as error:  # the other days can still follow
            say(error)
            continue
        then, new = ({thing.title: thing for thing in page.things_of(day, entries, {problem: made.get(day, [])}) if thing.attempts} for made in (old, now))
        found[day] = {title: {"attempts": together(map(attempts.note_of, thing.attempts))} for title, thing in then.items()}
        for title in then.keys() & new.keys():
            if page.said_by(then[title])[1] != page.said_by(new[title])[1]:
                said = page.complexity_of(new[title], "", day < clock.today())
                page.change_complexity(day, title, said)
                page.remember(day, {title: {"painted": said}})  # so it's no change of yours on the page
    return found
