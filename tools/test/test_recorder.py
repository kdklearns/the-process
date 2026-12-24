"""What debug records. Every file in programs/ is a small program with, on top, what has to come out:

    // finished, 12 steps
    // What this one is about.
    //
    //   > last = last.next;            the line that is about to run
    //   last = (2)                     and what is shown beside it, as it is before that line
    //   ...
    //   > return last.val;             later on, in this order

The ending is finished, crashed, stuck, or limit and deep, with "of at most" the number of steps it
gets. To see all that is recorded, for a new program: python3 test_recorder.py lists/circle
"""

import json
import re
import sys
import unicodedata
from pathlib import Path

sys.dont_write_bytecode = True  # no __pycache__ in the repo
from harness import HERE, Project, TestCase

PROGRAMS = sorted(f for f in (HERE / "programs").glob("*/*.java"))
WIDTH = 76


def record(project, name, most=5000):
    """(steps, the ending, everything as text) of programs/<name>.java"""
    project.replace("tools/lib/debug/Recorder.java", "10_000_000_000L", "2_000_000_000L")  # when nothing happens
    file = project.path(f"test/{project.add_program(name)}/Test.java")
    printed, status = project.run(f"debug --record {file.relative_to(project.root)} {WIDTH} {most} ''")
    lines = printed.splitlines()
    try:
        *steps, ending = map(json.loads, lines)
    except ValueError:
        raise AssertionError(f"debug --record printed something else than JSON, with exit code {status}:\n{printed[:3000]}")
    return steps, ending, "\n".join(as_text(project, step) for step in steps)


def as_text(project, step):
    line = project.read(step["file"]).split("\n")[step["line"] - 1].strip()
    above = [f"✗ {step['error']}"] * bool(step["error"]) + [f"↩ {step['note']}"] * bool(step["note"])
    return "\n".join([f"> {line}", *above, *step["text"], ""])


def width(text):
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in text)


class Programs(TestCase):
    def check(self, name):
        top = re.match(r"(//.*\n)+", (HERE / f"programs/{name}.java").read_text())[0]
        kind, count, most = re.match(r"// (\w+)(?:, (\d+) steps?)?(?: of at most (\d+))?\n", top).groups()
        _, _, wanted = re.sub("^//(   )?", "", top, flags=re.M).rstrip("\n").partition("\n\n")
        wanted = wanted.split("\n...\n") if wanted else []
        steps, ending, recording = record(self.project, name, most or 5000)

        self.assertEqual(ending["end"], kind)
        if count:
            self.assertEqual(len(steps), int(count), "steps")
        self.assertNotIn("(could not read this step", recording)
        self.assertEqual([line for line in recording.split("\n") if not line.startswith("> ") and width(line) > WIDTH], [])

        rest = "\n" + re.sub(" +$", "", recording, flags=re.M) + "\n"
        for block in wanted:
            before, found, rest = rest.partition(f"\n{block}\n")
            if not found:
                self.fail(f"\n{block}\n... isn't recorded, or not in this order. All of it: python3 test_recorder.py {name}")
            rest = "\n" + rest

        if kind in ("finished", "crashed"):  # then it says the same as when it isn't recorded
            printed, _ = self.project.run(f"run programs/{Path(name).name}")
            self.assertEqual(printed.splitlines()[1:], ending["output"] + ending["errors"])


for program in PROGRAMS:
    title = f"{program.parent.name}/{program.stem}"
    setattr(Programs, "test_" + title.replace("/", "_"), lambda self, name=title: self.check(name))


if __name__ == "__main__":
    for title in sys.argv[1:]:
        most = re.match(r"// .* of at most (\d+)", (HERE / f"programs/{title}.java").read_text())
        steps, ending, recording = record(Project(), title, most[1] if most else 5000)
        print(f"{recording}\n{ending['end']}, {len(steps)} steps", *ending["output"], *ending["errors"], sep="\n")
