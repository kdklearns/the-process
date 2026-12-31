"""How long you were at a question is in three places: the exact times on the page of that day, your time in attempts.md, and the
stopwatch. It's one time. Whichever you change, the others follow, like your note does: see notes.py.

The exact times are the record. An attempt counts every burst since you began, or since the last one that was accepted, also those
of other days. So after a change on one page, later attempts change too. And if you change the time of an attempt, its bursts do.
"""

import datetime
import difflib
import functools
import re
import time
from dataclasses import dataclass, field, replace

import find
import stopwatch
from clockme import clock, page
from command import say
from leet import attempts

SECOND, MINUTE, DAY = datetime.timedelta(seconds=1), datetime.timedelta(minutes=1), datetime.timedelta(days=1)
NEAR = 60  # seconds. What differs less is the same time, because attempts.md only says in which minute an attempt was
LONG_AGO = datetime.datetime(1970, 1, 2)
SPENT = re.compile(r"(?:(\d+):)?(\d+):([0-5]\d)|(\d+)|(?:(\d+) ?h[a-z]*)? ?(?:(\d+) ?m[a-z]*)? ?(?:(\d+) ?s[a-z]*)?")


class Impossible(Exception):
    """What you typed can't be true, and this says why"""


# --- what a time says ---------------------------------------------------------


def parse(text):
    """8m 27s [5m, 3m] -> (507, [5, 3]). You can write 8 min, 8:27 or 8 too, as with :Time. None if it's something else"""
    spent, _, bursts = text.lower().replace("no time", "").partition("[")
    if not (found := SPENT.fullmatch(spent.strip())):
        return None
    hours, minutes, seconds, plain, h, m, s = (int(part or 0) for part in found.groups())
    parts = [parse(burst) for burst in bursts.strip(" ]").split(",")] if bursts.strip(" ]") else []
    return None if None in parts else ((hours + h) * 3600 + (minutes + plain + m) * 60 + seconds + s, [clock.minutes(part) for part, _ in parts])


def spoken(seconds, lengths):
    """8m 27s [5m, 3m], or nothing if there's no time left. What isn't on the clock comes first"""
    bursts = [minutes for minutes in map(clock.minutes, [max(0, seconds - sum(lengths)), *lengths]) if minutes]
    return stopwatch.spoken(seconds, bursts) if seconds >= 1 else ""


# --- which bursts an attempt counts -------------------------------------------


def lengths(entries):
    """[(entry, its seconds)]"""
    return [(entry, (entry.end - entry.start).total_seconds()) for entry in entries]


def total(bursts):
    return sum(seconds for _, seconds in bursts)


@dataclass
class Go:
    """An attempt, or the stopwatch as it is now, and which bursts it counts. attempts.md only has the minute of it. But when these bursts
    made up its time, you know to the second."""

    seconds: float
    entries: list  # yours since the last one that was accepted, until the end of that minute
    when: datetime.datetime
    whole: bool  # then the last burst counts in full. After it was accepted you were done, so if it's longer, you corrected it
    since: datetime.datetime
    attempt: attempts.Attempt = None
    exact: bool = True  # do they make it up at all?
    at: datetime.datetime = None
    left_out: list = field(default_factory=list)  # you started over after these

    @property
    def day(self):
        return clock.day_of(self.when)

    @property
    def over(self):
        """What began since then is for the next one. If you had paused it, only the minute is known, so nothing new goes in there"""
        return self.at if self.at > self.when else min([entry.start for entry in self.entries if entry.start >= self.when], default=self.when + MINUTE)

    def __post_init__(self):
        found = []
        for first in range(len(self.entries) if self.seconds else 0):  # without a time it counted none of them
            its, slack = self.entries[first:], 1 + len(self.entries) - first  # seconds, because the exact times have no parts of them
            off, at = None, None
            if self.until(self.when, its) - slack <= self.seconds <= self.until(self.when + MINUTE, its) + slack:
                off, at = self.moment(its, slack)
            elif self.whole and abs(total(lengths(its)) - self.seconds) <= slack:  # you corrected its last burst, so that ends after it
                off, at = abs(total(lengths(its)) - self.seconds), its[-1].end
            if at:
                found.append((off > 2, first, self.whole and at == self.when, at))
        if found:  # to the second, and rather all of them
            _, first, _, self.at = min(found)
            self.left_out = self.entries[:first]
            return
        self.exact, self.at = False, self.when + MINUTE
        if not self.seconds:  # it counted nothing, so what began in that minute came after it
            self.at = min([entry.start for entry in self.entries if entry.start >= self.when], default=self.at)
        # They say something else. Then it's all of that day, and the days before it if that comes closer
        days = [clock.day_of(entry.start) for entry in self.entries]
        firsts = [i for i in range(len(days)) if days[i] not in days[:i]] + [len(days)] * (self.day not in days)
        self.left_out = self.entries[:min(firsts, key=lambda i: (abs(total(lengths(self.entries[i:])) - self.seconds), -i))]

    def until(self, moment, its):
        return sum(max(0, (min(entry.end, moment) - entry.start).total_seconds()) for entry in its)

    def moment(self, its, slack):
        """(how many seconds it's off, when these made up its time, but not before that minute). It can be in the middle of one, but not an
        accept: that stops the clock. None if that can't be."""
        left, ends, during = self.seconds, [], None
        for entry, length in lengths(its):
            if abs(left - length) <= (slack if self.whole else 2):  # when you had paused it, or when it was accepted
                ends.append((self.whole and entry.end < self.when, abs(left - length), entry.end))
            if left < length:
                during = entry.start + datetime.timedelta(seconds=max(0, left))
                break
            left -= length
        if ends:
            _, off, end = min(ends)
            return off, max(self.when, end)
        return 0, None if self.whole else max(self.when, during or its[-1].end)

    def part(self, entries):
        """[(one of these, how many of its seconds count)]"""
        return [(entry, length if self.whole else min(length, (self.at - entry.start).total_seconds())) for entry, length in lengths(entries)
                if entry.start < self.at and not any(page.same(entry, other) for other in self.left_out)]

    def but(self, seconds, entries):
        """The same one with another time and other exact times. What began after it still did, if you know when it was."""
        entries = [entry for entry in entries if entry.start < self.over or not (self.exact and self.seconds)]
        return replace(self, seconds=seconds, entries=entries, exact=True, at=None, left_out=[])

    def fits(self, minutes):
        """Do they say the same? It can also have more, because the clock had no room for that, or because it's on another computer. Then
        at least the bursts of its day are the same: its last ones are these `minutes`."""
        if self.exact or not self.seconds:
            return True
        if not minutes or abs(sum(minutes) - self.seconds / 60) > len(minutes):
            minutes = [clock.minutes(self.seconds)]
        here = [(entry, length) for entry, length in self.part(self.entries) if clock.day_of(entry.start) == self.day]
        if here and here[0][0].start == clock.morning(self.day):  # it began the day before
            here = here[1:]
        here = [found for _, length in here if (found := clock.minutes(length))]
        return all(abs(one - other) <= 1 for one, other in zip(reversed(here), reversed(minutes)))

    def recount(self, now):
        """(its seconds, how long its bursts are) with these exact times instead of its own ones. None if that changes nothing."""
        had, its = total(self.part(self.entries)), self.part(now)
        has, bursts = total(its), [length for _, length in its]
        if had == has or not self.exact and self.but(self.seconds, now).exact:
            return None  # or it says that already, because you've changed both
        if self.exact:
            return max(0, self.seconds + has - had), bursts  # it keeps its own seconds
        if self.seconds < had or not had:
            return has, bursts  # they said something else before that too. Now it's what the page says
        return has + max(0, self.seconds - max(had, has)), bursts  # and what isn't on the clock


# --- how long the bursts are, once you've changed the time ----------------------


def share_out(had, was, typed, shown=False):
    """(how long each of these bursts is, the seconds that are still missing) after you changed the time from `was` to `typed`, both as
    parse() has them. If you changed a burst between the [ ], that one gets it. What the total has too much comes off the longest one,
    because that's where you forgot to pause. With `shown` that's what a page shows: a sum of whole minutes."""
    if shown:
        whole = [clock.minutes(length) * 60 for length in had]
        found, more = share_out(whole, was, typed)
        return [length if has == minutes else has and length + has - minutes for length, minutes, has in zip(had, whole, found)], more
    (before, old), (after, new) = was, typed
    found, have, shown = list(had), sum(had), [i for i, length in enumerate(had) if clock.minutes(length)]
    if not after or not had or have > before + max(NEAR, 30 * len(had)):
        goal = after  # there's nothing left, or they said something else before. Then this is what you want
    elif have < before - max(NEAR, 30 * len(had)):
        goal = min(have, after) + max(0, after - before)  # first off what isn't on the clock
    else:
        goal = have + after - before

    old = old or ([clock.minutes(before)] if before else [clock.minutes(had[i]) for i in shown])
    if new and new != old:
        matched, its = len(old) <= len(shown), []
        for what, a, b, c, d in difflib.SequenceMatcher(None, old, new, False).get_opcodes():
            if what == "delete" or what == "replace" and b - a == d - c:
                for i in range(max(a, len(old) - len(shown)), b):
                    its.append(shown[i - len(old) + len(shown)])
                    found[its[-1]] = new[c + i - a] * 60 if what == "replace" else 0
            elif what != "equal":
                matched = False
        if after == before:  # that's all you changed
            goal = sum(found) if matched else sum(new) * 60
        elif matched and abs(goal - sum(found)) < NEAR:  # the seconds of the total are for the one that you changed
            longest = max(its, key=lambda i: found[i])
            found[longest] = max(0, found[longest] + goal - sum(found))

    more = goal - sum(found)
    for i in sorted(range(len(found)), key=lambda i: -found[i]):
        less = min(found[i], max(0, -more))
        found[i] -= less
        more += less
    return found, max(0, more)


def free(entries, start, end):
    """The parts of that time in which nothing was on the clock"""
    edges = [start, *(edge for entry in entries if entry.start < entry.end for edge in (entry.start, entry.end)), end]
    return [(max(a, start), min(b, end)) for a, b in zip(edges[::2], edges[1::2]) if max(a, start) < min(b, end)]


def added(entries, start, end, kind, what, since):
    """These exact times with that one. If yours began or ended there, it's a part of that one, but not if that began before `since`: that's
    another go. One of 0 seconds would only be in the way."""
    entries = [entry for entry in entries if entry.start < entry.end]
    mine = [entry for entry in entries if (entry.kind, entry.what) == (kind, what) and entry.start >= since and not entry.goes_on]
    if beside := next((entry for entry in mine if entry.end == start), None) or next((entry for entry in mine if entry.start == end), None):
        entries, start, end = [entry for entry in entries if entry is not beside], min(start, beside.start), max(end, beside.end)
    return sorted([*entries, page.Entry(start, end, kind, what)], key=lambda entry: entry.start)


def put_back(changed, entries, kind, what, seconds, since, limit, burst=None):
    """The clock still knows what you took off before, so if you change your mind, all is as it was. Only of this `burst`, if there's one.
    Another day only gets back exactly what it lost. Returns the seconds that are left."""
    day = clock.day_of(limit)
    ever = page.from_clock(clock.around(day - 31 * DAY, dropped=True), limit.timestamp())
    for entry in sorted((entry for own in ever.values() for entry in own if (entry.kind, entry.what) == (kind, what)), key=lambda entry: entry.start, reverse=True):
        own = clock.day_of(entry.start)
        if seconds >= 1 and since <= entry.start < limit and (not burst or entry.start == burst.start):
            there = changed[own] if own in changed else entries(own)  # it can be empty by now
            for start, end in free(there, entry.start, min(entry.end, limit)):
                size = min(seconds, (end - start).total_seconds())
                if size >= 1 and (burst or own == day or abs((end - start).total_seconds() - seconds) < 3):
                    changed[own] = there = added(there, start, start + round(size) * SECOND, kind, what, since)
                    seconds -= size
    return seconds


def put_in(day, entries, kind, what, seconds, at, since, limit):
    """The exact times of a day, with that many seconds more for this. They were right before `at`, or as near to it as nothing else was
    on the clock, but after `since`. If there's no room for them before it, they were after it, but not after `limit`."""
    left, gaps = round(seconds) * SECOND, free(entries, max(since, clock.morning(day)), min(limit, clock.morning(day) + DAY))
    for start, end in [*((start, min(end, at)) for start, end in reversed(gaps)), *((max(start, at), end) for start, end in gaps)]:
        if left and start < end:
            size = min(left, end - start)
            start, end = (end - size, end) if end <= at else (start, start + size)
            entries, left = added(entries, start, end, kind, what, since), left - size
    if left:
        raise Impossible(f"{day.day} {day:%B} has no room for that")
    return entries


def resize(day, entries, its, was, typed, kind, what, since, limit, shown=False, enough=1):
    """You changed how long this took. `its` are the bursts it was, as [(entry, seconds)], which can be from more than one day. Returns
    {day: its exact times} for every day that changes. `entries` finds those that a day has now. It was all after `since`, until `limit`.
    For `shown` see share_out(). A rest of less than `enough` seconds doesn't matter."""
    right, more = share_out([length for _, length in its], was, typed, shown)
    off = [(entry, round(had - has)) for (entry, had), has in zip(its, right) if round(had - has)]
    went_on = [entry for entry, had in its if entry.start + datetime.timedelta(seconds=had) < entry.end]
    if any(entry.goes_on for entry, _ in off):
        raise Impossible("it's still on the clock. Pause it first, or type :Time in nvim")
    changed = {own: entries(own) for own in [clock.day_of(entry.start) for entry, _ in off]}
    for entry, less in off:
        if less > 0:  # if it went on after the attempt, that part stays
            left = replace(entry, start=entry.start + less * SECOND) if entry in went_on else replace(entry, end=entry.end - less * SECOND)
            own = clock.day_of(entry.start)
            changed[own] = sorted([*(one for one in changed[own] if one.start != entry.start), *[left] * (left.start < left.end)], key=lambda one: one.start)
    for entry, less in off:
        if less < 0 and (left := put_back(changed, entries, kind, what, -less, since, limit, entry)) >= enough:
            own = clock.day_of(entry.start)
            changed[own] = put_in(own, changed[own], kind, what, left, entry.start, since, limit)
    if more >= 1 and (more := put_back(changed, entries, kind, what, more, since, limit)) >= enough:
        there = changed[day] if day in changed else entries(day)
        last = [entry.start for entry in there if (entry.kind, entry.what) == (kind, what) and since <= entry.start < limit and not entry.goes_on]
        changed[day] = put_in(day, there, kind, what, more, max(last, default=limit), since, limit)
    return changed


# --- one solution, everywhere ----------------------------------------------------


class Solution:
    """How long you were at one solution, in all three places"""

    def __init__(self, place, file, website=()):
        """`website`: the numbers of attempts there that were about this one, because they don't say so"""
        self.place, self.file, self.website = place, file, website
        self.what, self.label = stopwatch.name_of(file), place.label(file)
        self.was, self.now, self.at = {}, {}, time.time()  # {day: its exact times}, before the change and after it
        self.known = {}  # {day: all that it has looked at}

    def load(self, day):
        """The exact times of a day, also what the clock has and the page doesn't yet"""
        if day not in self.now:
            self.now[day] = self.was[day] = self.known[day] = page.merge(page.entries_of(day), page.on_clock(day, self.at))
        return self.now[day]

    def mine(self, entries):
        return [entry for entry in entries if (entry.kind, entry.what) == ("solve", self.what)]

    def counting(self, seconds, since, when):
        """(before the change, after it): its exact times from that moment on, until the end of this minute, from old to new. Not further
        back than so many seconds need."""
        was, now, until = [], [], when + MINUTE
        for day in sorted({*page.days(), *self.now}, reverse=True):
            enough = day < clock.day_of(when) and sum(max(0, (min(entry.end, when) - entry.start).total_seconds()) for entry in was) >= seconds
            if day < min(self.now) and (enough or day < clock.day_of(since)):
                break
            if day <= clock.day_of(until) and (day in self.now or self.what in page.text_of(day)):
                try:
                    there = self.now[day] if day in self.now else page.entries_of(day)
                except page.Unreadable:  # you hear that when you open it
                    continue
                for side, entries in ((was, self.was.get(day, there)), (now, there)):
                    side[:0] = [entry for entry in self.mine(entries) if since <= entry.start < until]
        return was, now

    def made(self):
        """Every attempt at it, from old to new"""
        return [attempt for attempt in page.readable(self.place.problem) if attempt.code == self.label or attempt.number in self.website]

    def goes(self, said=None):
        """[(an attempt with what it counted before the change, its exact times after that)], of those that can be different now. `said`
        has what you changed in attempts.md: {number: what it was}."""
        made, first, found = self.made(), clock.morning(min(self.now)), []
        done = [i for i, attempt in enumerate(made) if attempt.accepted and attempt.code == self.label]
        begin = max((i for i in done if moment_of(made[i]) < first), default=0)  # after that one the stopwatch began again
        before = max((i for i in done if i < begin), default=0)  # and after this one the time before
        since = max((moment_of(made[i]) for i in done if i < before), default=LONG_AGO)
        for i, attempt in enumerate(made):
            if i >= begin or i == before:
                spent = parse((said or {}).get(attempt.number, attempt.time)) or parse(attempt.time) or (0, [])
                was, now = self.counting(spent[0], since, moment_of(attempt))
                go = Go(spent[0], was, moment_of(attempt), attempt.accepted, since, attempt)
                found += [(go, now)] * (i >= begin)
                since = go.over if i in done else since
        return found

    def by_the_pages(self, said=None, known=None):
        """[(attempt, its time)] for those that should have another one, now that the pages changed. `said`: see goes(). `known`: the numbers
        of those that were there the last time, or None for all. A new one counted what the page says now, so there it only matters if they
        say something else altogether."""
        found, new = [], []
        for go, now in self.goes(said):
            attempt, text = go.attempt, (said or {}).get(go.attempt.number, go.attempt.time)
            if not (typed := parse(attempt.time)):  # agree() says that nobody can read it
                continue
            if go.seconds and parse(text) and parse(text)[0] and (known is None or attempt.number in known):
                if changed := go.recount(now):
                    text = spoken(*changed)
                found += [(attempt, text)] * (text != attempt.time)
            elif typed[0] and go.day in self.now:
                its = Go(typed[0], now, go.when, go.whole, go.since)
                if not its.fits(typed[1]):
                    new.append((attempt, spoken(total(its.part(now)), [length for _, length in its.part(now)])))
        if any(attempt.accepted for attempt, _ in new):  # until then it hardly matters
            found += new
        return found or self.first_time(known)

    def first_time(self, known):
        """There was no time at all that day, neither on the page nor in attempts.md, and now the page says how long it took"""
        for day in self.now:
            made = [(go, now) for go, now in self.goes() if go.day == day and (known is None or go.attempt.number in known)]
            if made and not self.mine(self.was[day]) and not any(go.attempt.time for go, _ in made):
                go, now = next((one for one in reversed(made) if one[0].attempt.accepted), made[-1])
                if its := go.part(now):
                    return [(go.attempt, spoken(total(its), [length for _, length in its]))]
        return []

    def by_the_attempts(self, said):
        """Now the pages follow, after you changed the time of these attempts: {number: what it was}. Returns those that worked out, and
        whether you only changed what's between the [ ]."""
        done = {}
        for attempt in self.made():
            if attempt.number not in said or not (typed := parse(attempt.time)):
                continue
            before, day = parse(said[attempt.number]) or (0, []), page.day_of_attempt(attempt)
            own = self.what.partition(f"/{self.place.dir.parent.name}/")[2]  # without the folder of its module
            if any(entry.what != self.what and entry.what.endswith(f"/{own}") for entry in self.load(day)):
                say(f"The page of {day.day} {day:%B} stays as it was, because the folder of {self.place.title} had another name then")
                continue
            go, now = next(one for one in self.goes(said if before[0] else None) if one[0].attempt.number == attempt.number)
            if before[0] and (changed := go.recount(now)):  # because of an attempt before this one
                before = changed[0], [minutes for minutes in map(clock.minutes, changed[1]) if minutes]
            new = go.but(typed[0], now)
            its = [minutes for _, length in new.part(now) if (minutes := clock.minutes(length))]
            if not (new.exact and new.part(now) and typed[1] in ([], its, before[1]) and (new.left_out == go.left_out or not before[0])):  # then it says so already
                since = max([go.since, *(entry.end for entry in go.left_out)])
                try:
                    self.now.update(resize(go.day, self.load, go.part(now), before, typed, "solve", self.what, since, go.at))
                except Impossible as problem:
                    if abs(before[0] - typed[0]) > NEAR:
                        say(f"The page can't follow attempts.md of {self.place.title}: {problem}")
                        continue
            done[attempt.number] = before[0] == typed[0]
        return done

    def save(self, changes, typed=(), said=None):
        """The pages, these times in attempts.md, and the stopwatch. Those that you `typed` get the bursts they have now."""
        changes = [change for change in changes if change[0].number not in typed]
        for go, now in self.goes(said) if typed else []:
            if go.attempt.number in typed and (seconds := parse(go.attempt.time)[0]):
                new, only = go.but(seconds, now), typed[go.attempt.number]
                its = (new if new.exact else go).part(now)
                text = spoken(total(its) if only and not new.exact else seconds, [length for _, length in its])
                changes += [(go.attempt, text)] * (parse(text) != parse(go.attempt.time))  # 8m stays 8m
        if any([page.correct(day, self.known[day], entries, self.at) for day, entries in self.now.items()]):
            refresh_reports()
        self.save_stopwatch(changes, said)
        attempts.change_times(self.place.problem, changes)
        for day in {*self.now, *(page.day_of_attempt(attempt) for attempt, _ in changes)}:
            if page.path_of(day).exists() and (day in self.now or "took" in self.last(day)):
                page.remember(day, {page.title_of(self.place, self.file, day): self.state(day)})

    def save_stopwatch(self, changes, said):
        """If you go on, or submit it, it counts from there"""
        if not (found := stopwatch.look(self.file)):
            return
        seconds, state, moment = found
        done = [go for go, _ in self.goes(said) if go.attempt.accepted and go.attempt.code == self.label]
        when, since = clock.local(moment), done[-1].over if done else LONG_AGO
        if done and state == "accepted":
            last, had = done[-1].attempt, done[-1].seconds
            if abs(had - seconds) < 2:  # then it says how long that one took
                has, _ = parse(next((text for attempt, text in changes if attempt.number == last.number), last.time)) or (had, [])
                if has != had:
                    stopwatch.correct(self.file, max(0, seconds + has - had), state, moment)
                return
            when, since = done[-1].when, done[-1].since
        was, now = self.counting(seconds, since, when)
        if seconds < 1 and total(lengths(was)) > 1 + len(was):
            return  # you started over
        running = [entry for entry in was if entry.goes_on]  # nvim sees on the clock itself what happens to that one
        now = [entry for entry in now if not any(page.same(entry, one) for one in running)] + running
        if changed := Go(seconds, was, when, True, since).recount(now):
            stopwatch.correct(self.file, changed[0], state, moment)

    def last(self, day):
        """What notes.json has about it"""
        return page.seen().get(str(day), {}).get(page.title_of(self.place, self.file, day), {})

    def state(self, day):
        """For notes.json, to know the next time what you changed since"""
        its = {"took": [[page.which(attempt), attempt.time] for attempt in self.made() if page.day_of_attempt(attempt) == day]}
        its |= {"times": [page.clocked(entry) for entry in self.mine(self.now[day])]} if day in self.now else {}
        return its | ({"typed": False} if self.last(day).get("typed") else {})

    def settle(self, day, choose):
        """You changed something in another editor or with :Time, or git did. Returns whether all three say the same now."""
        last, now, by_hand = self.last(day), self.load(day), False
        if "times" in last:
            on_clock, there = page.on_clock(day, self.at), page.entries_of(day)
            before = page.entries_in([f"{line}  solve  {self.what}" for line in last["times"] if line[-1] != "+"], day)
            ours = {entry.start for entry in on_clock}  # what still went on then and isn't one of these, was on another computer
            before += [entry for entry in self.mine(there) if f"{entry.start:%H:%M:%S}+" in last["times"] and entry.start not in ours]
            before = sorted([*before, *(entry for entry in there if not self.mine([entry]))], key=lambda entry: entry.start)
            self.was[day] = page.merge(before, [entry for entry in on_clock if not entry.old])
            typed = last.get("typed")  # then the clock knows that already
            before = self.was[day] if typed else page.merge(before, on_clock)  # and with what you said with :Time
            by_hand = self.mine(before) != self.mine(now)

        made = self.made()
        unread = {attempt.number for attempt in made if not parse(attempt.time)}
        said = {number: was for number, was in typed_since(last.get("took", []), made).items() if number not in unread}
        known = {attempt.number for attempt in made if page.which(attempt) in dict(self.last(page.day_of_attempt(attempt)).get("took", []))}
        changes = self.by_the_pages(said, known)

        def lost(attempt, text):
            """Would a time disappear that you haven't changed yourself?"""
            here, there = ((parse(spent) or (0,))[0] for spent in (text, attempt.time))
            return abs(here - there) > NEAR and (attempt.number not in known or (here if not by_hand else there or said) and (by_hand or said))

        by_the_page, asked = by_hand or not said, [change for change in changes if lost(*change)]
        if by_hand and said and not any(attempt.number in said for attempt, _ in asked):  # you've changed both, and they say the same
            asked, changes = [], [change for change in changes if change[0].number not in said]
        if asked:
            attempt, text = max(asked, key=lambda change: (change[0].accepted, change[0].number))
            options = [("on the page", [text or "no time"]), ("in attempts.md", [attempt.time or "no time"])]
            if not by_hand:
                options.reverse()  # what you changed last goes first
            picked = choose(options) if choose else None
            if picked is None:
                return False
            by_the_page = options[picked][0] == "on the page"

        if by_the_page:
            if by_hand:
                page.tell_clock(day, before, now)
                if page.refresh(day, before):  # stats doesn't paint it before that
                    refresh_reports()
            self.save(changes, said=said)
        elif said or attempt.number not in known:
            said = said or {attempt.number: ""}
            typed = self.by_the_attempts(said)
            self.save([change for change in self.by_the_pages(said, known) if change[0].number not in said], typed, said)
        else:  # the page goes back to what it was
            self.now[day] = before
            self.save([])
        return True


def refresh_reports():
    from clockme import report  # only show has it already
    report.refresh()


def moment_of(attempt):
    """The minute in which you handed it in"""
    return datetime.datetime.fromisoformat(attempt.when)


def typed_since(before, made):
    """{number: the time it had}, for the attempts that have another one now. `before`: [(which attempt, its time)]"""
    left, found = {}, {}
    for name, spent in before:
        left.setdefault(name, []).append(spent)
    for attempt in made:
        if (had := left.get(page.which(attempt))) and (spent := had.pop(0)) != attempt.time:
            found[attempt.number] = spent
    return found


# --- what the commands use -----------------------------------------------------


def solution_of(thing):
    return Solution(thing.place, thing.file, [attempt.number for attempt in thing.attempts if attempt.code == "website"])


def agree(day, things, choose=None):
    """Make the three say the same about these questions, on the page of that day. choose(title, options) lets you pick if you have to.
    Returns the titles where you still can."""
    left, on_clock = [], None
    if not page.CLOCKED.search(page.text_of(day)):
        return left  # they're gone from the page, so nobody can tell what you changed
    for thing in things:
        if thing.place and thing.place.problem:
            on_clock = on_clock or page.on_clock(day, time.time())
            if unread := [attempt.time for attempt in thing.attempts if not parse(attempt.time)]:
                say(f"attempts.md of {thing.title} has a time that I can't read: {unread[0]}. Write it like 8m, or 8m 27s")
            last = page.seen().get(str(day), {}).get(thing.title, {})
            if last | page.times_of(thing, on_clock) != last and not solution_of(thing).settle(day, choose and functools.partial(choose, thing.title)):
                left.append(thing.title)
    return left


def page_changed(day, was, now):
    """You changed the exact times of a day in nvim, so the rest follows"""
    for thing in page.things_of(day, [*was, *now], page.attempts_on(day), everything=True):
        if thing.place and thing.place.problem:
            solution = solution_of(thing)
            before, after = ([(entry.start, entry.end) for entry in solution.mine(entries)] for entries in (was, now))
            if before != after:
                solution.was[day], solution.now[day], solution.known[day] = was, now, [*was, *now]
                solution.save(solution.by_the_pages())


def saved_attempts(problem, text):
    """You changed the time of attempts in nvim, so the rest follows. `text` is what attempts.md said before. Returns the days that changed."""
    made = attempts.load(problem)[2]
    try:
        said = typed_since([(page.which(attempt), attempt.time) for attempt in attempts.load(problem, text)[2]], made)
    except SystemExit:
        return set()  # nobody could read it, and that's what you've just corrected
    place, solutions, changed = find.Place(problem.dir, problem), {}, set()
    for attempt in made:
        day = page.day_of_attempt(attempt)
        if attempt.number in said:
            entries = page.merge(page.entries_of(day), page.on_clock(day, time.time()))
            if entries or page.path_of(day).exists():
                things = page.things_of(day, entries, {problem: [one for one in made if page.day_of_attempt(one) == day]})
                thing = next(thing for thing in things if attempt in thing.attempts)
                website, its = solutions.setdefault(thing.file, (set(), []))
                website |= {*solution_of(thing).website}
                its.append(attempt)
    for file, (website, its) in solutions.items():
        solution = Solution(place, file, website)
        before = {attempt.number: said[attempt.number] for attempt in its}
        typed = solution.by_the_attempts(before)
        if solution.now:
            solution.save([change for change in solution.by_the_pages(before) if change[0] not in its], typed, before)
        changed |= solution.now.keys()
    return changed


def typed_on_page(day, text=None):
    """You changed a time where you read it, under a heading on the page. Then the exact times follow, and with those everything else.
    `text` is the page before that. In another editor nobody saw it, but there its total and picture still say what the exact times do.
    Returns whether you did."""
    lines = page.lines_of(day)
    try:
        now = page.entries_of(day)
        was = page.times_on(text, day) if text else now
    except page.Unreadable:
        return False  # show says so
    new, old = page.times_in(lines), page.times_in(page.lines_in(text)) if text else {}
    things = page.things_of(day, was, page.attempts_on(day)) if new else []
    typed, missing = [], False
    for thing in things:
        question = bool(thing.place and thing.place.problem)
        where = [key for key in new if key[1:] == (thing.title, question) and (thing.place or key[0] == thing.project)]
        key = min(where, key=lambda key: key[0] != thing.project, default=None)
        there = [time for time in new.get(key, []) if question or parse(time)]
        if there and page.time_of(thing) not in there and len(came := [time for time in there if time not in old.get(key, [])]) == 1:
            typed.append((thing, came[0]))  # ours is gone, and there's one in its place
        missing |= bool(thing.entries and not there)
    if not typed or not text and (missing or page.drawn(lines) != page.drawn([page.total_of(things), *page.picture(things)])):
        return False  # if something is missing, its folder had another name then
    first, questions = now, {}
    for thing, spent in typed:
        kind, what = (thing.entries[0].kind, thing.entries[0].what) if thing.entries else ("solve", stopwatch.name_of(thing.file))
        its = [entry for entry in now if (entry.kind, entry.what) == (kind, what)]
        if its != thing.entries:
            continue  # if you changed the exact times too, those count
        if not (minutes := parse(spent)):
            say(f"I can't read this time: {spent}. Write it like 8m")
            continue
        since, limit = clock.morning(day), min(clock.local(time.time()).replace(microsecond=0), clock.morning(day) + DAY)
        if thing.place and thing.place.problem:  # it stays in the same go
            solution = solution_of(thing)
            solution.load(day)
            for go, _ in solution.goes():
                if go.whole and its and go.at <= its[-1].start:
                    since = max(since, go.over)
                elif go.whole or not its:
                    limit = min(limit, go.at)
        try:
            before, more = parse(page.time_of(thing)), 0
            for enough in (30, *[1] * 9):  # rather what the clock had. Else until it shows what you typed, also if its minutes are here and there
                right = resize(day, lambda _: now, lengths(its), before, (max(0, minutes[0] + more), minutes[1]), kind, what, since, limit, True, enough).get(day, now)
                off = clock.minutes(minutes[0]) - sum(entry.minutes for entry in right if (entry.kind, entry.what) == (kind, what))
                if not off or minutes[0] == before[0]:  # or you only changed what's between the [ ]
                    break
                more += off * (0 if enough > 1 else 30 if abs(off) == 1 else 60)
            now = right
            if thing.place:
                questions[thing.title] = {"typed": True}
        except Impossible as problem:
            say(f"{thing.title or thing.project} stays as it was: {problem}")
    if now == first:
        if not text:  # it can't be true, or it's the same in other words
            page.refresh(day, again=True)
        return False
    if text:  # then show paints it, and tells the clock
        page.change_times(day, now)
    else:
        page.remember(day, questions)  # until attempts.md says the same
        page.correct(day, first, now, time.time())
        refresh_reports()
    return True
