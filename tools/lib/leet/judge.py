"""Has a solution judged, and turns the verdict into an Attempt. LeetCode does that for run -l and
submit, and cases.py for run -c."""

import json
import re
import sys
import tempfile
import time
from pathlib import Path

import find
import java
import stopwatch
from command import ROOT, die, say
from leet import attempts
from neetcode import leetcode
from neetcode import problems as nc

SITE = "https://leetcode.com"
RESULTS = {
    10: "✓ Accepted", 11: "✗ Wrong Answer", 12: "✗ Memory Limit Exceeded", 13: "✗ Output Limit Exceeded",
    14: "✗ Time Limit Exceeded", 15: "✗ Runtime Error", 16: "✗ Internal Error", 20: "✗ Compile Error",
}
# LeetCode adds these imports to every solution, so code without them is fine.
IMPLIED = "import java.util.*; import java.util.function.*; import java.util.stream.*; import java.math.*; "
# Classes that LeetCode doesn't show, so that code with them can be compiled here. Cases.java brings them to life.
ONLY_THERE = {
    "GuessGame": "public class GuessGame { static int pick; int guess(int num) { return Integer.compare(pick, num); } }",
    "MountainArray": "public interface MountainArray { int get(int index); int length(); }",
}


def question(problem):
    found = leetcode.signed_in(lambda session: leetcode.ask(
        "query q($s: String!) { userStatus { isSignedIn } question(titleSlug: $s) "
        "{ questionId enableRunCode exampleTestcaseList metaData codeSnippets { langSlug code } } }",
        {"s": problem.slug}, session))["question"]
    starter = found and leetcode.starter_of(found)
    if not starter:
        die(f"LeetCode didn't show {problem.title}. It may need Premium, which your account doesn't have.")
    return {**found, "starter": starter, "meta": json.loads(found["metaData"] or "{}")}


# --- before sending ----------------------------------------------------------


def parameters(given):
    """int[] nums, Map<String, Integer> sizes -> ["nums", "sizes"]"""
    while "<" in given:  # a comma in there doesn't count
        given = re.sub(r"<[^<>]*>", "", given)
    return [value.split()[-1] for value in given.split(",") if value.strip()]


class Source:
    """A solution the way LeetCode wants it: no package, none of this repo's
    imports, and LeetCode's class name. Knows which line came from where."""

    def __init__(self, file, starter):
        self.file = file
        bare = nc.without_comments(starter)
        self.name = re.search(r"^(?:public )?class (\w+)", bare, re.M)[1]
        self.given = leetcode.commented_class(starter)  # ListNode and such
        self.calls = re.findall(r"^    public (?:([\w<>\[\], ]+?) )?(\w+)\((.*?)\) \{", bare, re.M)
        self.lines, self.numbers = [], []
        for number, line in enumerate(file.read_text().splitlines(), 1):
            line = re.sub(r"^\s*package\s[^;]*;", "", line)
            if m := re.match(r"\s*import\s+(?:static\s+)?org\.kdklearns\.[\w.]*?(\w+|\*)\s*;", line):
                if m[1] != "*" and m[1] != (self.given or [None])[0]:
                    die(f"{self.where(number)} uses your own {m[1]} class, which LeetCode doesn't have")
                continue
            if line.strip() or self.lines:  # no blank lines at the top
                self.lines.append(line)
                self.numbers.append(number)
        self.check_names(bare)

    def where(self, number):
        return f"{self.file.relative_to(ROOT)}:{number}"

    @property
    def code(self):
        return "\n".join(self.lines) + "\n"

    def check_names(self, starter):
        own = ("_" if self.file.parent.name == "revise" else "") + self.file.stem
        code = nc.without_comments(self.code)
        if not re.search(rf"\bclass\s+{self.name}\b", code):
            if not re.search(rf"\bclass\s+{own}\b", code):
                die(f"LeetCode expects a class called {self.name}, and {self.file.name} has none")
            self.lines = [re.sub(rf"\b{own}\b", self.name, line) for line in self.lines]
        for returns, method, _ in self.calls:
            if returns and not re.search(rf"\b{method}\s*\(", code):
                die(f"LeetCode calls a method named {method}, and {self.file.relative_to(nc.PROBLEMS)} has none")

    @property
    def caller(self):
        """Uses the class like LeetCode does, so that a changed parameter or return type doesn't compile"""
        lines = []
        for i, (returns, name, given) in enumerate(self.calls):
            values = ", ".join(parameters(given))
            lines.append(f"    {returns or 'Object'} call{i}({', '.join(filter(None, [f'{self.name} $', given]))}) throws Throwable {{ "
                         f"{'return ' * (returns != 'void')}{f'$.{name}' if returns else f'new {name}'}({values}); }}")
        return "class Caller$ {\n" + "\n".join(lines) + "\n}\n"

    def compile(self, folder, comfort=", so nothing was sent"):
        """Into this folder, exactly as LeetCode sees it. Stops here if that doesn't work."""
        files = {self.name: IMPLIED + self.code}
        if self.given:
            files[self.given[0]] = IMPLIED + self.given[1]
        files |= {name: text for name, text in ONLY_THERE.items() if re.search(rf"\b{name}\b", self.code)}
        files["Caller$"] = IMPLIED + self.caller
        for name, text in files.items():
            Path(folder, f"{name}.java").write_text(text, encoding="utf-8")
        javac = java.javac("-proc:none", "-nowarn", "-encoding", "UTF-8", "-d", folder,
                           *(f"{folder}/{name}.java" for name in files), capture_output=True, text=True)
        if javac.returncode:
            self.explain_errors(javac.stderr, str(folder), comfort)

    def explain_errors(self, output, folder, comfort):
        """Stop with javac's errors in your file. Or if it's fine by itself, with what LeetCode calls."""
        errors = re.split(rf"^(?={re.escape(folder)}/\S+\.java:\d+: error: )", output, flags=re.M)[1:]
        yours = [error for error in errors if not error.startswith(f"{folder}/Caller$")]
        if errors and not yours:
            returns, name, given = self.calls[int(re.search(r"java:(\d+)", errors[0])[1]) - 2]
            die(f"LeetCode calls {f'{returns} ' if returns else 'new '}{name}({given}), and yours doesn't fit that{comfort}")
        if yours:
            output = re.sub(r"^\d+ errors?\n", "", "".join(yours), flags=re.M) + attempts.count(len(yours), "error")
        output = re.sub(rf"^{re.escape(folder)}/{self.name}\.java:(\d+)", lambda m: self.where(self.original(m[1])), output, flags=re.M)
        die(f"this doesn't compile{comfort}\n\n" + output.replace(IMPLIED, "").rstrip())

    def original(self, line):
        """LeetCode's line number -> the one in your file"""
        return self.numbers[min(int(line), len(self.numbers)) - 1]

    def explain(self, error):
        """LeetCode's error with your line numbers, and without its own machinery."""
        kept = [line for line in error.splitlines() if "__Driver" not in line]
        text = re.sub(r"^Line (\d+):", lambda m: f"Line {self.original(m[1])}:", "\n".join(kept), flags=re.M)
        return re.sub(rf"at line (\d+), (?={self.name}\b)", lambda m: f"at line {self.original(m[1])}, ", text)


def culprit(error, lines):
    """The line of your own code that crashed, for a block()"""
    m = re.search(r"at line (\d+), (?!__)[\w$.]+(?![\w$./])", error)
    if not m or int(m[1]) > len(lines):
        return "", ""
    return f"Line {m[1]}", lines[int(m[1]) - 1].strip()


# --- talking to LeetCode -----------------------------------------------------


def prepare(place, file, doing):
    """What LeetCode says about the question, and the solution the way it wants it"""
    try:
        asked = question(place.problem)
    except leetcode.NoAnswer as error:
        sys.exit(f"{error}\n  to check it without internet: run -c {'-r ' * (file.parent.name == 'revise')}{place.name}")
    source = Source(file, asked["starter"])
    with tempfile.TemporaryDirectory() as folder:
        source.compile(folder)
    say(f"{doing} {file.relative_to(place.dir)} on LeetCode…")
    return asked, source


def post(problem, action, body):
    import urllib.error  # only now: networking is slow to load, and run -c doesn't need it

    def unclear(error):
        die(f"no clear answer from LeetCode ({error})."
               + (f" It may have arrived, so look before submitting again: stats {problem.number}" if action == "submit" else ""))

    try:
        answer = leetcode.send(f"{SITE}/problems/{problem.slug}/{action}/", body, leetcode.session())
    except urllib.error.HTTPError as error:
        if error.code == 429:
            die("LeetCode wants a few seconds between attempts. Nothing was sent, try again in a moment.")
        if error.code >= 500:
            unclear(error)
        status = leetcode.ask("{ userStatus { isSignedIn } }", session=leetcode.session())["userStatus"]
        if not status or not status["isSignedIn"]:
            die("your LeetCode login has expired. Nothing was sent. Try again, and it will ask you to sign in.")
        die(f"LeetCode refused this (HTTP {error.code}), probably its bot check. Nothing was sent."
               "\n  submit it on the website instead: stats picks it up from there")
    except (OSError, ValueError) as error:
        unclear(error)
    number = answer.get("submission_id") or answer.get("interpret_id")
    return number or die(f"LeetCode refused this: {answer.get('error') or answer}")


def wait_for(number):
    """Ask until the verdict is there. None if that takes over a minute."""
    trouble = 0
    for _ in range(80):
        time.sleep(0.8)
        try:
            verdict = leetcode.send(f"{SITE}/submissions/detail/{number}/check/", session=leetcode.session())
        except (OSError, ValueError):
            trouble += 1
            if trouble > 5:
                break
            continue
        if verdict.get("state") == "SUCCESS":
            return verdict
    return None


def inputs(testcase, meta):
    """[3,3]\\n6 -> nums = [3,3]\\ntarget = 6"""
    names = [p["name"] for p in meta.get("params", [])]
    lines = (testcase or "").split("\n")
    if meta.get("systemdesign") or len(names) != len(lines):
        return testcase or ""
    return "\n".join(f"{name} = {line}" for name, line in zip(names, lines))


def run(place, file):
    """LeetCode's Run button: the example cases only, not kept on your profile."""
    problem = place.problem
    asked, source = prepare(place, file, "running")
    if not asked["enableRunCode"]:
        die(f"LeetCode doesn't offer Run for {problem.title}, only submitting")
    cases = asked["exampleTestcaseList"]
    number = post(problem, "interpret_solution", {
        "lang": "java", "question_id": asked["questionId"], "typed_code": source.code, "data_input": "\n".join(cases)})
    v = wait_for(number) or die("LeetCode is taking too long to answer. Nothing was recorded.")

    # status_msg says "Accepted" as long as nothing crashed, even for wrong answers.
    marks = v.get("compare_result") or ""
    if v["status_code"] == 10:
        result = "✓ Passed" if marks and "0" not in marks else "✗ Wrong Answer"
    else:
        result = RESULTS.get(v["status_code"], f"✗ {v.get('status_msg')}")
    got, details = v.get("code_answer") or [], ""
    if v["status_code"] == 20:
        details = attempts.block([("Error", source.explain(v.get("full_compile_error") or v.get("compile_error") or ""))])
    elif not result.startswith("✓"):
        # A crash stops the run, so the case that caused it is the first without an answer.
        i = marks.index("0") if v["status_code"] == 10 and "0" in marks else len([a for a in got if a])
        def of(values): return values[i] if values and i < len(values) else ""
        error = source.explain(v.get("full_runtime_error") or v.get("runtime_error") or "")
        details = attempts.block([
            ("Error", error),
            culprit(error, source.file.read_text().splitlines()),
            ("Input", inputs(v.get("last_testcase") or of(cases), asked["meta"])),
            ("Expected", of(v.get("expected_code_answer"))),
            ("Got", of(got) if v["status_code"] == 10 else ""),
            ("Printed", of(v.get("std_output_list"))),
        ])
    total = v.get("total_testcases")
    return attempts.Attempt(
        attempts.timestamp(), "run", place.label(file), result, f"{v.get('total_correct') or 0}/{total}" if total else "",
        details=details, sent=source.code)


def submit(place, file):
    problem = place.problem
    asked, source = prepare(place, file, "submitting")
    number = post(problem, "submit", {
        "lang": "java", "question_id": asked["questionId"], "typed_code": source.code})
    record = None
    try:
        if wait_for(number):
            for _ in range(6):  # the comparison with others can take a moment
                record = records([number], breaks=0)[0] or record
                if record and (record["statusCode"] != 10 or record["runtimePercentile"] is not None):
                    break
                time.sleep(1)
    except (SystemExit, KeyboardInterrupt):
        pass  # it's on LeetCode either way, so say how to get it
    if record:
        return attempt(problem, number, record, asked["meta"], place.label(file), source)
    die(f"it was submitted, but the verdict didn't arrive.\n  get it with: stats {problem.number}")


# --- submissions LeetCode has on record --------------------------------------


def submissions(slug="", after=0):
    """[(id, slug)], newest first: a question's or everyone's, newer than the one called `after`"""
    found, more = [], True
    while more:
        page = leetcode.ask(
            "query q($o: Int!, $s: String) { submissionList(offset: $o, limit: 20, questionSlug: $s) "
            "{ hasNext submissions { id titleSlug } } }", {"o": len(found), "s": slug}, leetcode.session(), 5)["submissionList"]
        if not page or page["submissions"] is None:
            die("LeetCode didn't show your submissions, so your login has probably expired."
                " run -l and submit will ask for a new one.")
        found += [(int(s["id"]), s["titleSlug"]) for s in page["submissions"]]
        more = page["hasNext"] and page["submissions"] and found[-1][0] > after
        if more:
            time.sleep(0.2)
    return [(number, slug) for number, slug in found if number > after]


def records(numbers, breaks=6):
    """What LeetCode knows about these submissions. Beyond about 50 a minute it
    silently leaves some out, so then this takes a break and asks again."""
    fields = ("statusCode timestamp runtimeDisplay runtimePercentile runtimeDistribution memoryDisplay"
              " memoryPercentile totalCorrect totalTestcases lastTestcase expectedOutput codeOutput stdOutput"
              " compileError runtimeError code")
    found = {}
    while missing := [n for n in numbers if n not in found][:10]:
        answer = leetcode.ask("{ " + " ".join(
            f"s{n}: submissionDetails(submissionId: {n}) {{ {fields} }}" for n in missing) + " }",
            session=leetcode.session())
        found.update({n: answer[f"s{n}"] for n in missing if answer[f"s{n}"]})
        if all(n in found for n in missing):
            time.sleep(0.2)
        elif breaks:
            say("  LeetCode wants a break, trying again in 15 seconds…")
            time.sleep(15)
            breaks -= 1
        else:
            break
    return [found.get(n) for n in numbers]


def attempt(problem, number, d, meta, label="website", source=None):
    """One of those records as an Attempt"""
    explain = source.explain if source else lambda error: "\n".join(
        line for line in error.splitlines() if "__Driver" not in line)
    result = RESULTS.get(d["statusCode"], f"✗ Status {d['statusCode']}")
    runtime = memory = ""
    body = f"[On LeetCode]({SITE}/problems/{problem.slug}/submissions/{number}/)"
    if d["statusCode"] == 10:
        runtime, memory = beats(d["runtimeDisplay"], d["runtimePercentile"]), beats(d["memoryDisplay"], d["memoryPercentile"])
        names = [name for returns, name, _ in source.calls if returns] if source else []
        if said := attempts.complexity(source.code if source else d["code"] or "", [*(source and [source.name] or []), *names]):
            body += f"\n\n{said}"
        if m := re.fullmatch(r"(\d+) ms", d["runtimeDisplay"] or ""):
            if chart := attempts.curve(d["runtimeDistribution"], int(m[1])):
                body += f"\n\n```text\nRuntime: {runtime}\n\n{chart}\n```"
    elif d["compileError"]:
        body += "\n\n" + attempts.block([("Error", explain(d["compileError"]))])
    else:
        error = explain(d["runtimeError"] or "")
        lines = (source.file.read_text() if source else d["code"] or "").splitlines()
        body += "\n\n" + attempts.block([
            ("Error", error), culprit(error, lines), ("Input", inputs(d["lastTestcase"], meta)),
            ("Expected", d["expectedOutput"] or ""), ("Got", d["codeOutput"] or ""), ("Printed", d["stdOutput"] or "")])
    cases = f"{d['totalCorrect'] or 0}/{d['totalTestcases']}" if d["totalTestcases"] else ""
    return attempts.Attempt(attempts.timestamp(d["timestamp"]), "submit", label, result, cases, runtime=runtime,
                            memory=memory, details=body, sent=source.code if source else d["code"] or "")


def beats(display, percentile):
    return (display or "") + (f", beats {int(percentile)}%" if percentile is not None else "")


def sync(problem=None):
    """Record what you submitted on the website: for one question, or everything since
    the last time. Finished questions are saved right away, so it can be interrupted."""
    everything = {p.slug: p for p in nc.load_problems()}
    last = 0
    if not problem and leetcode.SYNCED.exists():
        last = int(leetcode.SYNCED.read_text())
    listed = submissions(problem.slug if problem else "", last)
    todo = {}
    for number, slug in listed:
        if slug in everything and everything[slug].dir.is_dir():
            todo.setdefault(everything[slug], []).append(number)
    total = 0
    for i, (question_, numbers) in enumerate(todo.items(), 1):
        known = {int(n) for a in attempts.load(question_)[2] for n in attempts.LINK.findall(a.details)}
        numbers = [n for n in reversed(numbers) if n not in known]
        if numbers:
            say(f"{i}/{len(todo)}  {question_.title}: {attempts.count(len(numbers), 'submission')} from the website")
            found = records(numbers)
            if None in found:
                die(f"LeetCode didn't show all submissions for {question_.title}. The questions before it are saved.")
            meta = question(question_)["meta"]
            attempts.add(question_, [attempt(question_, n, d, meta) for n, d in zip(numbers, found)])
            total += len(numbers)
    if listed and not problem:  # only now, so an interrupted import starts over
        leetcode.SYNCED.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        leetcode.SYNCED.write_text(str(listed[0][0]))
    return total


def catch_up(problem=None):
    """sync, for stats: what is recorded here is worth showing without LeetCode too."""
    if not leetcode.SESSION.exists():
        return
    try:
        sync(problem)
    except SystemExit as error:
        say(f"{error}\n  showing what is recorded here")


# --- run -l, run -c and submit ------------------------------------------------


def hand_in(hits, kind, judge):
    """Have the chosen solution judged, show the verdict and record it. Ends the program.
    judge(place, file) gives the verdict: run, submit, or that of cases.py."""
    known = [hit for hit in hits if hit.place.problem]
    if not known:
        die(f"{hits[0].place.title} isn't in the NeetCode 250, so there is nothing to judge it with")
    comfort = "Nothing was sent." if judge in (run, submit) else "There's nothing to judge yet."
    place, file = find.choose(known, "-r" if kind == "-r" else "", no_blanks=comfort)[0]
    problem, now = place.problem, time.time()
    seconds = stopwatch.read(file)  # already now, so waiting for LeetCode doesn't count
    say(f"{problem.module}/{problem.question}  #{problem.number} {problem.difficulty}")
    attempts.load(problem)  # stops now if the file is damaged, not after submitting
    verdict = judge(place, file)
    verdict.time = stopwatch.spoken(seconds, stopwatch.parts(file, seconds)) if seconds else ""
    show(verdict)
    number = attempts.add(problem, [verdict])
    after = f" after {stopwatch.spoken(seconds)}" if seconds else ""
    say(f"\nattempt {number}{after}, to read them all: stats {place.name}")
    if judge is submit and verdict.passed:
        if seconds:
            stopwatch.stop(file, seconds, now)
        ask_for_a_note(place, file, number)
    sys.exit(not verdict.passed)


def ask_for_a_note(place, file, number):
    """The gist of it, while it's fresh. A solution has one note, so if it's there already, you can change it. The new
    one goes under this attempt, and on the page of the day. If the question isn't on that yet, show takes it along."""
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        return
    from clockme import notes, page  # not at the top, because nothing else in here needs them

    def save(*steps):
        for step in steps:
            try:
                step()
            except (OSError, SystemExit) as error:  # it was accepted, whatever is wrong with a file
                say(error)

    save(lambda: notes.about(place.problem))  # what you changed in another editor comes first
    *before, this = attempts.load(place.problem)[2][:number]
    day = page.day_of_attempt(this)
    title = page.title_of(place, file, day)
    names = {place.label(file)} | ({"website"} if place.solutions == [file] else set())  # which doesn't say what it was
    noted = [(a, note) for a in before if a.code in names and (note := attempts.note_of(a))]
    earlier = next(((a, note) for a, note in reversed(noted) if a.accepted), None)
    gist = notes.gist_on_page(day, title) or (attempts.gist(earlier[0].details.split("\n"), earlier[1]) if earlier else [])
    if typed := ask(" ".join(" ".join(gist).split())):
        # It takes the place of what you've just seen. The rest stays, and so does the note of another day
        put = lambda note, instead=[typed]: attempts.follow([note], gist, instead)[0]
        changes = [(a, note, put(note, [])) for a, note in noted if page.day_of_attempt(a) == day]
        mine = attempts.note_of(this)
        save(lambda: attempts.change_notes(place.problem, [*changes, (this, mine, put(mine))]), lambda: page.change_note(day, title, put))
    save(lambda: notes.agree(day))


def ask(note):
    """What you make of your note, in one line. "" if you leave it as it is."""
    import readline
    import termios
    try:
        Path("/proc/self/comm").write_text("note")  # so that editor.lua knows it's only waiting for you
    except OSError:
        pass  # a Mac has no /proc
    question = "Your note, Enter keeps it: " if note else "A note for this one? Enter skips it: "
    if note and "libedit" in readline.__doc__:  # Python on a Mac. That can't fill in the old one
        question = f"Your note: {note}\nEnter keeps it, or type another one: "
    termios.tcflush(sys.stdin, termios.TCIFLUSH)  # what you typed while LeetCode was judging isn't your note
    readline.set_startup_hook(lambda: readline.insert_text(note))
    try:
        typed = " ".join(input(f"\n{question}").split())
    except (EOFError, KeyboardInterrupt, UnicodeError):
        print()
        return ""
    finally:
        readline.set_startup_hook(None)
    return "" if typed == note else typed


def show(verdict):
    colour = (lambda code, text: f"\033[{code}m{text}\033[0m") if sys.stdout.isatty() else (lambda code, text: text)
    cases = f"  {verdict.cases} cases" if verdict.cases else ""
    print("\n" + colour("1;32" if verdict.passed else "1;31", verdict.result) + cases)
    if verdict.memory:
        print(f"Memory:  {verdict.memory}")
    text = "\n".join(line for line in verdict.details.splitlines() if not line.startswith(("```", "[")))
    if text.strip():
        print(text.strip("\n"))
    sys.stdout.flush()
