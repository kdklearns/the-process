"""Weeks and months: they're made from the pages of the days, and every number in them has to add up."""

import datetime
import os
import re

from harness import dice
from test_show import LOG, Show

REPORT = "journal/report"
WEEK = f"{REPORT}/2026/10/26th_to_31st_OCT_2026.md"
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

    def files(self, folder=REPORT):
        """{"2026/10/OCT_2026.md": what's in it and when it was written}"""
        root = self.project.path(folder)
        return {str(file.relative_to(root)): (file.read_text(errors="replace"), file.stat().st_mtime_ns) for file in sorted(root.rglob("*.md"))}

    def total(self, name):
        return re.search(r"\*\*(.*)\*\* (on .*)", self.files()[name][0]).groups()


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
        self.assertTrue(self.project.read(WEEK).startswith("# 26 to 31 October 2026\n\n**8h 10m** on 2 days\n\n```text\nrevise       3h 27m  42%  ▓"))
        self.assertTrue(self.project.read(WEEK).endswith("\nSat 31  ·\n```\n"))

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
        for day, name, spoken, whole in (("2026-11-13", "2026/11/09th_to_15th_NOV_2026.md", "9 to 15 November 2026", "9 to 15 November 2026"),
                                         ("2026-11-22", "2026/11/16th_to_22nd_NOV_2026.md", "16 to 22 November 2026", "16 to 22 November 2026"),
                                         ("2026-10-31", "2026/10/26th_to_31st_OCT_2026.md", "26 to 31 October 2026", "26 October to 1 November 2026"),
                                         ("2026-11-01", "2026/11/01st_NOV_2026.md", "1 November 2026", "26 October to 1 November 2026"),
                                         ("2026-11-30", "2026/11/30th_NOV_2026.md", "30 November 2026", "30 November to 6 December 2026"),
                                         ("2026-12-31", "2026/12/28th_to_31st_DEC_2026.md", "28 to 31 December 2026", "28 December 2026 to 3 January 2027"),
                                         ("2027-01-01", "2027/01/01st_to_03rd_JAN_2027.md", "1 to 3 January 2027", "28 December 2026 to 3 January 2027"),
                                         ("2028-02-29", "2028/02/28th_to_29th_FEB_2028.md", "28 to 29 February 2028", "28 February to 5 March 2028")):
            day = datetime.date.fromisoformat(day)
            week = report.week_in_month(day)
            self.assertEqual((str(report.week_path(week).relative_to(report.REPORT)), report.week_name(week)), (name, spoken))
            self.assertEqual(report.week_name(report.week_of(day)), whole)
        self.assertEqual(str(report.month_path(datetime.date(2026, 9, 30)).relative_to(report.REPORT)), "2026/09/SEP_2026.md")

    def test_a_month_has_all_of_its_days_and_no_others(self):
        """Ten years. The weeks of a month are in its own folder, in order, and together they're that month."""
        report = self.project.load("clockme.report")
        for first in (datetime.date(year, month, 1) for year in range(2026, 2036) for month in range(1, 13)):
            days = report.month_of(first)
            self.assertEqual({(day.year, day.month) for day in days}, {(first.year, first.month)})
            self.assertEqual((days[0].day, (days[-1] + datetime.timedelta(days=1)).day, len(days)), (1, 1, days[-1].day))
            weeks = list(dict.fromkeys(map(report.week_in_month, days)))
            self.assertEqual([day for week in weeks for day in week], list(days))
            self.assertTrue(all(week[-1].weekday() == 6 for week in weeks[:-1]) and all(week[0].weekday() == 0 for week in weeks[1:]))
            files = [report.week_path(week) for week in weeks]
            self.assertEqual(files, sorted(set(files)))
            self.assertEqual({file.parent for file in files}, {report.month_path(first).parent})

    def test_a_new_year_in_the_middle_of_a_week(self):
        """The terminal shows all of it. In the files, each year has only its own days."""
        self.day("2026-12-30", ("11:40", "11:50", "the-process", "x"))
        self.project.set_time("2026-12-31 23:30")
        self.says("track core-java L31", code=0)
        self.project.set_time("2027-01-01 00:45")  # still the old day, until 4 in the morning
        self.says("track", "1h 15m", code=0)
        self.says("show week", "28 December 2026 to 3 January 2027: 1h 25m on 2 days", code=0)
        self.assertEqual(list(self.files()), ["2026/12/28th_to_31st_DEC_2026.md", "2026/12/DEC_2026.md"])
        self.day("2027-01-01", ("10:00", "12:00", "core-java", "x"))
        self.project.set_time("2027-01-02 09:00")
        self.assertEqual(self.says("show week", code=0), """28 December 2026 to 3 January 2027: 3h 25m on 3 days

core-java    3h 15m  95%  ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓
the-process     10m   5%  █

        0   1   2h
Mon 28  ·
Tue 29  ·
Wed 30  █         10m
Thu 31  ▓▓▓▓▓     1h 15m
Fri  1  ▓▓▓▓▓▓▓▓  2h 00m
Sat  2  ·
Sun  3  ·
""")
        self.assertEqual({name: self.total(name) for name in self.files()}, {
            "2026/12/28th_to_31st_DEC_2026.md": ("1h 25m", "on 2 days"), "2026/12/DEC_2026.md": ("1h 25m", "on 2 days"),
            "2027/01/01st_to_03rd_JAN_2027.md": ("2h 00m", "on 1 day"), "2027/01/JAN_2027.md": ("2h 00m", "on 1 day")})
        self.assertEqual(self.project.read(f"{REPORT}/2027/01/01st_to_03rd_JAN_2027.md"), """# 1 to 3 January 2027

**2h 00m** on 1 day

```text
core-java  2h 00m  100%  ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓

        0   1   2h
Fri  1  ▓▓▓▓▓▓▓▓  2h 00m
Sat  2  ·
Sun  3  ·
```
""")

    def test_the_picker_has_each_part_in_its_own_month(self):
        self.day("2026-12-30", ("09:00", "10:00", "the-process", "x"))
        self.day("2027-01-01", ("10:00", "12:00", "core-java", "x"))
        self.project.set_time("2027-01-02 09:00")
        self.command("show")
        self.see("➤ .*Sat 2 January.*\n" + "\n".join(rf"\S {row}.*" for row in (
            "January 2027 +2h 00m +on 1 day", "  1 to 3 January 2027 +2h 00m +on 1 day", "    Fri 1 January +2h 00m",
            "December 2026 +1h 00m +on 1 day", "  28 to 31 December 2026 +1h 00m +on 1 day", "    Wed 30 December +1h 00m")))
        self.pick("28 to 31 December")
        self.assertRegex(self.back(), r"28 to 31 December 2026: 1h 00m on 1 day\n\nthe-process +1h 00m +100%  █+\n\n +0 +1h\n"
                                      r"Mon 28  ·\nTue 29  ·\nWed 30  ████  1h 00m\nThu 31  ·$")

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
            in_weeks = {}
            for week in set(map(report.week_in_month, days)):
                spent = sum(totals.get(day, 0) for day in week)
                self.assertEqual(report.week_path(week).exists(), spent > 0)  # not if there are only seconds in it
                if not spent:
                    continue
                text = report.week_path(week).read_text()
                bars = re.findall(r"^\w{3} [ \d]\d  ([█▓▒░]+) +((?:\d+h )?\d+m)$", text, re.M)
                in_weeks[week] = minutes(re.search(r"\*\*(.*?)\*\*", text)[1])
                self.assertEqual([in_weeks[week]] * 2, [spent, sum(minutes(time) for _, time in bars)])
                for bar, time in bars:
                    self.assertLessEqual(abs(len(bar) - minutes(time) / 15), 4)  # everything shows, so small things make it longer
                # and a row in the calendar is the same week as the file
                row = next(row for row in calendar.split("\n") if re.match(rf" ?{week[0].day}( to {week[-1].day})? ", row))
                self.assertEqual(minutes(re.search(r"((?:\d+h )?\d+m)$", row)[1]), spent)
            self.assertEqual(sum(in_weeks.values()), sum(totals.values()))


class KeptUpToDate(Report):
    def test_they_follow_the_pages(self):
        self.october()
        self.says("show 27 oct", code=0)
        self.assertEqual(list(self.files()), ["2026/10/19th_to_25th_OCT_2026.md", "2026/10/26th_to_31st_OCT_2026.md", "2026/10/OCT_2026.md"])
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
        self.assertIn("2026/10/19th_to_25th_OCT_2026.md", self.files())
        self.day("2026-10-21")
        self.says("show 21 oct", code=0)
        self.assertEqual(list(self.files()), ["2026/10/26th_to_31st_OCT_2026.md", "2026/10/OCT_2026.md"])
        self.assertIn("**1h 00m** on 1 day\n", self.project.read(MONTH))

    def test_a_page_that_you_deleted(self):
        """Also when it isn't the one you wrote last"""
        self.october()
        self.day("2026-11-13", ("09:00", "10:00", "gym", "x"))
        self.says("show today", code=0)
        november = ["2026/11/09th_to_15th_NOV_2026.md", "2026/11/NOV_2026.md"]
        for name, left, total in (("21st", ["2026/10/26th_to_31st_OCT_2026.md", "2026/10/OCT_2026.md"], ("8h 10m", "on 2 days")),
                                  ("26th", ["2026/10/26th_to_31st_OCT_2026.md", "2026/10/OCT_2026.md"], ("4h 43m", "on 1 day")),
                                  ("27th", [], None)):  # and then nothing is left of October
            self.project.path(f"{LOG}/2026/10/{name}_OCT_2026.md").unlink()
            self.says("show today", code=0)
            self.assertEqual(list(self.files()), left + november)
            self.assertEqual({self.total(file) for file in left}, {total} if left else set())

    def test_a_page_with_an_old_date(self):
        """From a backup: it's older than the report, and still it's news."""
        self.october()
        page, backup = self.project.path(f"{LOG}/2026/10/21st_OCT_2026.md"), self.project.path(f"{LOG}/../backup")
        page.rename(backup)
        os.utime(backup, (1, 1))
        self.says("show 26 oct", code=0)
        self.assertEqual(self.total("2026/10/OCT_2026.md"), ("8h 10m", "on 2 days"))
        backup.rename(page)
        self.says("show 26 oct", code=0)
        self.assertEqual(self.total("2026/10/OCT_2026.md"), ("12h 23m", "on 3 days"))
        page.write_text(page.read_text().replace("11:47:00", "10:47:00"))  # as cp -p does it: in the file that's there
        os.utime(page, (1, 1))
        self.says("show 26 oct", code=0)
        self.assertEqual(self.total("2026/10/OCT_2026.md"), ("13h 23m", "on 3 days"))

    def test_a_page_that_is_not_there_right_now(self):
        """It's in the list, but an editor that's writing it has just moved the old one away."""
        self.october()
        self.project.path(f"{LOG}/2026/10/28th_OCT_2026.md").symlink_to("nowhere")
        self.says("show 27 oct", code=0)
        self.assertEqual(self.total("2026/10/OCT_2026.md"), ("12h 23m", "on 3 days"))

    def test_whatever_happened_to_a_report(self):
        """Git put two of them together, or somebody typed in it. The next show puts it right."""
        self.october()
        self.says("show 27 oct", code=0)
        right = {name: text for name, (text, _) in self.files().items()}
        for name in (WEEK, MONTH):
            text = self.project.read(name)
            for what, wrong in (("a total that's wrong", re.sub(r"\*\*.*\*\*", "**9h 99m**", text)), ("something of yours", text + "\nWhat a month!\n"), ("empty", ""),
                                ("a conflict", f"<<<<<<< HEAD\n{text}=======\n{text}>>>>>>> a day\n")):
                for date in (None, 1, 4_000_000_000):  # now, in 1970 and in 2096
                    with self.subTest(name, what=what, date=date):
                        self.project.write(name, wrong)
                        if date:
                            os.utime(self.project.path(name), (date, date))
                        self.says("show 27 oct", code=0)
                        self.assertEqual({name: text for name, (text, _) in self.files().items()}, right)
            self.project.path(name).write_bytes(b"\xff\xfe\x00")
            self.says("show 27 oct", code=0)
            self.assertEqual({name: text for name, (text, _) in self.files().items()}, right)

    def test_a_page_and_a_report_that_git_wrote_together(self):
        """In the same tick of the clock. Then they have the same time, as if show had made that report from that page."""
        def replace(file, text):
            """As git does it. Python's own open() looks at the file, and then Linux gives it a more precise time."""
            file.unlink()
            handle = os.open(file, os.O_CREAT | os.O_WRONLY, 0o644)
            os.write(handle, text.encode())
            os.close(handle)

        self.october()
        self.says("show 27 oct", code=0)
        right = {name: text for name, (text, _) in self.files().items()}
        page, text = self.project.path(f"{LOG}/2026/10/27th_OCT_2026.md"), self.project.read(f"{LOG}/2026/10/27th_OCT_2026.md")
        for report in map(self.project.path, (WEEK, MONTH)):
            for _ in range(50):  # until both are in the same tick. A Mac has none, so there it never is
                replace(page, text)
                replace(report, "wrong\n")
                if page.stat().st_ctime_ns == report.stat().st_mtime_ns:
                    break
            self.says("show 27 oct", code=0)
            self.assertEqual({name: text for name, (text, _) in self.files().items()}, right)

    def test_the_names_they_had_before(self):
        """A week was one report, in the month it began in, until 30 December 2026. show replaces them by itself."""
        self.october()
        self.day("2026-12-30", ("11:40", "11:50", "the-process", "x"))
        self.project.set_time("2026-12-30 22:00")
        self.says("show today", code=0)
        right = {name: text for name, (text, _) in self.files().items()}
        self.assertEqual(list(right), ["2026/10/19th_to_25th_OCT_2026.md", "2026/10/26th_to_31st_OCT_2026.md", "2026/10/OCT_2026.md",
                                       "2026/12/28th_to_31st_DEC_2026.md", "2026/12/DEC_2026.md"])
        before = {"2026/10/26th_OCT_to_01st_NOV_2026.md": "# 26 October to 1 November 2026", "2026/12/28th_DEC_2026_to_03rd_JAN_2027.md": "# 28 December 2026 to 3 January 2027"}
        for name, title in before.items():
            self.project.write(f"{REPORT}/{name}", re.sub("# .*", title, self.project.read(WEEK), count=1))
        yours = {"2026/10/notes.md": self.project.read(WEEK), "2026/10/27th_to_28th_OCT_2026.md": self.project.read(WEEK) + "\nI typed this myself\n",
                 "2026/10/28th_OCT_2026.md": "mine\n", "2026/ideas.md": "mine\n", "OCT_2026.md": self.project.read(MONTH)}
        for name, text in yours.items():
            self.project.write(f"{REPORT}/{name}", text)
        broken, gone = self.project.path(f"{REPORT}/2026/10/SEP_2026.md"), self.project.path(f"{REPORT}/2026/10/AUG_2026.md")
        broken.write_bytes(b"\xff\xfe\x00")
        gone.symlink_to("nowhere")  # it's in the list, but not there: as when another show has just taken it away
        self.says("show today", code=0)
        self.assertEqual(broken.read_bytes(), b"\xff\xfe\x00")
        broken.unlink()
        gone.unlink()
        self.assertEqual({name: text for name, (text, _) in self.files().items()}, right | yours)

    def test_a_page_that_changes_while_its_report_is_made(self):
        """That one is old at once, so the next show has to see it."""
        self.day("2026-10-27", ("10:00", "11:00", "core-java", "x"))
        report = self.project.load("clockme.report")
        minutes_on = report.minutes_on

        def and_then_it_changes(day):
            found = minutes_on(day)
            if found == {"core-java": 60}:
                self.day("2026-10-27", ("10:00", "12:00", "core-java", "x"))
            return found

        report.minutes_on = and_then_it_changes
        report.refresh()
        report.minutes_on = minutes_on
        report.refresh()
        found = {name: text for name, (text, _) in self.files().items()}
        for name in found:
            self.project.path(f"{REPORT}/{name}").unlink()
        report.refresh()
        self.assertEqual(found, {name: text for name, (text, _) in self.files().items()})
        self.assertEqual({self.total(name) for name in found}, {("2h 00m", "on 1 day")})

    def test_many_at_once(self):
        self.october()
        self.says("show 27 oct", code=0)
        right = {name: text for name, (text, _) in self.files().items()}
        week = self.project.read(WEEK)
        for _ in range(3):
            for name in ("26th_OCT_to_01st_NOV_2026.md", "05th_to_11th_OCT_2026.md", "SEP_2026.md"):
                self.project.write(f"{REPORT}/2026/10/{name}", week)
            self.project.path(MONTH).unlink()
            self.assertEqual(self.says("for i in {1..12}; do (show 27 oct > /dev/null || echo FAILED) & done; wait"), "")
            self.assertEqual({name: text for name, (text, _) in self.files().items()}, right)
            self.assertEqual([file.name for file in self.project.path(REPORT).rglob("*") if file.is_file() and file.suffix != ".md"], [])

    def test_nothing_is_written_without_a_reason(self):
        def written():
            return {file.name: file.stat().st_ctime_ns for file in self.project.path("journal").rglob("*")}

        self.october()
        self.day("2026-11-13", ("09:00", "10:00", "gym", "x"))
        self.says("show 27 oct", code=0)
        files, before = self.files("journal"), written()
        for command in ("show 27 oct", "show 26 oct", "show today", "show week"):
            self.says(command, code=0)
        self.assertEqual(written(), before)
        for file in self.project.path(REPORT).rglob("*.md"):
            os.utime(file)  # as after git clone: one show looks at all of them, and the next one doesn't have to
        self.says("show today", code=0)
        self.assertEqual(self.files("journal"), files)
        before = written()
        self.says("show today", code=0)
        self.assertEqual(written(), before)

    def test_other_files_in_there(self):
        self.october()
        for name in ("journal/log/to-fix.md", "journal/log/2026/10/notes.md", "journal/log/2026/10/99th_OCT_2026.md", "journal/log/2026/10/27th_NOV_2026.md",
                     "journal/log/2026/11/14_NOV_2026/log.md"):
            self.project.write(name, "mine\n")
        self.says("show 27 oct", code=0)
        self.assertEqual(self.project.read("journal/log/2026/10/notes.md"), "mine\n")
        self.assertIn("on 3 days", self.project.read(MONTH))
