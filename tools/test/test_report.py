"""Weeks and months: they're made from the pages of the days, and every number in them has to add up."""

import datetime
import re

from harness import dice
from test_show import LOG, Show

REPORT = "journal/report"
WEEK = f"{REPORT}/2026/10/26th_OCT_to_01st_NOV_2026.md"
MONTH = f"{REPORT}/2026/10/OCT_2026.md"


def minutes(text):
    """1h 05m -> 65"""
    hours, rest = re.fullmatch(r"(?:(\d+)h )?(\d+)m", text).groups()
    return int(hours or 0) * 60 + int(rest)


class Report(Show):
    def setUp(self):
        super().setUp()
        self.project.write("journal/projects.tsv", "the-process\t#a6d189\ncore-java\t#e5c890\nrevise\t#f4b8e4\nlog\t#8caaee\n")

    def day(self, date, *spans, name=None):
        """A page with these times: ("09:00", "10:30", "core-java", "L28")"""
        day = datetime.date.fromisoformat(date)
        name = name or f"{day.day:02}{'th' if 10 < day.day < 14 else {1: 'st', 2: 'nd', 3: 'rd'}.get(day.day % 10, 'th')}_{day:%b}_{day.year}".upper().replace("TH_", "th_") \
            .replace("ST_", "st_").replace("ND_", "nd_").replace("RD_", "rd_")
        lines = "".join(f"{start}  {end}  track  {project}  {what}\n" for start, end, project, what in spans)
        self.project.write(f"{LOG}/{day:%Y}/{day:%m}/{name}.md", f"# a day\n\n## Notes\n\n<!-- clock\n{lines}-->\n")

    def october(self):
        """Your own, from the screenshots"""
        self.day("2026-10-21", ("11:47:00", "12:17:45", "the-process", "x"), ("12:45:00", "12:45:33", "the-process", "x"), ("12:46:00", "13:18:16", "the-process", "x"),
                 ("13:20:00", "13:56:54", "the-process", "x"), ("14:11:00", "14:46:38", "the-process", "x"), ("15:52:00", "16:48:13", "the-process", "x"),
                 ("17:25:00", "17:57:14", "the-process", "x"), ("18:03:00", "18:12:28", "log", "x"), ("23:09:00", "23:12:51", "core-java", "x"),
                 ("23:13:00", "23:28:22", "core-java", "x"))
        self.day("2026-10-26", ("13:54:00", "14:38:40", "revise", "x"), ("15:03:00", "15:13:34", "revise", "x"), ("16:50:00", "16:50:19", "revise", "x"),
                 ("17:01:00", "17:42:11", "revise", "x"), ("18:19:00", "20:09:02", "revise", "x"))
        self.day("2026-10-27", ("10:52:00", "11:46:49", "the-process", "x"), ("13:11:00", "13:52:07", "the-process", "x"), ("14:08:00", "14:17:19", "the-process", "x"),
                 ("15:30:00", "16:08:53", "core-java", "x"), ("16:15:00", "17:04:37", "core-java", "x"), ("17:12:00", "17:57:54", "core-java", "x"),
                 ("18:03:00", "18:07:47", "core-java", "x"), ("18:09:00", "18:14:45", "log", "x"), ("20:31:00", "20:46:03", "core-java", "x"),
                 ("20:50:00", "21:07:10", "core-java", "x"))


class Weeks(Report):
    def test_what_it_looks_like(self):
        self.october()
        self.project.set_time("2026-10-28 09:00")
        self.assertEqual(self.says("show week", code=0), """26 October to 1 November 2026: 8h 10m on 2 days

revise       3h 27m  42%  ▓▓▓▓▓▓▓▓▓▓
core-java    2h 52m  35%  ▒▒▒▒▒▒▒▒
the-process  1h 45m  22%  █████
log              6m   1%  ░

        0   1   2   3   4   5h
Mon 26  ▓▓▓▓▓▓▓▓▓▓▓▓▓▓        3h 27m
Tue 27  ███████▒▒▒▒▒▒▒▒▒▒▒░   4h 43m
Wed 28  ·
Thu 29  ·
Fri 30  ·
Sat 31  ·
Sun  1  ·
""")
        self.assertTrue(self.project.read(WEEK).startswith("# 26 October to 1 November 2026\n\n**8h 10m** on 2 days\n\n```text\nrevise       3h 27m  42%  ▓"))
        self.assertTrue(self.project.read(WEEK).endswith("\nSun  1  ·\n```\n"))

    def test_in_the_terminal_it_has_colours(self):
        self.october()
        self.project.set_time("2026-10-28 09:00")
        self.command("show week")
        self.see("^Tue 27  █{19}   4h 43m$")
        self.assertNotRegex(self.terminal.screen(), "[▓▒░]")
        row = next(row for row in self.terminal.screen(colours=True).split("\n") if "Tue 27" in row)
        found = [(colour.replace(":", ";").replace(";;", ";"), len(blocks)) for colour, blocks in re.findall(r"38[;:]2[;:]+([\d;:]+)m(█+)", row)]
        self.assertEqual(found, [("166;209;137", 7), ("229;200;144", 11), ("140;170;238", 1)])

    def test_names_of_the_files(self):
        report = self.project.load("clockme.report")
        for day, name, spoken in (("2026-11-13", "2026/11/09th_to_15th_NOV_2026.md", "9 to 15 November 2026"),
                                  ("2026-11-01", "2026/10/26th_OCT_to_01st_NOV_2026.md", "26 October to 1 November 2026"),
                                  ("2027-01-01", "2026/12/28th_DEC_2026_to_03rd_JAN_2027.md", "28 December 2026 to 3 January 2027"),
                                  ("2028-02-29", "2028/02/28th_FEB_to_05th_MAR_2028.md", "28 February to 5 March 2028"),
                                  ("2026-11-22", "2026/11/16th_to_22nd_NOV_2026.md", "16 to 22 November 2026")):
            monday = report.monday(datetime.date.fromisoformat(day))
            self.assertEqual((str(report.week_path(monday).relative_to(report.REPORT)), report.week_name(monday)), (name, spoken))
        self.assertEqual(str(report.month_path(datetime.date(2026, 9, 1)).relative_to(report.REPORT)), "2026/09/SEP_2026.md")

    def test_more_projects_than_greys(self):
        spans = [(f"{9 + i:02}:00", f"{9 + i:02}:{50 - 5 * i}", name, "x") for i, name in enumerate(("a", "b", "c", "d", "the-process", "e"))]
        self.day("2026-11-13", *spans)
        printed = self.says("show week", code=0)
        self.assertEqual([(row.split()[0], row[-1]) for row in printed.split("\n\n")[1].split("\n")], [("a", "▓"), ("b", "▒"), ("the-process", "█"), ("other", "░")])
        self.assertRegex(printed, r"(?m)^other +1h 40m ")  # c 40, d 35 and e 25
        self.command("show week")  # colours have no such limit
        self.see("^c +40m")
        self.see("^e +25m")
        self.assertNotIn("other", self.terminal.screen())

    def test_a_very_long_day_and_a_very_short_one(self):
        self.day("2026-11-12", ("05:00", "23:59", "the-process", "x"), ("23:59", "03:59", "core-java", "x"))
        self.day("2026-11-13", ("09:00", "09:01", "log", "x"))
        printed = self.says("show week", "Thu 12  " + "█" * 76 + "▓" * 16 + "  22h 59m", code=0)
        self.assertIn("\nFri 13  ▒" + " " * 93 + "1m\n", printed)


class Months(Report):
    def test_what_it_looks_like(self):
        self.october()
        self.says("show week", code=1)  # nothing in this one, but that doesn't matter
        self.assertEqual(self.project.read(MONTH), """# October 2026

**12h 23m** on 3 days

```text
the-process  5h 30m  44%  ███████████
revise       3h 27m  28%  ▓▓▓▓▓▓▓
core-java    3h 11m  26%  ▒▒▒▒▒▒
log             15m   2%  ░

           Mon     Tue     Wed     Thu     Fri     Sat     Sun
 1 to 4                             ·       ·       ·       ·
 5 to 11    ·       ·       ·       ·       ·       ·       ·
12 to 18    ·       ·       ·       ·       ·       ·       ·
19 to 25    ·       ·     4h 13m    ·       ·       ·       ·      4h 13m
26 to 31  3h 27m  4h 43m    ·       ·       ·       ·              8h 10m
```
""")

    def test_a_month_that_starts_on_a_sunday(self):
        self.day("2026-11-01", ("09:00", "10:00", "the-process", "x"))
        self.day("2026-11-30", ("09:00", "20:05", "core-java", "x"))
        self.project.set_time("2026-12-01 09:00")
        self.says("show week", code=0)
        rows = self.project.read(f"{REPORT}/2026/11/NOV_2026.md").split("Sun\n")[1].split("\n```")[0].split("\n")
        self.assertEqual(rows[0], " 1" + " " * 56 + "1h 00m   1h 00m")
        self.assertEqual(rows[1], " 2 to 8     ·       ·       ·       ·       ·       ·       ·")
        self.assertEqual(rows[-1], "30       11h 05m" + " " * 50 + "11h 05m")

    def test_colours_in_the_calendar(self):
        """A day has the colour of what you spent most time on."""
        self.october()
        self.command("show october")
        self.see("➤ October 2026")
        self.press("Enter")
        self.see("^26 to 31  3h 27m  4h 43m")
        row = next(row for row in self.terminal.screen(colours=True).split("\n") if "26 to 31" in row)
        found = [colour.replace(":", ";").replace(";;", ";") for colour in re.findall(r"38[;:]2[;:]+([\d;:]+)m *\dh", row)]
        self.assertEqual(found, ["244;184;228", "229;200;144"])


class TheyAddUp(Report):
    def test_from_every_burst_to_the_month(self):
        """Random months. Whatever you add up yourself is what it says."""
        page, report, die = self.project.load("clockme.page"), self.project.load("clockme.report"), dice(5)
        for month in range(1, 13):
            first, days = datetime.date(2026, month, 1), {}
            for day in (first + datetime.timedelta(days=i) for i in range(31)):
                if day.month != month or die.random() < 0.4:
                    continue
                at, entries = page.clock.morning(day), []
                for _ in range(die.randint(1, 9)):
                    at += datetime.timedelta(seconds=die.randint(0, 7000))
                    end = min(at + datetime.timedelta(seconds=die.choice((5, 40, 1000, 5000, 9000))), page.clock.morning(day) + datetime.timedelta(days=1))
                    if at < end:
                        entries.append(page.Entry(at, end, "track", die.choice(("the-process", "core-java", "gym", "log", "revise", "piano")) + "\t" + die.choice("xyz")))
                    at = max(at, end)
                page.update(day, entries)
                days[day] = page.path_of(day).read_text()
                spent = [re.findall(rf"^{indent}\S.*?  +((?:\d+h )?\d+m)(?:  \d+%)?$", days[day].partition("```\n")[0], re.M) for indent in ("", "  ")]
                total = sum(entry.minutes for entry in entries)
                if total:
                    self.assertEqual([sum(map(minutes, times)) for times in spent], [total, total], days[day])
                    self.assertEqual(minutes(re.search(r"\*\*(.*?)\*\*", days[day])[1]), total)
                    self.assertEqual(sum(map(int, re.findall(r"(\d+)%", days[day]))), 100)
                for facts in re.findall(r"^(.*?) \[(.*?)\]$", days[day], re.M):
                    self.assertEqual(minutes(facts[0]), sum(map(minutes, facts[1].split(", "))))
            report.refresh()
            totals = {day: sum(report.minutes_on(day).values()) for day in days}
            text = report.month_path(first).read_text()
            self.assertEqual(minutes(re.search(r"\*\*(.*?)\*\*", text)[1]), sum(totals.values()))
            projects, calendar = text.split("```text\n")[1].split("\n\n")
            self.assertEqual(sum(minutes(re.search(r"  +((?:\d+h )?\d+m)  ", row)[1]) for row in projects.split("\n")), sum(totals.values()))
            self.assertEqual(sum(map(int, re.findall(r"(\d+)%", projects))), 100)
            for row in calendar.split("\n")[1:-2]:
                cells = [minutes(cell) for cell in re.findall(r"(?:\d+h )?\d+m", row)]
                self.assertEqual(sum(cells[:-1]), cells[-1] if cells else 0, row)
            for start in set(map(report.monday, days)):
                if not any(report.minutes_on(start + datetime.timedelta(days=i)) for i in range(7)):
                    self.assertFalse(report.week_path(start).exists())  # only seconds in it
                    continue
                text = report.week_path(start).read_text()
                bars = re.findall(r"^\w{3} [ \d]\d  ([█▓▒░]+) +((?:\d+h )?\d+m)$", text, re.M)
                self.assertEqual(minutes(re.search(r"\*\*(.*?)\*\*", text)[1]), sum(minutes(time) for _, time in bars))
                for bar, time in bars:
                    self.assertLessEqual(abs(len(bar) - minutes(time) / 15), 4)  # everything shows, so small things make it longer


class KeptUpToDate(Report):
    def files(self, folder=REPORT):
        return {file.name: (file.read_text(), file.stat().st_mtime_ns) for file in self.project.path(folder).rglob("*.md")}

    def test_they_follow_the_pages(self):
        self.october()
        self.says("show 27 oct", code=0)
        self.assertEqual(sorted(self.files()), ["19th_to_25th_OCT_2026.md", "26th_OCT_to_01st_NOV_2026.md", "OCT_2026.md"])
        self.day("2026-10-27", ("10:00", "11:00", "core-java", "x"))
        self.says("show 27 oct", code=0)
        self.assertIn("**4h 27m** on 2 days", self.project.read(WEEK))
        self.assertIn("**8h 40m** on 3 days", self.project.read(MONTH))
        before = {name: text for name, (text, _) in self.files().items()}
        for file in self.project.path(REPORT).rglob("*.md"):
            file.unlink()  # nothing in there is only there
        self.says("show 27 oct", code=0)
        self.assertEqual({name: text for name, (text, _) in self.files().items()}, before)

    def test_a_week_with_nothing_left_in_it(self):
        self.day("2026-10-21", ("09:00", "10:00", "gym", "x"))
        self.day("2026-10-27", ("09:00", "10:00", "gym", "x"))
        self.says("show 21 oct", code=0)
        self.assertIn("19th_to_25th_OCT_2026.md", self.files())
        self.day("2026-10-21")
        self.says("show 21 oct", code=0)
        self.assertEqual(sorted(self.files()), ["26th_OCT_to_01st_NOV_2026.md", "OCT_2026.md"])
        self.assertIn("**1h 00m** on 1 day\n", self.project.read(MONTH))

    def test_nothing_is_written_without_a_reason(self):
        self.october()
        self.says("show 27 oct", code=0)
        before = self.files("journal")
        for command in ("show 27 oct", "show 26 oct"):
            self.says(command, code=0)
        self.assertEqual(self.files("journal"), before)

    def test_other_files_in_there(self):
        self.october()
        for name in ("journal/log/to-fix.md", "journal/log/2026/10/notes.md", "journal/log/2026/10/99th_OCT_2026.md", "journal/log/2026/10/27th_NOV_2026.md",
                     "journal/log/2026/11/14_NOV_2026/log.md"):
            self.project.write(name, "mine\n")
        self.says("show 27 oct", code=0)
        self.assertEqual(self.project.read("journal/log/2026/10/notes.md"), "mine\n")
        self.assertIn("on 3 days", self.project.read(MONTH))
