"""attempts.md: every run and submission of a question, newest first.

The file is the only record, so statistics are read back from it. Anything you
write in it yourself, above the table or under an attempt, stays where it is.

A failed attempt keeps its code. Once the next attempt at the same solution is
in, that becomes a diff: the whole code if that attempt passed, and only the
part around the changes if it failed too, because then the next one has the rest.
"""

import collections
import contextlib
import datetime
import difflib
import fcntl
import json
import os
import re
import time
import unicodedata
from dataclasses import dataclass

from command import ROOT, die
from neetcode import problems as nc

COLUMNS = ("#", "When", "What", "Code", "Result", "Cases", "Your time", "Runtime", "Memory")
LINK = re.compile(r"leetcode\.com/problems/[\w-]+/submissions/(\d+)")
LONGEST = 300  # characters of an input or output worth keeping

# What the code under a failed attempt is called
FAILED = "The code that failed"                       # nothing came after it yet
NEXT = "What you changed next"                        # and that wasn't accepted (yet)
FIXED = "What fixed it"                               # the next one was accepted
REWRITTEN = "The code that failed, before a rewrite"  # too different to compare
SAME = "*Same code as the next attempt.*"
UNSETTLED = re.compile(rf"^\*\*({FAILED}|{NEXT})\*\*\n\n(`{{3,}})(?:java|diff)\n(.*?)\n\2$", re.M | re.S)


@dataclass
class Attempt:
    when: str      # 2026-12-23 21:14
    what: str      # run (LeetCode's examples), cases (the saved ones) or submit
    code: str      # Solution, hashmap, revise 2026-12-23, or website
    result: str    # ✓ Accepted
    cases: str = ""
    time: str = ""  # on the stopwatch: 45m 21s [15m, 20m, 10m], with the bursts it took
    runtime: str = ""
    memory: str = ""
    details: str = ""
    sent: str = ""  # the code, until add() has put it under the attempt
    number: int = 0  # in the file, from 1 for the oldest

    @property
    def passed(self):
        return self.result.startswith("✓")

    @property
    def accepted(self):
        return self.passed and self.what == "submit"  # passing the examples proves little


def timestamp(seconds=None):
    return f"{datetime.datetime.fromtimestamp(int(time.time() if seconds is None else seconds)):%Y-%m-%d %H:%M}"


def count(number, thing):
    return f"{number} {thing}{'' if number == 1 else 's'}"


# --- the file ----------------------------------------------------------------


def path_of(problem):
    return problem.dir / "attempts.md"


def load(problem):
    """(text above the table, text below it, attempts from old to new)"""
    path = path_of(problem)
    if not path.exists():
        return f"# Attempts: {problem.title}", "", []
    try:
        text = path.read_text()
    except UnicodeDecodeError:
        die(f"{path.relative_to(ROOT)} isn't text any more, so I left the file alone")
    top, *sections = re.split(r"^(?=## \d+: )", text, flags=re.M)
    details = {}
    for section in sections:
        heading, _, body = section.partition("\n")
        details[heading[3:].split(":")[0]] = body.strip("\n")

    above, below, attempts, numbers, header = [], [], [], [], COLUMNS
    for line in top.splitlines():
        if not line.startswith("|"):
            (below if attempts else above).append(line)
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if cells[0] == "#":
            header = cells
        if cells[0] == "#" or set(cells[0]) <= {"-", ":"}:
            continue
        if "Your time" not in header:  # from before the stopwatch
            cells.insert(COLUMNS.index("Your time"), "")
        if len(cells) != len(COLUMNS) or not re.fullmatch(r"\d{4}-\d\d-\d\d \d\d:\d\d", cells[1]):
            die(f"{path.relative_to(ROOT)} has a table row I can't read, so I left the file alone:\n  {line}")
        if old := re.fullmatch(r"(?:(\d+):)?(\d+):(\d\d)", cells[COLUMNS.index("Your time")]):
            hours, minutes, seconds = old.groups()  # 24:10, from before the bursts
            cells[COLUMNS.index("Your time")] = " ".join(
                part for part in (hours and f"{hours}h", f"{minutes}m" if hours or int(minutes) else "", f"{seconds}s") if part)
        numbers.append(cells[0])
        attempts.append(Attempt(*cells[1:], details.pop(cells[0], "")))
    if details or len(set(numbers)) != len(numbers):
        die(f"in {path.relative_to(ROOT)} the table and the sections don't match, so I left the file alone")
    for number, attempt in enumerate(reversed(attempts), 1):
        attempt.number = number
    return "\n".join(above).strip("\n"), "\n".join(below).strip("\n"), attempts[::-1]


@contextlib.contextmanager
def alone(problem):
    """submit, stats and show can all write the file of a question. One at a time, or they undo each other's work."""
    folder = os.open(problem.dir, os.O_RDONLY)
    try:
        fcntl.flock(folder, fcntl.LOCK_EX)
        yield
    finally:
        os.close(folder)  # and with it the lock


def add(problem, new):
    """Write attempts to the file, sorted by time. Returns the last one's number."""
    with alone(problem):
        above, below, attempts = load(problem)
        attempts = sorted(attempts + new, key=lambda a: a.when)  # keeps the order within a minute
        show_code(attempts)
        numbered = save(problem, above, below, attempts)
    return next(n for n, a in numbered if a is new[-1])


def save(problem, above, below, attempts):
    """Write the file. Returns [(number, attempt)], the newest first."""
    numbered = list(enumerate(attempts, 1))[::-1]
    rows = [(str(n), a.when, a.what, a.code, a.result, a.cases, a.time, a.runtime, a.memory) for n, a in numbered]
    parts = [above, table(COLUMNS, rows), below]
    parts += [f"## {n}: {a.result[2:]}\n\n{a.details}" for n, a in numbered if a.details]

    path = path_of(problem)
    draft = path.with_suffix(".md.new")  # so an interruption can't leave half a file
    draft.write_text("\n\n".join(p for p in parts if p) + "\n")
    draft.replace(path)
    return numbered


# --- notes --------------------------------------------------------------------
#
# Your own words about a solution: lines with a > in front. submit asks for a note and puts it under the
# attempt. It's on the page of the day too, see clockme/page.py.


def in_code(lines):
    """[0, 1, 1, 1, 0, 2, 2]: which code block a line is in, with the first and last line of the block. 0 is none."""
    found, fence, count = [], None, 0
    for line in lines:
        mark = re.match(r" {0,3}(`{3,}|~{3,})", line)
        count += bool(mark and not fence)
        found.append(count if fence or mark else 0)
        if not fence:
            fence = mark and mark[1]
        elif mark and mark[1].startswith(fence) and not line.strip(" `~"):
            fence = None
    return found


def quote(lines):
    """(the numbers of the lines with a > in front, what they say)"""
    at = [i for i, (line, code) in enumerate(zip(lines, in_code(lines))) if not code and line.startswith(">")]
    return at, trimmed(lines[i][1:].removeprefix(" ") for i in at)


def trimmed(lines):
    """Without empty lines around it"""
    text = "\n".join(line.rstrip() for line in lines).strip("\n")
    return text.split("\n") if text else []


def note_of(attempt):
    """What you wrote under it, line by line"""
    return quote(attempt.details.split("\n"))[1]


def exchange(lines, at, note, old, new, first):
    """These lines with a `new` note in the place of the one they have, which stands `at` these numbers. If that isn't
    the `old` one any more, you wrote something else in the meantime, and then both stay. `first` is where it goes if
    there's none."""
    if at and note != old:
        at, first = [], at[-1] + 1
    first = at[0] if at else first
    return [*lines[:first], *(f"> {line}".rstrip() for line in new), *(line for i, line in enumerate(lines) if i >= first and i not in at)]


def change_notes(problem, changes):
    """[(attempt, the note it had when you saw it, the new one)], all in one go"""
    with alone(problem):
        above, below, attempts = load(problem)
        for attempt, old, new in changes if attempts else []:
            alike = [a for a in attempts if (a.when, a.what, a.code) == (attempt.when, attempt.what, attempt.code)]
            one = next((a for a in alike if a.number == attempt.number), (alike or attempts)[-1])
            lines = [*one.details.split("\n"), ""]
            one.details = "\n".join(exchange(lines, *quote(lines), old, new, len(lines))).strip("\n")
        save(problem, above, below, attempts)


def width(text):
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in text)


def table(header, rows):
    widths = [max(width(row[i]) for row in [header, *rows]) for i in range(len(header))]

    def line(cells):
        return "| " + " | ".join(c + " " * (w - width(c)) for c, w in zip(cells, widths)) + " |"

    return "\n".join([line(header), "|" + "|".join("-" * (w + 2) for w in widths) + "|", *map(line, rows)])


# --- the code under a failed attempt ------------------------------------------


def show_code(attempts):
    """Put new failed code under its attempt, and mark what changed since the last one."""
    failures = {}  # the latest per solution, so variants and revisions aren't mixed up
    for a in attempts:
        if a.sent:
            code = tidy(a.sent)
            if a.code in failures:
                settle(failures[a.code], a, code)
            if not a.passed:
                a.details = f"{a.details}\n\n{code_block(FAILED, 'java', code)}".strip()
            a.sent = ""
        if not a.passed:
            failures[a.code] = a


def settle(failure, later, code):
    """Turn the code of a failure into a diff with a later attempt."""
    block = UNSETTLED.search(failure.details)
    if not block or (block[1] == NEXT and (not later.accepted or "\n@@ " in block[3])):
        return
    before = block[3]
    if block[1] == NEXT:
        before = "\n".join(line[1:] for line in before.split("\n") if not line.startswith("+"))
    diff, alike = compare(before, code)
    if not re.search(r"^[+-]", diff, re.M):
        if later.passed:
            return
        text = SAME
    elif alike < 0.5:
        text = code_block(REWRITTEN, "java", before)
    else:
        text = code_block(FIXED if later.accepted else NEXT, "diff", diff if later.passed else fold(diff))
    failure.details = failure.details[:block.start()] + text + failure.details[block.end():]


def compare(before, after):
    """(all of before with the changes marked, how alike they are from 0 to 1).
    Indentation and blank lines don't count as changes."""
    old, new = before.split("\n"), after.split("\n")
    plain_old, plain_new = ([" ".join(line.split()) for line in lines] for lines in (old, new))
    lines, kept = [], 0
    for what, a, b, c, d in difflib.SequenceMatcher(None, plain_old, plain_new, autojunk=False).get_opcodes():
        if what == "equal":
            lines += [f" {line}".rstrip() for line in old[a:b]]
            kept += sum(map(telling, old[a:b]))
        else:
            lines += [f"-{line}" for line in old[a:b] if line.strip()]
            lines += [f"+{line}" for line in new[c:d] if line.strip()]
    return "\n".join(lines), 2 * kept / max(1, sum(map(telling, old + new)))


def fold(diff, around=3):
    """Only the changes, with a few lines around them"""
    lines = diff.split("\n")
    changed = [i for i, line in enumerate(lines) if line[:1] in ("+", "-")]
    near = {i + d for i in changed for d in range(-around, around + 1)}
    folded, hidden = [], []
    for i, line in enumerate([*lines, None]):
        if line is not None and i not in near:
            hidden.append(line)
            continue
        folded += hidden if len(hidden) < 3 else [f"@@ {len(hidden)} unchanged lines @@"]
        hidden = []
        folded.append(line)
    return "\n".join(folded[:-1])


def telling(line):
    return re.search(r"\w", line) is not None  # not blank, not just a brace


def tidy(code):
    """Without the ListNode comment LeetCode puts on top, and blank lines around it"""
    code = re.sub(r"/\*[\s*]*Definition for .*?\*/", "", code.expandtabs(4), flags=re.S)
    code = "\n".join(line.rstrip() for line in code.splitlines()).strip("\n")
    return re.sub(r"^(?=## )", " ", code, flags=re.M)  # or it would look like a heading of ours


def code_block(title, language, code):
    fence = "```"
    while fence in code:
        fence += "`"
    return f"**{title}**\n\n{fence}{language}\n{code}\n{fence}"


# --- the complexity ------------------------------------------------------------

COMPLEXITY = re.compile(r"^T\.C\. .*", re.M)
TIME = re.compile(r"(?:\bT\.? ?C\b\.?|\btime complexity\b)\W{0,5}?(O ?\(.*)", re.I)
SPACE = re.compile(r"[,;.\s]*(?:\bS\.? ?C\b\.?|\bspace complexity\b)\W{0,5}?(O ?\(.*)", re.I)


def complexity(java, methods=()):
    """T.C. O(N), S.C. O(1), from the comment above the method that LeetCode calls. "" if there
    is none. LeetCode doesn't say it, and in an interview you have to."""
    found, comment, inside = {}, [], False
    for line in java.splitlines():
        text = line.strip()
        if inside or text.startswith(("//", "/*")):
            inside = "*/" not in text and (inside or text.startswith("/*"))
            comment.append(re.sub(r"^(//+|/\*+|\*+(?!/))|\*+/$", "", text).strip())
        elif text and not text.startswith("@"):
            name = re.search(r"\bclass (\w+)|(\w+) ?\(", text)
            if name and comment and (said := spelled_out(comment)):
                found.setdefault(name[1] or name[2], said)
            comment = []
    return next((found[name] for name in methods if name in found), next(iter(found.values()), ""))


def spelled_out(comment):
    """The same words for: TC: O(n), and T.C. - O(n) with the space on the next line"""
    for i, line in enumerate(comment):
        if not (time := TIME.search(line)):
            continue
        space = SPACE.search(line, time.start(1)) or next(filter(None, map(SPACE.match, comment[i + 1:])), None)
        end = space.start() if space and space.string is line else len(line)
        return f"T.C. {line[time.start(1):end].strip(' ,;.')}, S.C. {space[1].strip(' ,;.') if space else '?'}"
    return ""


# --- what goes under an attempt ----------------------------------------------


def block(pairs):
    """Labelled values in a code block. More lines of a value are indented."""
    pairs = [(label, shorten(value)) for label, value in pairs if value]
    size = max((len(label) for label, _ in pairs), default=0) + 2
    lines = []
    for label, value in pairs:
        first, *rest = value.splitlines()
        lines += [f"{label + ':':<{size}}{first}", *(" " * size + line for line in rest)]
    return "```text\n" + "\n".join(lines) + "\n```"


def shorten(value):
    value = value.strip("\n")
    if len(value) <= LONGEST:
        return value
    return f"{value[:LONGEST].rstrip()}… ({len(value):,} characters)"


def curve(distribution, mine, height=5, columns=44):
    """How everyone's runtimes are spread, with a mark under your own, as text."""
    points = [(int(ms), share) for ms, share in json.loads(distribution or "{}").get("distribution", [])]
    if not points:
        return ""
    low, high = min(points)[0], max(points)[0]
    if high - low <= 14:  # few enough for a labelled bar each
        high = min(max(high, mine), low + 14)
        low = min(low, mine) if low - mine <= 3 else low
        each, size, step = 1, high - low + 1, 3
        labels = "".join(f"{ms:<3}" for ms in range(low, high + 1)).rstrip() + " ms"
    else:
        high = min(max(high, mine), high + (high - low) // 4)
        each = (high - low) // columns + 1  # the same number of values in every bar
        size, step = (high - low) // each + 1, 1
        labels = f"{low} ms".ljust(size - len(f"{high} ms")) + f" {high} ms"

    def column(ms):
        return max(0, min(size - 1, (ms - low) // each))

    bars = [0.0] * size
    for ms, share in points:
        bars[column(ms)] += share
    tallest = max(bars) or 1
    eighths = [max(1, round(share / tallest * height * 8)) if share else 0 for share in bars]
    rows = ["".join((" ▁▂▃▄▅▆▇█"[max(0, min(8, e - level * 8))] * max(1, step - 1)).ljust(step) for e in eighths).rstrip()
            for level in reversed(range(height))]
    beyond = " (off the chart)" if mine > high or mine < low else ""
    return "\n".join([*rows, labels, " " * (column(mine) * step) + f"▲ you{beyond}"])


# --- statistics --------------------------------------------------------------


def times(attempts):
    """How long it took until accepted: the first solution, and then every other one: 41m 10s → 12m 30s"""
    first = {}
    for a in attempts:
        if a.accepted and a.time:
            first.setdefault(a.code, a.time.partition(" [")[0])
    return " → ".join(first.values())


def statistics(problems):
    """What all the attempts.md files add up to, as Markdown."""
    today = datetime.date.today()
    questions, failures = [], collections.Counter()
    modules = collections.defaultdict(list)
    runs = saved = submissions = accepted = 0
    for p in problems:
        if not path_of(p).exists():
            continue
        attempts = load(p)[2]
        submitted = [a for a in attempts if a.what == "submit"]
        saved += sum(a.what == "cases" for a in attempts)
        runs += sum(a.what == "run" for a in attempts)
        if not submitted:
            continue
        failed = collections.Counter(a.result[2:] for a in submitted if not a.passed)
        tries = next((i for i, a in enumerate(submitted, 1) if a.passed), None)
        last = max((a.when[:10] for a in submitted if a.passed), default="")
        submissions += len(submitted)
        accepted += sum(a.passed for a in submitted)
        failures += failed
        modules[p.module].append((tries, len(submitted)))
        questions.append((last, p, tries, len(submitted), failed, times(attempts)))
    if not questions:
        return f"No submissions recorded yet, only {count(runs + saved, 'run')}."

    first = sum(tries == 1 for _, _, tries, *_ in questions)
    solved = sum(tries is not None for _, _, tries, *_ in questions)
    parts = [
        "# Statistics",
        f"- {count(len(questions), 'question')} submitted, {solved} accepted, {first} of them on the first try\n"
        f"- {count(submissions, 'submission')}, {accepted} accepted ({accepted * 100 // submissions}%)\n"
        f"- {count(runs, 'run')} on the example cases" + (f", and {saved} on the saved ones" if saved else ""),
    ]
    if failures:
        total = failures.total()
        parts += ["## Why submissions failed", table(("Result", "Times", "Share"), [
            (name, str(n), f"{round(n * 100 / total)}%") for name, n in failures.most_common()])]
    rows = []
    for module, tried in sorted(modules.items()):
        done = [t for t, _ in tried if t]
        rows.append((nc.bare(module), str(len(tried)), str(sum(t == 1 for t in done)),
                     f"{sum(done) / len(done):.1f}" if done else ""))
    parts += ["## By module", table(("Module", "Questions", "First try", "Tries until accepted, on average"), rows)]
    rows = []
    for last, p, tries, total, failed, taken in sorted(questions, key=lambda q: (q[0], q[1].module, q[1].question)):
        days = (today - datetime.date.fromisoformat(last)).days if last else None
        rows.append((f"{nc.bare(p.module)}/{nc.bare(p.question)}", p.difficulty,
                     "not yet" if days is None else "today" if days == 0 else f"{days} days ago",
                     taken, str(tries or "-"), str(total), ", ".join(f"{n}x {name}" for name, n in failed.most_common())))
    parts += ["## By question, longest since accepted first", table(
        ("Question", "Difficulty", "Last accepted", "Your time", "Tries until accepted", "Submissions", "Failed with"), rows)]
    return "\n\n".join(parts)
