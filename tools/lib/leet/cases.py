"""Judges a solution on the cases that are saved in neetcode/cases, for run -c. It needs no internet.

Cases.java runs them, and stops at the first one that goes wrong. The rest is the same as with
LeetCode's judge: what gets compiled, what you see, and what ends up in attempts.md.
"""

import json
import re
import subprocess
import tempfile
from pathlib import Path

import java
from command import die, say
from leet import attempts, judge
from neetcode import problems as nc

FOLDER = Path(nc.__file__).with_name("cases")
JUDGE = Path(__file__).with_name("Cases.java")
LIGHT = ["-XX:TieredStopAtLevel=1", "-XX:+UseSerialGC"]  # it's done before Java's usual settings pay off


def read(file):
    """(names of the inputs, LeetCode's starter code, how many cases), from one of the files"""
    heading, found, cases = file.read_text(encoding="utf-8").partition("\ncases:\n")
    starter = re.search(r"^(?:/\*|(?:public )?class )", heading, re.M)
    if not found or not starter:
        damaged(file)
    names = re.search(r"^input: (.*)$", heading[:starter.start()], re.M)
    return names[1].split(", ") if names else [], heading[starter.start():], len(re.findall(r"^= ", cases, re.M))


def damaged(file):
    die(f"{file.name} in tools/lib/neetcode/cases is damaged, so nothing was judged. To get it back:\n  git restore {file}")


def run(place, file):
    """The verdict on a solution"""
    saved = FOLDER / f"{place.problem.slug}.txt"
    if not saved.exists():
        die(f"there are no saved cases for {place.title}. With internet, use: run -l {place.name}")
    names, starter, total = read(saved)
    source = judge.Source(file, starter)
    calls = [f"{name}/{len(judge.parameters(given))}" for returns, name, given in source.calls if returns]  # twoSum/2
    with tempfile.TemporaryDirectory() as folder:
        source.compile(folder, comfort="")
        say(f"running {file.relative_to(place.dir)} on {attempts.count(total, 'saved case')}…")
        ran = subprocess.run(
            ["java", java.MEMORY, java.QUIET, *LIGHT, "-cp", f"{java.tool('Cases', JUDGE)}:{folder}",
             "Cases", str(saved), source.name, *calls],
            stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="replace")
    try:
        v = json.loads(ran.stdout.splitlines()[-1])
    except (IndexError, ValueError):  # Java itself gave up, so all there is to show is what it said
        v = {"result": "Runtime Error", "error": ran.stderr.strip() or "Java stopped without a word"}
    if v["result"] == "Damaged":
        damaged(saved)

    passed, error = v["result"] == "Passed", source.explain(v.get("error", ""))
    return attempts.Attempt(
        attempts.timestamp(), "cases", place.label(file), f"{'✓' if passed else '✗'} {v['result']}",
        f"{v['passed']}/{total}" if "passed" in v else "", sent=source.code,
        details="" if passed else attempts.block([
            ("Error", error),
            judge.culprit(error, source.file.read_text().splitlines()),
            ("Call", v.get("call", "")),
            ("Input", judge.inputs(v.get("input", ""), {"params": [{"name": name} for name in names]})),
            ("Expected", v.get("expected", "")),
            ("Got", v.get("got", "")),
            ("Printed", v.get("printed", "")),
        ]))
