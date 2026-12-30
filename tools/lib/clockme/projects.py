"""Your projects and their colours, in journal/projects.tsv. Change a colour there, and every page follows."""

import difflib
import re
import unicodedata

from clockme.clock import MAIN
from command import ROOT, die

FILE = ROOT / "journal/projects.tsv"
SHADES = {  # soft ones, that you can tell apart
    "light green": "#a6d189", "soft yellow": "#e5c890", "blue": "#8caaee", "pink": "#f4b8e4", "peach": "#ef9f76",
    "teal": "#81c8be", "purple": "#ca9ee6", "red": "#e78284", "sky": "#99d1db", "sand": "#f2d5cf",
}
LONGEST = 30  # characters of a name
RESERVED = {"all": "means everything", "commits": "is a heading on every page", "notes": "is a heading on every page"}
HEADING = """# Your projects and their colours. track adds one when you start something new.
"""


def key(text):
    """core java, core_java and Core-Java are the same project"""
    return re.sub(r"[\W_]+", "-", text.casefold()).strip("-")


def load():
    """{name: colour}. A line that makes no sense has no colour, because that's no reason to stop."""
    rows = [line.split("\t") for line in FILE.read_text(encoding="utf-8").splitlines()] if FILE.exists() else []
    found = {"-".join(row[0].split()): row[1].strip() for row in rows
             if len(row) == 2 and row[0].strip() and re.fullmatch(r"#[0-9a-fA-F]{6}", row[1].strip())}
    return {MAIN: SHADES["light green"], **found}


def split(words, known):
    """(project, the rest) for: core java L28 wildcards. The project is None if it isn't known."""
    names = {key(name): name for name in known}
    for size in range(len(words), 0, -1):
        if name := names.get(key(" ".join(words[:size]))):
            return name, " ".join(words[size:])
    return None, " ".join(words[1:])


def check(name):
    """Stop if this can't be the name of a new project."""
    if reason := RESERVED.get(key(name)):
        die(f"'{name}' can't be a project, because it {reason}. For notes in this repo: track {MAIN} {name}")
    if not key(name) or name.startswith(("-", "#")) or any(unicodedata.category(c)[0] == "C" for c in name):
        die(f"'{name}' doesn't work as the name of a project. It's one word, like core-java")
    if len(name) > LONGEST:
        die(f"'{name}' is too long for a project. First its name in one word, and then what you're doing")


def close_to(name, known):
    """The project you probably meant, or None"""
    names = {key(known_name): known_name for known_name in known}
    return next((names[match] for match in difflib.get_close_matches(key(name), names, 1, 0.75)), None)


def add(name, colour):
    FILE.parent.mkdir(parents=True, exist_ok=True)
    text = FILE.read_text(encoding="utf-8") if FILE.exists() else f"{HEADING}{MAIN}\t{SHADES['light green']}\n"
    draft = FILE.with_name(FILE.name + ".new")  # so an interruption can't leave half a file
    draft.write_text(text + "\n" * (not text.endswith("\n")) + f"{name}\t{colour}\n", encoding="utf-8")
    draft.replace(FILE)


def rgb(colour):
    """#a6d189 -> 166;209;137, the way terminals want it"""
    return ";".join(str(int(colour[i:i + 2], 16)) for i in (1, 3, 5))


def paint(text, colour):
    return f"\033[38;2;{rgb(colour)}m{text}\033[0m" if colour else text
