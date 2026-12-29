"""download, and opening questions without internet afterwards."""

import json
import os
import re
import unittest

from fake_leetcode import PNG
from harness import TestCase

SAVED = "home/.local/share/the-process"
LISTS = "main/neetcode_250/m_05_linked_list"
RAIN = "main/neetcode_250/m_02_two_pointers/q_13_trapping_rain_water"
PICTURE = '<p>Look: <img src="https://leetcode.com/%s" alt="" /></p>'


class Download(TestCase):
    online = True

    def setUp(self):
        super().setUp()
        self.project.replace(f"{RAIN}/problem.md", "https://assets.example", "https://leetcode.com")
        self.leetcode.pictures["/rain.png"] = PNG

    def saved(self):
        """The questions that are on this computer"""
        folder = self.project.path(f"{SAVED}/questions")
        return {file.stem for file in folder.glob("*.json")} if folder.exists() else set()

    def files(self):
        folder = self.project.path(SAVED)
        return {str(file.relative_to(folder)): file.read_bytes() for file in folder.rglob("*") if file.is_file()}

    def asked(self):
        """How many questions LeetCode was asked about"""
        return sum(len(re.findall(r"question\(titleSlug", r.body.get("query", ""))) for r in self.leetcode.requests)

    def lose_the_connection(self):
        self.project.connect_to("http://127.0.0.1:9")

    # --- all of it ---

    def test_everything_opens_without_internet_afterwards(self):
        self.leetcode.premium.clear()
        self.leetcode.statements["reorder-list"] = "<p>Statement with an <em>é</em>.</p>" + PICTURE % "one two.png"
        self.leetcode.pictures["/one%20two.png"] = PNG
        before = self.project.files()
        self.says("download", "statements and starter code: 250 of 250", "pictures: 2 of 2",
                  "✓ all 250 questions open without internet now", code=0)
        self.assertEqual(len(self.saved()), 250)
        self.assertEqual(self.project.files(), before)  # and nothing in src
        self.assertEqual({request.login for request in self.leetcode.requests}, {None})

        self.lose_the_connection()
        self.command("next")
        self.see("The statement of linked-list-cycle, from LeetCode")
        self.see("│.*public class Solution")
        self.cursor_in("Solution.java")
        self.type(":qa")
        self.landed_in(f"{LISTS}/q_03_linked_list_cycle")
        self.command("solve reorder list")
        self.see("Statement with an é")
        self.type(":qa")
        self.landed_in(f"{LISTS}/q_04_reorder_list")
        self.command("revise two sum")
        self.see(r"│.*public int\[\] twoSum\(")
        self.type(":qa")
        self.back()
        self.says("flyto -n lru cache", code=0)
        self.assertIn("class LRUCache", self.project.read(f"{LISTS}/q_11_lru_cache/LRUCache.java"))
        self.says("solve -n two sum/fast", "opening it needs a terminal", code=1)  # but it's there
        self.assertTrue(self.project.path("main/neetcode_250/m_01_arrays_and_hashing/q_04_two_sum/fast/Solution.java").exists())

    def test_the_files_are_the_same_as_from_leetcode_itself(self):
        self.leetcode.statements["clone-graph"] = "<p>A <code>Node</code></p>\r\n<pre>Input: x\r\nOutput: \u2264 \"y\"</pre>"
        self.says("flyto -n clone graph", code=0)
        folder = self.project.path("main/neetcode_250/m_11_graphs/q_06_clone_graph")
        online = {file.name: file.read_bytes() for file in folder.iterdir()}
        for file in folder.iterdir():
            file.unlink()
        self.says("download", code=0)
        self.lose_the_connection()
        self.says("flyto -n clone graph", code=0)
        self.assertEqual({file.name: file.read_bytes() for file in folder.iterdir()}, online)

    def test_a_second_time_only_gets_what_is_missing(self):
        self.leetcode.premium.clear()
        self.says("download", code=0)
        first = self.files()
        self.leetcode.requests.clear()
        printed = self.says("download", "✓ all 250 questions open", code=0)
        self.assertNotIn("statements", printed)
        self.assertEqual([r.path for r in self.leetcode.requests if r.path == "/graphql"], [])
        self.assertEqual(self.files(), first)
        self.project.path(f"{SAVED}/questions/two-sum.json").unlink()
        self.says("download", "statements and starter code: 1 of 1", code=0)
        self.assertEqual(self.asked(), 1)
        self.assertEqual(self.files(), first)

    def test_it_needs_no_shell_of_yours_and_no_names(self):
        self.leetcode.premium.clear()
        self.says(f"env -i HOME=$HOME PATH=/usr/bin:/bin PYTHONPATH=$PYTHONPATH {self.project.root}/tools/bin/download",
                  "✓ all 250 questions open", code=0)
        self.leetcode.requests.clear()
        self.says("download two sum", "it always gets all 250, so it takes no names", code=1)
        self.assertEqual(self.leetcode.requests, [])

    def test_in_a_terminal_it_counts_up_on_one_line(self):
        self.command("download")
        self.see(r"^statements and starter code: 250 of 250$")
        self.see("✓ 249 of 250 questions open without internet now")
        self.assertEqual(self.back().count("statements and starter code"), 1)

    # --- Premium ---

    def test_premium_without_a_login(self):
        self.says("download", "✓ 249 of 250 questions open without internet now",
                  "Not these, because they need LeetCode Premium: Meeting Rooms II\n",
                  "sign in with: run -l two sum, and then download again", code=0)
        self.assertNotIn("meeting-rooms-ii", self.saved())

    def test_premium_with_a_login_is_the_only_time_it_is_sent(self):
        self.project.sign_in()
        self.says("download", "✓ all 250 questions open without internet now", code=0)
        self.assertIn("meeting-rooms-ii", self.saved())
        with_login = [r for r in self.leetcode.requests if r.login]
        self.assertEqual(len(with_login), 1)
        self.assertEqual(re.findall(r'titleSlug: "([\w-]+)"', with_login[0].body["query"]), ["meeting-rooms-ii"])

    def test_premium_with_an_old_login_or_an_account_without_it(self):
        self.project.sign_in("an-old-login")
        self.says("download", "✓ 249 of 250", "your login has expired, get a new one with: run -l two sum", code=0)
        self.leetcode.unknown.add("meeting-rooms-ii")
        self.project.sign_in()
        printed = self.says("download", "✓ 249 of 250", "your account doesn't have it", code=0)
        self.assertNotIn("download again", printed)

    # --- what can go wrong ---

    def test_a_broken_connection_keeps_what_is_there(self):
        self.leetcode.patience = 4
        printed = self.says("download", "download: the connection to LeetCode broke (", "Run it again to go on from there", code=1)
        saved = self.saved()
        self.assertEqual(len(saved), 100)
        self.assertIn("100 of 250 questions are saved", printed)
        self.leetcode.requests.clear()
        self.leetcode.patience = float("inf")
        self.says("download", "statements and starter code: 150 of 150", "✓ 249 of 250", code=0)
        self.assertEqual(self.asked(), 150)

    def test_no_connection_at_all(self):
        self.lose_the_connection()
        self.says("download", "the connection to LeetCode broke (", "0 of 250 questions are saved", code=1)
        self.assertEqual(self.files(), {})

    def test_one_bad_moment_does_not_matter(self):
        """It asks again before it gives up."""
        answer, calls = self.leetcode.answer, []
        self.leetcode.answer = lambda request: (calls.append(1), "busy" if len(calls) <= 2 else answer(request))[1]
        self.says("download", "✓ 249 of 250", code=0)
        self.assertGreater(len(calls), 10)

    def test_something_else_than_an_answer(self):
        """The page of a hotel's wifi, LeetCode's bot check, or an error of its own"""
        for trouble in (302, 429, 503, "half"):
            with self.subTest(trouble):
                self.leetcode.trouble["/graphql"] = trouble
                self.says("download", "the connection to LeetCode broke (", code=1)
                self.assertEqual(self.files(), {})
        self.leetcode.trouble.clear()
        for strange in (b"<html>Welcome to our hotel</html>", b"null", b"[]", b'{"data": null}', b'{"errors": ["busy"]}',
                        b'{"data": {"userStatus": null}}', b" "):
            with self.subTest(strange):
                self.leetcode.pictures["/graphql"] = strange
                printed = self.says("download", "LeetCode's answer made no sense. Does this network want you to sign in "
                                    "first, in a browser?", "0 of 250", code=1)
                self.assertNotIn("Traceback", printed)
                self.assertEqual(self.files(), {})

    def test_damaged_files_are_fetched_again(self):
        self.leetcode.premium.clear()
        self.says("download", code=0)
        good = self.files()
        damage = {"two-sum": b"", "lru-cache": b'{"statement": "<p>half of i', "3sum": b"null", "4sum": b'{"statement": "x"}',
                  "house-robber": b'{"statement": null, "starter": null}', "word-ladder": b"\xff\xfe\x00", "coin-change": b"[1]"}
        for slug, data in damage.items():
            self.project.path(f"{SAVED}/questions/{slug}.json").write_bytes(data)
        self.leetcode.requests.clear()
        self.says("flyto -n lru cache", code=0)  # asks LeetCode, as if it weren't there
        self.assertEqual(len(self.leetcode.requests), 1)
        self.says("download", f"statements and starter code: {len(damage)} of {len(damage)}", code=0)
        self.assertEqual(self.files(), good)

    def test_ctrl_c_leaves_no_half_files(self):
        self.leetcode.premium.clear()
        for slug in ("reorder-list", "lru-cache", "clone-graph"):
            self.leetcode.statements[slug] = "<p>" + "long " * 200_000 + "</p>"
        self.command("download")
        self.terminal.wait(lambda: len(self.saved()) > 20, "it should have saved something")
        self.press("C-c")
        self.back()
        for name, data in self.files().items():
            with self.subTest(name):
                self.assertTrue(json.loads(data)["statement"])
                self.assertRegex(name, r"^questions/[\w-]+\.json$")
        self.says("download", "✓ all 250", code=0)

    def test_ctrl_c_does_not_wait_for_a_connection_that_hangs(self):
        self.leetcode.trouble["/graphql"] = "wait"
        self.command("download; echo exit $?")
        self.terminal.wait(lambda: len(self.leetcode.requests) == 3, "it should have asked")
        self.press("C-c")
        self.see("exit 130$", within=5)
        self.assertEqual(self.files(), {})

    @unittest.skipIf(os.getuid() == 0, "root may write everywhere")
    def test_a_folder_it_may_not_write_in(self):
        folder = self.project.path("home/.local/share")
        folder.mkdir(parents=True)
        folder.chmod(0o500)
        self.addCleanup(folder.chmod, 0o700)
        self.says("download", "can't save anything in ", "Permission denied", code=1)
        self.assertEqual(self.leetcode.requests, [])

    def test_without_download_it_says_what_would_help(self):
        self.lose_the_connection()
        before = self.project.files()
        self.project.connect_to(self.leetcode.address)
        self.leetcode.trouble["/graphql"] = "half"
        self.says("solve reorder list", "could not get an answer from LeetCode (IncompleteRead(", code=1)
        self.lose_the_connection()
        for command in ("solve reorder list", "next", "revise two sum"):
            self.says(command, "could not get an answer from LeetCode", "Nothing was changed",
                      "to open any question without internet, run this once while you're online: download", code=1)
        self.assertEqual(self.project.files(), before)

    # --- pictures ---

    def test_pictures_of_new_and_of_started_questions(self):
        for number, slug in enumerate(("reorder-list", "clone-graph")):
            self.leetcode.statements[slug] = PICTURE % f"{number}.png"
            self.leetcode.pictures[f"/{number}.png"] = PNG + bytes([number])
        self.project.replace(f"{RAIN}/problem.md", "rain.png", "rain.jpg")
        self.leetcode.pictures["/rain.jpg"] = b"\xff\xd8\xff and the rest"
        self.says("download", "pictures: 3 of 3", code=0)
        module = self.project.load("neetcode.leetcode")
        for name, data in (("0.png", PNG + b"\0"), ("1.png", PNG + b"\1"), ("rain.jpg", b"\xff\xd8\xff and the rest")):
            self.assertEqual(module.picture(f"https://leetcode.com/{name}").read_bytes(), data)
        self.leetcode.requests.clear()
        self.says("download", code=0)
        self.assertEqual([r.path for r in self.leetcode.requests if r.path != "/graphql"], [])

    def test_what_is_not_a_picture_is_not_kept(self):
        self.leetcode.pictures["/rain.png"] = b"<html>Welcome to our hotel</html>"
        self.says("download", "1 of the pictures didn't come through", "✓ 249 of 250", code=0)
        self.assertEqual([name for name in self.files() if name.startswith("pictures")], [])
        del self.leetcode.pictures["/rain.png"]
        self.leetcode.trouble["/rain.png"] = 404
        self.says("download", "1 of the pictures didn't come through", code=0)
        self.leetcode.trouble["/rain.png"] = "hang up"
        self.says("download", "1 of the pictures didn't come through", code=0)
        self.leetcode.trouble.clear()
        for data in (b'<?xml version="1.0"?>\n<!DOCTYPE svg>\n<svg xmlns="x"/>', b" <svg/>", b"GIF89a..", b"RIFF\x10\0\0\0WEBPVP8 "):
            with self.subTest(data):
                self.leetcode.pictures["/rain.png"] = data
                self.says("download", "pictures: 1 of 1", code=0)
                self.assertEqual([d for name, d in self.files().items() if name.startswith("pictures")], [data])
                for file in self.project.path(f"{SAVED}/pictures").iterdir():
                    file.unlink()

    def test_a_picture_site_that_is_blocked_does_not_stop_the_others(self):
        self.project.write(f"{RAIN}/problem.md", "\n\n".join(f"![x](https://leetcode.com/{n}.png)" for n in range(30)))
        for n in range(30):
            self.leetcode.pictures[f"/{n}.png"] = PNG
        for n in (0, 1, 2, 11, 29):
            del self.leetcode.pictures[f"/{n}.png"]
        self.says("download", "pictures: 30 of 30", "5 of the pictures didn't come through", code=0)
        self.leetcode.trouble[".png"] = "hang up"  # and if none of them comes, it doesn't try them all, three times
        for file in self.project.path(f"{SAVED}/pictures").iterdir():
            file.unlink()
        self.leetcode.requests.clear()
        self.says("download", "30 of the pictures didn't come through", code=0)
        self.assertLess(len([r for r in self.leetcode.requests if r.path.endswith(".png")]), 60)
