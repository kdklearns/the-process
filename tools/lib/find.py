"""What you mean: turns words, or the folder you're in, into a problem and its files.

Every command goes through here, so the same words always mean the same thing.
"""

import dataclasses
import difflib
import functools
import re
from pathlib import Path
from typing import NamedTuple

from command import ROOT, die, pick
from neetcode import problems as nc

MAIN = ROOT / "src/main/java/org/kdklearns"
TEST = ROOT / "src/test/java/org/kdklearns"


def modified(file):
    return file.stat().st_mtime


@dataclasses.dataclass(frozen=True)
class Place:
    """A folder with the code for one thing: a question, or a package of your own"""

    dir: Path
    problem: nc.Problem | None = None  # None if it isn't in the NeetCode 250

    @property
    def is_question(self):
        return self.problem is not None or (
            self.dir.parent.parent == nc.PROBLEMS and re.match(r"q_\d+_", self.dir.name) is not None)

    @property
    def name(self):
        """What to type for it: two sum"""
        return nc.bare(self.dir.name).replace("_", " ")

    @property
    def title(self):
        return self.problem.title if self.problem else self.name

    @property
    def module(self):
        """linked_list, or data_structures/hashmap"""
        base = nc.PROBLEMS if nc.PROBLEMS in self.dir.parents else MAIN
        parent = self.dir.parent if self.dir != MAIN else MAIN
        return nc.bare(str(parent.relative_to(base)))

    @functools.cached_property
    def solutions(self):
        """Your code, latest first. Not revisions, and not the Node class some problems come with."""
        if not self.dir.is_dir():  # most of the 250, and searching them takes longer than this
            return []
        files = self.dir.rglob("*.java") if self.is_question else self.dir.glob("*.java")
        return sorted((f for f in files if f.parent.name != "revise" and f.name != "Node.java"),
                      key=modified, reverse=True)

    @functools.cached_property
    def revisions(self):
        """Latest first. The date is in the name."""
        if not self.dir.is_dir():
            return []
        return sorted(self.dir.glob("revise/[0-9]*_Revision.java"), key=lambda f: f.name, reverse=True)

    @functools.cached_property
    def started_at(self):
        """When work on it began, or None if there is no real code yet.

        The oldest file decides, so polishing an old solution or adding a missing
        problem.md doesn't change where you are in the list. Whole minutes, because
        a fresh git clone gives every file nearly the same time.
        """
        if all(nc.is_starter(f) for f in self.solutions):
            return None
        statement = self.dir / "problem.md"
        return min(map(modified, [*self.solutions, *([statement] if statement.exists() else [])])) // 60

    def label(self, file):
        """Solution, stack (a variant), MyHashSet (a class), or revise 2026-12-23"""
        if file.parent.name == "revise":
            return "revise " + file.stem.removesuffix("_Revision").replace("_", "-")
        parts = file.relative_to(self.dir).with_suffix("").parts
        return "/".join(parts[:-1] if len(parts) > 1 and parts[-1] == "Solution" else parts)

    def describe(self, file=None):
        """Two Sum, or Reverse Linked List / stack"""
        if not file:
            return self.title
        label = self.label(file)
        plain = label == "Solution" or label == file.stem and len(self.solutions) == 1 and self.problem
        return self.title if plain else f"{self.title} / {label}"

    def words(self, file=None):
        """What a search can match: the module, the name, and a file's variant or class"""
        text = f"{self.module}/{self.dir.name} {self.problem.slug if self.problem else ''}"
        if file:
            label = self.label(file).removesuffix("Solution")
            text += f" {label} " + re.sub(r"(?<=[a-z])(?=[A-Z])", " ", label)
        return re.sub(r"[\W_]+", " ", text).lower().split()


def question_dir(folder):
    """The folder of the question this one belongs to, or itself if it belongs to none"""
    if nc.PROBLEMS in folder.parents:
        question = nc.PROBLEMS.joinpath(*folder.relative_to(nc.PROBLEMS).parts[:2])
        if Place(question).is_question:
            return question
    return folder


@functools.cache
def places():
    """Every question of the list, started or not, and then your own packages."""
    listed = {p.dir: Place(p.dir, p) for p in nc.load_problems()}
    own = {question_dir(folder) for folder in {file.parent for file in MAIN.rglob("*.java")}} - listed.keys()
    return [*listed.values(), *map(Place, sorted(own))]


class Hit(NamedTuple):
    place: Place
    only: list | None = None  # just these solution files: a variant or a class you named
    revision: Path | None = None


def test_of(solution):
    return TEST / solution.parent.relative_to(MAIN) / "Test.java"


def files(hit, kind=""):
    """The solutions, the tests that exist (-t) or the revisions (-r) of a hit"""
    if kind == "-r":
        return [hit.revision] if hit.revision else hit.place.revisions
    found = hit.place.solutions if hit.only is None else hit.only
    if kind == "-t":  # two classes in one folder share a Test.java
        return [t for t in dict.fromkeys(map(test_of, found)) if t.exists()]
    return found


def test_for_revision(hit):
    """The question's own Test.java, else the latest of its variants, or None"""
    tests = files(hit, "-t")
    own = test_of(hit.place.dir / "Solution.java")
    return own if own in tests else max(tests, key=modified, default=None)


# --- where you are ------------------------------------------------------------


def main_side(path):
    """The same place in src/main for a path in src/test, or None outside both"""
    for side in (MAIN, TEST):
        if side in path.parents:
            return MAIN / path.relative_to(side)
    return None


def at(path):
    """(hits, kind) for a file or folder in src. None if it belongs to nothing in particular."""
    main, kind = main_side(path), "-t" if TEST in path.parents else ""
    if not main:
        return None
    above = set(main.parents)  # much faster than looking in .parents for every question
    for place in places():
        if kind and path.suffix and (tested := [f for f in place.solutions if test_of(f) == path]):
            return [Hit(place, tested)], kind
        if place.dir in above and place.is_question:
            if main.relative_to(place.dir).parts[0] == "revise":
                revision = main if main.suffix else next(iter(place.revisions), None)
                return [Hit(place, revision=revision)], "-r"
            return [Hit(place, [f for f in place.solutions if main == f or main in f.parents])], kind
        if main == place.dir:
            return [Hit(place)], kind
        if main.parent == place.dir and main.suffix:
            return [Hit(place, [main])], kind
    if main != nc.PROBLEMS and (below := [Hit(p) for p in places() if main in p.dir.parents]):
        return below, kind  # a module
    return None


def here():
    try:
        return at(Path.cwd())
    except FileNotFoundError:  # the folder was deleted while you were in it
        return None


# --- what you typed -----------------------------------------------------------


def normalise(text):
    """Name, number or URL -> the form names are compared in: reorder_list"""
    if url := re.search(r"leetcode\.com/problems/([\w-]+)", text.lower()):
        text = url[1]
    return re.sub(r"[\W_]+", "_", text.lower()).strip("_") or die("nothing to search for")


def in_module(key):
    return [p for p in places() if key in (p.dir.parent.name, nc.bare(p.dir.parent.name))
            and p.dir.parent.parent == nc.PROBLEMS]


def squash(name):
    """So that twosum, Pow(x, n) and MyHashSet are found too"""
    return re.sub(r"[\W_]+", "", name).lower()


def named(key):
    """Hits with exactly this name, number or class"""
    if found := [p for p in places() if key == p.dir.name or p.problem and key == p.problem.number
                 or squash(key) in (squash(nc.bare(p.dir.name)), p.problem and squash(p.problem.slug))]:
        return [Hit(p) for p in found]
    if key == "solution":
        return []
    return [Hit(p, same) for p in places() if (same := [f for f in p.solutions if squash(f.stem) == squash(key)])]


def matching(key, modules=True):
    """Hits where every word you typed starts a word of the name, the module or a variant.
    Whole beginnings only: "cat" should not find "concatenation"."""
    def fits(words):
        return all(any(word.startswith(part) for word in words) for part in key.split("_"))

    hits = []
    for p in places():
        ignore = set() if modules else set(p.module.split("_")) - set(normalise(p.name).split("_"))
        if fits([w for w in p.words() if w not in ignore]):
            hits.append(Hit(p))
        elif some := [f for f in p.solutions if fits([w for w in p.words(f) if w not in ignore])]:
            hits.append(Hit(p, some))
    return hits


def unknown(text):
    """Stop, with the closest names in case it was a typo."""
    key = normalise(text)
    names = {squash(f.stem): f.stem for p in places() for f in p.solutions if f.stem != "Solution"}
    names |= {squash(p.name): p.name for p in places()}
    vocabulary = sorted({word for p in places() for word in p.words()})
    fixed = [(difflib.get_close_matches(word, vocabulary, 1, 0.7) or [word])[0] for word in key.split("_")]
    close = [names[name] for name in difflib.get_close_matches(squash(key), names, 1, 0.8)] \
        or [hit.place.name for hit in matching("_".join(fixed))] \
        or [names[name] for name in difflib.get_close_matches(squash(key), names, 3)]
    die(f"nothing matches '{text}'"
        + (f"\n  did you mean: {', '.join(close[:3])}?" if close else "\n  see the whole list with: solve all"))


def as_path(text):
    """A real path, from where you are or from the top of the repo"""
    if "/" not in text and not text.endswith(".java") and text not in (".", ".."):
        return None
    for base in (Path("."), ROOT, MAIN, nc.PROBLEMS):
        if (path := base / text).exists():
            return path.resolve()
    return None


def find(words):
    """(hits, kind) for a name, part of one, a number, a URL, a class, a module, a path or all"""
    text = " ".join(words)
    if text.lower() == "all":
        return [Hit(p) for p in places()], ""
    if path := as_path(text):
        return at(path) or die(f"there is no problem in {text}")

    name, _, variant = (text, "", "") if "leetcode.com" in text.lower() else text.strip("/").partition("/")
    key = normalise(name)
    if not variant:
        hits = [Hit(p) for p in in_module(key)] or named(key) or matching(key)
        return hits or unknown(text), ""

    hits = named(key) or matching(key) or unknown(name)
    wanted = normalise(variant)
    for fits in (str.__eq__, str.startswith):
        if found := [Hit(h.place, some) for h in hits if (some := [
                f for f in h.place.solutions if fits(normalise(h.place.label(f)), wanted)])]:
            return found, ""
    if len(hits) > 1:
        die(f"none of the {len(hits)} questions matching '{name}' has a '{variant}' variant")
    place = hits[0].place
    known = ", ".join(place.label(f) for f in place.solutions)
    die(f"{place.title} has no '{variant}' variant" + (f", only: {known}" if known else " yet")
        + f"\n  to start it: solve -n {place.name}/{variant}")


def target(words, flags=()):
    """(hits, kind): what you typed, else where you are, else everything. kind is -t or -r if
    a flag, the path or your folder says so. In revise/ that's the latest one, -r lets you pick."""
    hits, kind = find(words) if words else here() or ([Hit(p) for p in places()], "")
    for flag in {"-t", "-r"} & set(flags):
        kind = flag
        if not words:
            hits = [hit._replace(revision=None) for hit in hits]
    return hits, kind


# --- choosing -----------------------------------------------------------------


def table(rows, marks=None):
    """[(place, file or None)] as aligned lines for the picker"""
    titles = [place.describe(file) for place, file in rows]
    width = min(60, max(map(len, titles), default=0))
    modules = [place.module.replace("_", " ") for place, _ in rows]
    middle = max(map(len, modules), default=0)
    return [
        f"{mark}{title:<{width}}  {module:<{middle}}"
        + (f"  {place.problem.difficulty:<6}  #{place.problem.number}" if place.problem else "")
        for mark, title, module, (place, _) in zip(marks or [""] * len(rows), titles, modules, rows)]


def choose(hits, kind="", several=False, no_blanks=""):
    """The [(place, file)] to work on: solutions, tests (-t) or revisions (-r). Asks if there's
    a choice. With no_blanks only those with code in them, and it's the comfort if there are none."""
    rows = [(hit.place, file) for hit in hits for file in files(hit, kind)]
    if not rows:
        missing(hits, kind)
    if no_blanks:
        first, rows = rows[0][1], [row for row in rows if not nc.is_starter(row[1])]
        if not rows:
            die(f"{first.relative_to(ROOT)} is still blank. {no_blanks}")
    if kind == "-r":
        rows.sort(key=lambda row: row[1].name, reverse=True)
    else:
        rows.sort(key=lambda row: modified(row[1]), reverse=True)
    return ask(rows, {"": "solutions", "-t": "tests", "-r": "revisions"}[kind], several)


def revisions_to_test(hits, several=False):
    """[(place, revision, the Test.java for it)]. Asks if there's a choice."""
    rows = [(hit.place, revision, test_for_revision(hit)) for hit in hits for revision in files(hit, "-r")]
    if not rows:
        missing(hits, "-r")
    ready = {revision: (place, revision, test) for place, revision, test in rows if test}
    if not ready:
        name = rows[0][0].name
        die(f"no Test.java for {rows[0][0].title} yet, so nothing can check the revision. To write one: solve -t {name}"
            f"\n  or use LeetCode's example cases: run -l -r {name}" if len({row[0] for row in rows}) == 1
            else f"none of the {len(rows)} revisions has a Test.java")
    order = sorted(ready, key=lambda revision: revision.name, reverse=True)
    left_out = len(rows) - len(ready)
    chosen = ask([(ready[revision][0], revision) for revision in order], "revisions", several,
                 f", {left_out} more without a Test.java" if left_out else "")
    return [ready[revision] for _, revision in chosen]


def ask(rows, what, several=False, note=""):
    if len(rows) == 1:
        return rows
    header = f"{len(rows)} {what}, latest first{note}" + ("   (Tab marks several)" if several else "")
    texts = table([(place, solution_of(file) or file) for place, file in rows])
    return [rows[i] for i in pick(header, list(zip(texts, (file for _, file in rows))), several)]


def solution_of(file):
    """The file with the class a Test.java tests. None for other files."""
    if file.name != "Test.java":
        return None
    main = MAIN / file.parent.relative_to(TEST)
    if (main / "Solution.java").exists():
        return main / "Solution.java"
    return next((f for f in sorted(main.glob("*.java"))
                 if not f.name.endswith("Node.java") and f.name != "ReAttempt.java"), None)


def upcoming(questions):
    """The first unstarted one after the one you began most recently, or None"""
    begun = [(p.started_at, i) for i, p in enumerate(questions) if p.started_at is not None]
    last = max(begun)[1] if begun else -1
    return next((p for p in [*questions[last + 1:], *questions[:last + 1]] if p.started_at is None), None)


def last_revised(place):
    """2026-12-23, or "" if never. Opened but left empty doesn't count."""
    dates = [f.name[:10].replace("_", "-") for f in place.revisions
             if re.fullmatch(r"\d{4}_\d\d_\d\d_Revision", f.stem) and not nc.is_starter(f)]
    return max(dates, default="")


def neglected(questions):
    """[(when you last revised it, place)] of those you've started, most neglected first"""
    return sorted(((last_revised(place), place) for place in questions if place.started_at is not None), key=lambda row: row[0])


def missing(hits, kind):
    """Say why there is nothing to choose from, and what would change that."""
    what = {"": "solution", "-t": "Test.java", "-r": "revision"}[kind]
    if len(hits) != 1:
        if len(hits) == len(places()):
            die(f"there is no {what} yet. To start one: " + {"": "next", "-t": "solve -t", "-r": "revise"}[kind])
        die(f"none of the {len(hits)} matching problems has a {what} yet")
    place, only, _ = hits[0]
    if not place.solutions:
        die(f"you haven't started {place.title} yet. To start it: solve {place.name}")
    if kind == "-r":
        die(f"no revision of {place.title} yet. To start one: revise {place.name}")
    name = place.name + (f"/{place.label(only[0])}" if only else "")
    die(f"no Test.java for {place.title} yet. To write one: solve -t {name}"
        + (f"\n  or use LeetCode's example cases: run -l {name}" if place.problem else ""))


def names(kind="", unstarted=False, own=True):
    """What Tab can complete, for shell.bash. With own=False only questions as a whole."""
    found, modules = [], {}
    for p in places():
        usable = files(Hit(p), kind)
        if not usable and not (unstarted and p.problem) or not (own or p.problem):
            continue
        found.append(p.name)
        if p.problem:
            modules[p.module.replace("_", " ")] = None
        if own and kind != "-r" and len(p.solutions) > 1:
            found += [f"{p.name}/{p.label(solution_of(f) or f)}" for f in usable]
        elif not p.problem:
            found += [f.stem for f in p.solutions]
    return sorted({*found, *modules, "all"})
