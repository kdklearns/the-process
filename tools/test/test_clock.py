"""The clock itself: what its files mean, and that nothing in there can get lost or run twice."""

import datetime
import re
import subprocess
import sys
import time

from harness import TestCase, dice

FOLDER = "home/.config/the-process/clock"
QUESTION = "neetcode_250/m_01_arrays_and_hashing/q_04_two_sum/Solution"
STOPWATCH = f"home/.config/the-process/stopwatch/{QUESTION.replace('/', '.')}"


class Clock(TestCase):
    def setUp(self):
        super().setUp()
        self.clock = self.project.load("clockme.clock")

    def book(self, *lines, month="2026-11"):
        """Write lines into the clock's file: (seconds, kind, text), where the text of a stop is the start it's for"""
        def text(kind, rest):
            return f"{rest:.3f}" if isinstance(rest, (int, float)) else rest
        self.project.write(f"{FOLDER}/{month}", "".join(f"{when:.3f}\t{kind}\t{text(kind, rest)}\n" for when, kind, rest in lines))

    def bursts(self):
        return [(b.start, b.end, b.what) for b in self.clock.read(self.clock.months())]


class WhatItMeans(Clock):
    def test_a_burst_ends_at_its_stop_or_when_something_else_starts(self):
        self.book((100, "track", "a\tone"), (160, "stop", 100), (200, "track", "b"), (300, "solve", QUESTION), (400, "track", "a\ttwo"))
        self.assertEqual(self.bursts(), [(100, 160, "a\tone"), (200, 300, "b"), (300, 400, QUESTION), (400, None, "a\ttwo")])

    def test_a_stop_only_counts_for_its_own_start(self):
        """nvim pauses a question at the very moment that you type track: whoever is last, b goes on."""
        self.book((100, "solve", QUESTION), (200, "track", "b"), (200.01, "stop", 100))
        self.assertEqual(self.bursts(), [(100, 200, QUESTION), (200, None, "b")])
        self.book((100, "solve", QUESTION), (199.99, "stop", 100), (200, "track", "b"), (250, "stop", 100), (260, "stop", 1))
        self.assertEqual(self.bursts(), [(100, 199.99, QUESTION), (200, None, "b")])

    def test_the_first_stop_wins(self):
        self.book((100, "track", "a"), (160, "stop", 100), (150, "stop", 100), (900, "stop", 100))
        self.assertEqual(self.bursts(), [(100, 150, "a")])

    def test_you_can_say_later_when_you_really_stopped(self):
        self.book((100, "track", "a"), (9000, "track", "b"), (500, "stop", 100))
        self.assertEqual(self.bursts(), [(100, 500, "a"), (9000, None, "b")])

    def test_what_it_said_before(self):
        """A page can still have that, and then it has to follow."""
        for lines, end, was in (
            (((160, "stop", 100),), 160, []), (((160, "stop", 100), (150, "stop", 100)), 150, [160]),
            (((160, "stop", 100), (150, "stop", 100), (155, "stop", 100), (150, "stop", 100), (120, "stop", 100)), 120, [160, 150]),
            (((200, "track", "b"),), 200, []), (((200, "track", "b"), (150, "stop", 100)), 150, [200]),  # only the next one had ended it
            (((200, "track", "b"), (200.01, "stop", 100)), 200, []), (((160, "stop", 100), (200, "track", "b"), (150, "stop", 100)), 150, [160]),
            (((160, "stop", 100), (200, "track", "b"), (160, "stop", 100), (300, "sure", 100)), 160, []),
        ):
            with self.subTest(lines):
                self.book((100, "track", "a"), *lines)
                burst = self.clock.read(self.clock.months())[0]
                self.assertEqual((burst.start, burst.end, burst.was), (100, end, was))

    def test_a_start_in_the_past(self):
        """track b since 14:10, while a has been running since 14:00"""
        self.book((100, "track", "a"), (150, "track", "b"))
        self.assertEqual(self.bursts(), [(100, 150, "a"), (150, None, "b")])
        self.book((50, "track", "z"), (90, "stop", 50), (100, "track", "a"), (300, "drop", 100), (95, "track", "a"))  # a, but earlier
        self.assertEqual(self.bursts(), [(50, 90, "z"), (95, None, "a")])
        self.book((100, "track", "a"), (300, "drop", 100), (200, "track", "a"))  # a, but later
        self.assertEqual(self.bursts(), [(200, None, "a")])
        self.book((100, "track", "a"), (300, "drop", 100), (100, "track", "a"))  # at the same moment
        self.assertEqual(self.bursts(), [(100, None, "a")])

    def test_what_you_took_off_a_page_leaves_a_hole(self):
        self.book((100, "track", "a"), (200, "track", "b"), (300, "track", "c"), (400, "drop", 200))
        self.assertEqual(self.bursts(), [(100, 200, "a"), (300, None, "c")])

    def test_months_follow_each_other(self):
        self.book((100, "track", "a"), month="2026-11")
        self.book((200, "stop", 100), (300, "track", "b"), month="2026-12")
        self.project.write(f"{FOLDER}/now", "not a month")
        self.assertEqual(self.bursts(), [(100, 200, "a"), (300, None, "b")])

    def test_only_the_months_around_a_day(self):
        """With years of it, one day shouldn't read all of them. What it finds has to be the same."""
        die, at = dice(6), datetime.datetime(2026, 1, 1)
        books = {}
        for _ in range(1500):
            at += datetime.timedelta(minutes=die.choice((1, 90, 400, 700)))
            start, end = at, at + datetime.timedelta(minutes=die.choice((1, 60, 200)))
            written = start + datetime.timedelta(minutes=die.choice((0, 0, 0, 30)))  # track x since
            books.setdefault(f"{written:%Y-%m}", []).append(f"{start.timestamp():.3f}\ttrack\ta\tb\n")
            if die.random() < 0.8:  # otherwise the next one ends it
                books.setdefault(f"{end:%Y-%m}", []).append(f"{end.timestamp():.3f}\tstop\t{start.timestamp():.3f}\n")
            at = end
        for month, lines in books.items():
            self.project.write(f"{FOLDER}/{month}", "".join(lines))
        everything, days = self.clock.read(self.clock.months()), {}
        self.assertGreater(len(books), 8)
        for burst in everything:
            days.setdefault(self.clock.day_of(self.clock.local(burst.start)), []).append(burst)
        for day, bursts in days.items():
            self.assertEqual([b for b in self.clock.around(day) if self.clock.day_of(self.clock.local(b.start)) == day], bursts, day)

    def test_lines_that_make_no_sense_are_skipped(self):
        for damage in ("nonsense", "", "100.000\ttrack\t", "100.000\ttrack\t  ", "abc\ttrack\tx", "150.000\tdance\tx", "-1.000\tstop\t100.000",
                       "\x00\x00\x00", "150.000 stop 100.000", "15"):
            with self.subTest(damage):
                self.project.write(f"{FOLDER}/2026-11", f"100.000\ttrack\ta\n{damage}\n200.000\tstop\t100.000\n")
                self.assertEqual(self.bursts(), [(100, 200, "a")])
        self.project.path(f"{FOLDER}/2026-11").write_bytes(b"100.000\ttrack\ta\n\xff\xfe\xfa\n200.000\tstop\t100.000\n")
        self.assertEqual(self.bursts(), [(100, 200, "a")])

    def test_whatever_is_in_it_two_things_never_overlap(self):
        """Thousands of random files, also with starts and stops in the wrong order"""
        die = dice(1)
        for _ in range(1500):
            starts, lines, now = [], [], 1000.0
            for _ in range(die.randint(1, 12)):
                now += die.choice((0, 0.001, 1, 50, 4000))
                kind = die.choice(("track", "track", "solve", "stop", "stop", "drop", "sure"))
                if kind in ("track", "solve"):
                    at = now - die.choice((0, 0, 0, 30, 2000))
                    starts.append(at)
                    lines.append((at, kind, die.choice("abc")))
                elif starts:
                    lines.append((now - die.choice((0, 0, 100)), kind, die.choice(starts)))
            self.book(*lines)
            bursts = self.clock.read(self.clock.months())
            ends = [(b.start, b.end if b.end is not None else float("inf")) for b in bursts]
            for (_, end), (start, _) in zip(sorted(ends), sorted(ends)[1:]):
                self.assertLessEqual(end, start, lines)
            self.assertTrue(all(end > start for start, end in ends), lines)
            self.assertLessEqual(sum(b.end is None for b in bursts), 1, lines)


class WritingItDown(Clock):
    def file(self, month=None):
        return self.project.path(f"{FOLDER}/{month or f'{datetime.date.today():%Y-%m}'}")

    def test_only_you_can_read_it(self):
        self.clock.add((100, "track", "a"))
        self.assertEqual(oct(self.file().stat().st_mode)[-3:], "600")
        self.assertEqual(oct(self.file().parent.stat().st_mode)[-3:], "700")

    def test_after_a_line_that_was_cut_off(self):
        """The disk was full, or the power went out"""
        self.clock.add((100, "track", "a"))
        for cut in ("150.000\ttra", "150.0", "\x00\x00"):
            with open(self.file(), "a") as file:
                file.write(cut)
            self.clock.add((200, "stop", "100.000"))
            self.assertEqual(self.bursts(), [(100, 200, "a")])

    def test_a_computer_whose_date_goes_back(self):
        """Newer lines have to come last, whatever month the computer thinks it is."""
        self.book((100, "track", "a"), month="2031-01")
        self.clock.add((200, "stop", "100.000"))
        self.assertEqual(self.bursts(), [(100, 200, "a")])
        self.assertFalse(self.file().exists())

    def test_it_says_so_when_it_cannot(self):
        self.project.write(FOLDER, "a file where the folder should be")
        with self.assertRaisesRegex(SystemExit, "can't write to .*clock: "):
            self.clock.add((100, "track", "a"))
        self.project.path(FOLDER).unlink()
        folder = self.project.path(FOLDER)
        folder.mkdir()
        folder.chmod(0o500)
        self.addCleanup(folder.chmod, 0o700)
        with self.assertRaisesRegex(SystemExit, "Permission denied"):
            self.clock.add((100, "track", "a"))

    def test_many_at_the_same_time(self):
        """Eight programs that all start and stop things, as fast as they can"""
        program = """
import sys, time
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
from clockme import clock
for i in range(60):
    now = time.time()
    clock.add((now, "track", f"p{sys.argv[2]}\\tjob {i} " + "x" * 200))
    clock.add((time.time(), "stop", f"{now:.3f}"))
"""
        lib = str(self.project.root / "tools/lib")
        running = [subprocess.Popen([sys.executable, "-c", program, lib, str(i)], env=self.project.env) for i in range(8)]
        self.assertEqual([p.wait(60) for p in running], [0] * 8)
        # Who sees a line that's still being written adds an empty one, because it could have been cut off. That's fine.
        lines = [line for line in self.file().read_text().splitlines() if line]
        self.assertEqual(len(lines), 8 * 60 * 2)
        for line in lines:
            self.assertRegex(line, r"^\d+\.\d{3}\t(track\tp\d\tjob \d+ x{200}|stop\t\d+\.\d{3})$")
        bursts = self.clock.read(self.clock.months())
        self.assertTrue(all(b.end is not None for b in bursts))
        for one, next_one in zip(sorted(bursts, key=lambda b: b.start), sorted(bursts, key=lambda b: b.start)[1:]):
            self.assertLessEqual(one.end, next_one.start)


class AQuestionWhoseNvimWasKilled(Clock):
    def running(self, state, start=None):
        """Is a question on the clock that began a while ago, if its own file says this?"""
        self.start = start or time.time() - 5000
        self.book((self.start, "solve", QUESTION))
        if state is not None:
            self.project.write(STOPWATCH, state)
        bursts = self.clock.recent()
        return self.clock.running(bursts), self.clock.loose_end(bursts)

    def test_it_ended_when_it_was_last_seen(self):
        now = time.time()
        burst, loose = self.running(f"300.0 running {now - 20:.1f}\n")
        self.assertEqual((burst.what, loose), (QUESTION, []))  # nvim writes every 30 seconds
        burst, ((when, kind, stamp),) = self.running(f"300.0 running {now - 3000:.1f}\n")
        self.assertIsNone(burst)
        self.assertAlmostEqual(when, now - 3000, delta=0.2)
        self.assertEqual((kind, stamp), ("stop", f"{self.start:.3f}"))

    def test_its_own_file_is_strange_or_gone(self):
        for state in (None, "nonsense\n", "", "300.0 paused\n", "300.0 accepted\n", "300.0 running 5.0\n"):
            with self.subTest(state):
                burst, ((when, _, _),) = self.running(state)
                self.assertIsNone(burst)
                self.assertGreaterEqual(when, float(f"{self.start:.3f}"))
                self.assertLessEqual(when, time.time())


class Days(Clock):
    def day(self, text):
        return str(self.clock.day_of(datetime.datetime.fromisoformat(text)))

    def test_a_day_ends_at_four_in_the_morning(self):
        for moment, day in (("2026-11-13 22:00", "2026-11-13"), ("2026-11-14 00:09", "2026-11-13"), ("2026-11-14 03:59:59", "2026-11-13"),
                            ("2026-11-14 04:00", "2026-11-14"), ("2027-01-01 01:00", "2026-12-31"), ("2028-03-01 02:00", "2028-02-29")):
            self.assertEqual(self.day(moment), day)

    def test_minutes_and_how_they_are_said(self):
        self.assertEqual([self.clock.minutes(s) for s in (0, 29.9, 30, 89, 90, 3600)], [0, 0, 1, 1, 2, 60])
        self.assertEqual([self.clock.spoken(m) for m in (0, 5, 59, 60, 65, 1440)], ["0m", "5m", "59m", "1h 00m", "1h 05m", "24h 00m"])
        times = {text: self.clock.time_in(text) for text in ("9:05", "09:05", "23:59", "0:00", "24:00", "9:5", "9.05", "905", "", "12:60", "-1:00")}
        self.assertEqual([text for text, found in times.items() if found is None], ["24:00", "9:5", "9.05", "905", "", "12:60", "-1:00"])


class NvimReadsItTheSameWay(Clock):
    """stopwatch.lua has to understand the files too. Here it gets a thousand random ones, also with corrections."""

    def test_random_files(self):
        die, wanted, folder = dice(2), [], self.project.path("books")
        for number in range(1000):
            lines, starts, now = [], [], 10000.0
            for _ in range(die.randint(1, 12)):
                now += die.choice((0.5, 1, 50, 4000))
                kind = die.choice(("track", "solve", "stop", "stop", "stop", "drop"))
                at = now - die.choice((0, 0, 0, 0, 30.25, 2000.125))  # since 14:10, or you say later when you stopped
                if kind in ("stop", "drop") and not starts or kind in ("track", "solve") and at in starts:
                    continue
                if kind in ("stop", "drop"):
                    lines.append(f"{at:.3f}\t{kind}\t{die.choice(starts[-3:]):.3f}")
                else:
                    starts.append(at)
                    lines.append(f"{at:.3f}\t{kind}\tthing {len(starts)}")
            if not starts:
                continue
            ours = die.choice(starts)
            split = die.randint(0, len(lines))  # over two months
            for month, part in (("2026-10", lines[:split]), ("2026-11", lines[split:])):
                self.project.write(f"books/{number}/{month}", "".join(line + "\n" for line in part))
            bursts = self.clock.read(sorted((folder / str(number)).iterdir()))
            before = [b.end for b in bursts if b.start != starts[-1]]
            wanted.append((number, f"{ours:.3f}", " ".join([*(f"{b.start:.3f}-{b.end or -1:.3f}" + " ours" * (b.start == ours) for b in bursts),
                                                            f"free {max(before, default=0):.3f}"])))
        script = self.project.write("ask.lua", """
local M = dofile(vim.env.LIB .. '/stopwatch.lua')
local function inside(f, wanted)
  for i = 1, 60 do
    local name, value = debug.getupvalue(f, i)
    if name == wanted then return value end
  end
end
local look = inside(inside(M.toggle, 'start'), 'look')
local _, problem = pcall(function()
  for line in io.lines(vim.env.ASK) do
    local number, stamp = line:match('(%S+) (%S+)')
    local all, free, ours = look({ folder = vim.env.BOOKS .. '/' .. number, stamp = stamp })
    for _, burst in ipairs(all) do
      if not burst.dropped and (not burst.over or burst.over > burst.at) then
        io.write(('%.3f-%.3f%s '):format(burst.at, burst.over or -1, burst == ours and ' ours' or ''))
      end
    end
    io.write(('free %.3f\\n'):format(free))
  end
end)
io.write(problem or '')
vim.cmd('qa!')
""")
        ask = self.project.write("ask", "".join(f"{number} {ours}\n" for number, ours, _ in wanted))
        answered = subprocess.run(["nvim", "--headless", "-u", "NONE", "-c", f"luafile {script}"], capture_output=True, text=True, timeout=60,
                                  env=self.project.env | {"LIB": str(self.project.root / "tools/lib"), "BOOKS": str(folder), "ASK": str(ask)})
        answers = (answered.stdout + answered.stderr).splitlines()
        self.assertEqual(len(answers), len(wanted), "\n".join(answers[-5:]))
        for (number, ours, expected), answer in zip(wanted, answers):
            files = "\n".join(f.read_text() for f in sorted((folder / str(number)).iterdir()))
            self.assertEqual(answer, expected, f"every burst, which one is ours ({ours}), and until when the clock was taken before the last one\n{files}")


class WhatYouSayWithTime(Clock):
    """:Time 5 says how long you've been at it. Here for a thousand random days, and test_track.py has the ones you'd recognize."""

    def test_random_days(self):
        die, now, cases, folder = dice(7), time.time(), [], self.project.path("books")
        for number in range(1000):
            bursts, at = [], now - die.choice((3, 11, 40)) * 3600  # today began 12 to 13 hours ago
            while at < now - 60 and len(bursts) < 9:
                end = min(now - 1, at + die.choice((0.4, 30, 600, 1800, 7200)))
                bursts.append((round(at, 3), round(end, 3), "solve" if die.random() < .7 else "track", die.choice(("mine", "mine", "other"))))
                at = end + die.choice((0.01, 5, 900, 9000, 30000))
            mine = [end - start for start, end, *what in bursts if what == ["solve", "mine"]]
            so_far = die.choice((sum(mine), sum(mine), sum(mine), sum(mine[1:]), sum(mine) + 700))  # you started over, or the clock has less
            seconds = die.choice((0, 7, 300, 900, 3600, int(so_far), int(so_far) + 400, int(sum(mine[:1]))))
            self.project.write(f"books/{number}/{datetime.date.today():%Y-%m}", "".join(
                f"{start:.3f}\t{kind}\t{what}\n{end:.3f}\tstop\t{start:.3f}\n" for start, end, kind, what in bursts))
            cases.append((number, bursts, so_far, die.random() < .3, seconds))
        script = self.project.write("ask.lua", """
local M = dofile(vim.env.LIB .. '/stopwatch.lua')
local function inside(f, wanted)
  for i = 1, 60 do
    local name, value = debug.getupvalue(f, i)
    if name == wanted then return value end
  end
end
local start = inside(M.toggle, 'start')
local look, correct = inside(start, 'look'), inside(start, 'correct')
local _, problem = pcall(function()
  for line in io.lines(vim.env.ASK) do
    local number, so_far, accepted, seconds = line:match('(%S+) (%S+) (%S+) (%S+)')
    local clock = { folder = vim.env.BOOKS .. '/' .. number, name = 'mine', night = tonumber(vim.env.NIGHT) }
    local more, lines, less = correct(clock, look(clock), tonumber(so_far), accepted == 'True', tonumber(seconds))
    io.write(('%.3f %.3f %s\\n'):format(more, less, (lines:gsub('\\t', ' '):gsub('\\n', ' '))))
  end
end)
io.write(problem or '')
vim.cmd('qa!')
""")
        ask = self.project.write("ask", "".join(f"{number} {so_far:.1f} {accepted} {seconds}\n" for number, _, so_far, accepted, seconds in cases))
        night = (datetime.datetime.now().hour - 12) % 24
        answered = subprocess.run(["nvim", "--headless", "-u", "NONE", "-c", f"luafile {script}"], capture_output=True, text=True, timeout=60,
                                  env=self.project.env | {"LIB": str(self.project.root / "tools/lib"), "BOOKS": str(folder), "ASK": str(ask), "NIGHT": str(night)})
        answers = (answered.stdout + answered.stderr).splitlines()
        self.assertEqual(len(answers), len(cases), "\n".join(answers[-5:]))
        morning = datetime.datetime.now().replace(minute=0, second=0, microsecond=0, hour=night)
        morning = (morning - datetime.timedelta(days=morning > datetime.datetime.now())).timestamp()
        shorter = longer = 0
        for (number, bursts, so_far, accepted, seconds), answer in zip(cases, answers):
            with self.subTest(number, bursts=bursts, so_far=so_far, accepted=accepted, seconds=seconds, answer=answer):
                more, less, *stops = answer.split()
                more, less = float(more), float(less)
                ends = {start: end for start, end, *_ in bursts}
                stops = {float(start): float(end) for end, _, start in zip(*[iter(stops)] * 3)}

                left, counted = round(so_far, 1), {}  # what the stopwatch counts, from the last burst back
                for start, end, *what in reversed(bursts):
                    if what == ["solve", "mine"] and left > 0:
                        counted[start] = min(end - start, left)
                        left -= counted[start]
                today = {start: length for start, length in counted.items() if ends[start] > morning}
                earlier = 0 if accepted and not today else sum(counted.values()) - sum(today.values())
                has = sum(today.values())
                wanted = max(0, seconds - earlier) if seconds > earlier - 60 else min(seconds, has)

                self.assertLessEqual(stops.keys(), today.keys())  # nothing else, and no other day
                took = sum(ends[start] - end for start, end in stops.items())
                if has - wanted >= 1.01:
                    self.assertAlmostEqual(has - took, wanted, delta=1.01)
                    self.assertAlmostEqual(took, less, delta=1.01)
                    self.assertEqual(more, 0)
                    shorter += 1
                elif has - wanted < .99:
                    self.assertEqual((stops, less), ({}, 0))
                    self.assertAlmostEqual(more, max(0, wanted - has), delta=.01)
                    longer += more > 0
                for start, end in stops.items():
                    self.assertTrue(start <= end < ends[start])
                    later = [one for one in today if one > start and today[one] > 1.01]
                    self.assertTrue(all(ends[one] - stops[one] >= today[one] - .01 for one in later))  # it goes off the end
        self.assertGreater(min(shorter, longer), 150)
