"""Compiling and running, with the settings of this project."""

import re
import subprocess
import sys
import tempfile
from pathlib import Path

import find
from command import ROOT, die, say

OUT = ROOT / "target/dsa"
TOOLS = ROOT / "target/tools"  # programs of our own: the recorder of debug and the judge of run -c
# A few small files are compiled before Java's usual settings pay off. These start faster and use less memory.
LIGHT = ["-J-XX:TieredStopAtLevel=1", "-J-XX:+UseSerialGC", "-J-XX:-UsePerfData"]
SOURCEPATH = ["-sourcepath", "src/main/java:src/test/java"]  # so what a file refers to is compiled too
MEMORY = "-Xmx512m"  # so an endless loop can't fill the whole computer. The same as in debug
QUIET = "-XX:-UsePerfData"  # or programs that start at the same moment can print a warning between your output


def relative(file):
    return str(file.relative_to(ROOT))


def class_of(test):
    """src/test/java/org/kdklearns/.../Test.java -> org.kdklearns.....Test"""
    return ".".join(test.relative_to(ROOT / "src/test/java").with_suffix("").parts)


def javac(*arguments, **options):
    """--release 21: this project is Java 21, even though the installed JDK is newer."""
    return subprocess.run(["javac", *LIGHT, "--release", "21", *arguments], cwd=ROOT, **options)


def tool(name, *sources):
    """The folder with a program of our own, compiled if it's new or was changed"""
    compiled = TOOLS / f"{name}.class"
    if not compiled.exists() or any(source.stat().st_mtime >= compiled.stat().st_mtime for source in sources):
        TOOLS.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=TOOLS) as folder:  # so another command never sees half of it
            if javac("-d", folder, *sources).returncode:
                die(f"Java couldn't compile {name}.java, see above")
            for file in sorted(Path(folder).iterdir(), key=lambda file: file.name == compiled.name):
                file.replace(TOOLS / file.name)
    return TOOLS


def compile_test(test):
    """A test with everything it uses. -g keeps variable names and line numbers for debug."""
    return javac(*SOURCEPATH, "-g", "-d", OUT, relative(test)).returncode == 0


def execute(test, out):
    return subprocess.run(["java", MEMORY, QUIET, "-cp", out.relative_to(ROOT), class_of(test)], cwd=ROOT).returncode


def revision_output(revision):
    """Its own folder, so the old solution can't get in between"""
    return ROOT / "target/revise" / revision.stem.removesuffix("_Revision")


def compile_revision(revision, test):
    """Compile a revision in the place of the class its test uses.

    The test calls Solution (or Codec, MyHashSet, ...) from its own package. The
    revision is called _2026_12_23_Revision and lives in revise/. So this compiles a
    copy of it that takes the solution's place. Every line stays on its line and the
    file keeps its name, so errors and stack traces fit the real one.
    """
    solution = find.solution_of(test)
    name = solution.stem if solution else "Solution"
    out, folder = revision_output(revision), test.parent.relative_to(ROOT / "src/test/java")
    package = f"package {'.'.join(folder.parts)};"

    code = re.sub(rf"\b_{revision.stem}\b", name, revision.read_text())
    code = re.sub(rf"\bpublic\s+((final|abstract)\s+)?class\s+{name}\b", f"class {name}", code)
    code, found = re.subn(r"^[ \t]*package\s[^;\n]*;", package, code, count=1, flags=re.M)
    copy = out / "sources" / folder / revision.name
    copy.parent.mkdir(parents=True, exist_ok=True)
    copy.write_text(code if found else f"{package} {code}")

    result = javac(*SOURCEPATH, "-g", "-d", out, relative(copy), relative(test), capture_output=True, text=True)
    errors = (result.stdout + result.stderr).replace(relative(copy), relative(revision))
    if errors:
        print(errors.rstrip("\n"), file=sys.stderr, flush=True)
    if result.returncode:
        # Only the test is wrong: it wants something the revision doesn't have.
        wrong = {file for file in (test, revision) if re.search(rf"^{re.escape(relative(file))}:\d+: error:", errors, re.M)}
        if wrong == {test}:
            say("\nThe test expects something this revision does not have, like another method name.")
        return False

    # Without this class in the revision, javac would have quietly used the old solution.
    compiled = out / folder / f"{name}.class"
    if not compiled.exists() or revision.name.encode() not in compiled.read_bytes():
        say(f"{relative(revision)}:1: error: the class to test should be called _{revision.stem} here")
        return False
    return True


def empty_test(test):
    """The start of a new Test.java"""
    solution = find.solution_of(test)
    # Only if the class to test is called Solution, not Codec, MyHashMap, ...
    first = "        Solution solution = new Solution();\n" if not solution or solution.name == "Solution.java" else ""
    return (f"package {class_of(test).removesuffix('.Test')};\n\npublic class Test {{\n"
            f"    public static void main(String[] args) {{\n{first}    }}\n}}\n")
