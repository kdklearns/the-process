"""The NeetCode 250: the list, and where each problem lives in src."""

import re
from pathlib import Path
from typing import NamedTuple

from command import ROOT, say

JAVA = ROOT / "src/main/java"
PROBLEMS = JAVA / "org/kdklearns/neetcode_250"
LIST = Path(__file__).with_name("problems.tsv")


# --- the list ----------------------------------------------------------------


class Problem(NamedTuple):
    module: str      # m_05_linked_list
    question: str    # q_04_reorder_list
    number: str      # LeetCode's own number, 143
    slug: str        # reorder-list
    difficulty: str
    neetcode: str    # NeetCode's own slug for it
    title: str

    @property
    def dir(self):
        return PROBLEMS / self.module / self.question

    @property
    def url(self):
        return f"https://leetcode.com/problems/{self.slug}/"


def load_problems():
    rows = LIST.read_text().splitlines()
    return [Problem(*row.split("\t")) for row in rows if row and row[0] != "#"]


def bare(folder):
    """m_05_linked_list -> linked_list"""
    return re.sub(r"^[mq]_\d+_", "", folder)


def without_comments(java):
    return re.sub(r"/\*.*?\*/|//[^\n]*", "", java, flags=re.S)


def is_starter(path):
    """LeetCode's starter code has no statements, so no semicolons either."""
    code = without_comments(path.read_text())
    return ";" not in re.sub(r"^\s*(package|import)\b.*$", "", code, flags=re.M)


def package_of(directory):
    return ".".join(directory.relative_to(JAVA).parts)


# --- creating files ----------------------------------------------------------


def create(problem, folder=None, class_name=None, code=True):
    """problem.md, and LeetCode's starter code in the folder. Returns the code's path."""
    from neetcode import leetcode  # only now: networking is slow to load, and few commands need it
    return leetcode.create(problem, folder, class_name, code)


def write_new(path, text):
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    say(f"created {path.relative_to(ROOT)}")
