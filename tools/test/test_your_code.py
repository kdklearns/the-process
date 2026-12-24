"""The same as Java itself, on a copy of what's in src/ right now.

Your code may be unfinished: this doesn't check whether it works, only that compile and run say the
same about it as javac and java do.
"""

import re
import shutil
import subprocess
import unittest

from harness import REPO, TestCase

PARTS = 4  # they run at the same time


@unittest.skipUnless(any(REPO.glob("src/main/java/org/kdklearns/*")), "there is no code of yours here")
class YourCode(TestCase):
    def setUp(self):
        super().setUp()
        shutil.rmtree(self.project.root / "src")
        shutil.copytree(REPO / "src", self.project.root / "src")

    def files(self, pattern, part):
        return sorted(str(f.relative_to(self.project.root)) for f in self.project.root.glob(f"src/{pattern}"))[part::PARTS]

    def java(self, program, *arguments):
        """(what it printed, its exit code). Java itself, without my commands"""
        done = subprocess.run([program, *arguments], cwd=self.project.root, env=self.project.env, text=True, timeout=60,
                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        return done.stdout, done.returncode

    def javac(self, *files):
        return self.java("javac", "--release", "21", "-Xmaxerrs", "1000", "-d", "plain",
                         "-sourcepath", "src/main/java:src/test/java", *files)

    def compile_agrees(self, part):
        fine = []
        for file in self.files("**/*.java", part):
            printed, status = self.project.run(f"compile {self.project.root}/{file}")
            if status == 0:
                fine.append(file)
            else:
                self.assertIn("does not compile", printed)
                self.assertEqual(self.javac(file)[1], 1, f"{file} is fine, but compile says:\n{printed}")
        printed, status = self.javac(*fine)
        self.assertEqual(status, 0, f"compile found nothing wrong here:\n{printed}")

    def run_agrees(self, part):
        for file in self.files("test/**/Test.java", part):
            notes, compiled = self.javac(file)
            try:
                printed, status = self.project.run(f"timeout 20 run {self.project.root}/{file}")
            except subprocess.TimeoutExpired:
                continue
            if status == 124:
                continue  # an endless loop, or a test that takes long
            if compiled != 0:
                self.assertEqual(status, 1, file)
                continue
            package = re.search(r"^package ([\w.]+);", (self.project.root / file).read_text(), re.M)
            plain, wanted = self.java("java", "-cp", "plain", f"{package[1]}.Test" if package else "Test")
            self.assertEqual((printed.partition("\n")[2], status), (notes + plain, wanted), file)


for number in range(PARTS):
    setattr(YourCode, f"test_compile_agrees_with_javac_{number + 1}", lambda self, part=number: self.compile_agrees(part))
    setattr(YourCode, f"test_run_agrees_with_java_{number + 1}", lambda self, part=number: self.run_agrees(part))
