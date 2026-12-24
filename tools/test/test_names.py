"""What a name, a number, a URL or a folder means. Every command asks lib/find.py, so this counts for all."""

import os

from harness import TestCase

TWO_SUM = "main/neetcode_250/m_01_arrays_and_hashing/q_04_two_sum"
TWO_POINTERS = "main/neetcode_250/m_02_two_pointers"
REVERSE = "main/neetcode_250/m_05_linked_list/q_01_reverse_linked_list"
VARIANTS = [f"{REVERSE}/iterative/Solution.java", f"{REVERSE}/stack/Solution.java"]
REVISIONS = [f"{REVERSE}/revise/2026_01_01_Revision.java", f"{REVERSE}/revise/2026_02_02_Revision.java"]


class Names(TestCase):
    def setUp(self):
        super().setUp()
        self.find = self.project.load("find")
        self.addCleanup(os.chdir, "/")

    def hits(self, words, folder="/", flags=()):
        os.chdir(self.project.path(folder))
        self.find.places.cache_clear()
        return self.find.target(words.split(), flags)

    def files(self, words="", folder="/", flags=()):
        hits, kind = self.hits(words, folder, flags)
        return sorted(self.project.short(file) for hit in hits for file in self.find.files(hit, kind))

    def questions(self, words="", folder="/"):
        return len(self.hits(words, folder)[0])

    def refuses(self, words, *texts):
        with self.assertRaises(SystemExit) as stopped:
            self.hits(words)
        for text in texts:
            self.assertIn(text, str(stopped.exception))

    def check(self, wanted, look=None):
        """{what you type: the files that are meant}"""
        for words, files in wanted.items():
            with self.subTest(words):
                self.assertEqual((look or self.files)(words), files)

    def test_one_question_has_many_names(self):
        names = ("two sum", "two_sum", "two-sum", "Two Sum", "TWO SUM", "twosum", "1", "q_04_two_sum",
                 "leetcode.com/problems/two-sum", "https://leetcode.com/problems/two-sum/",
                 "https://leetcode.com/problems/two-sum/description/?envType=x")
        self.check({name: [f"{TWO_SUM}/Solution.java"] for name in names})  # and never Two Sum II

    def test_all_250_are_found_by_name_number_and_url(self):
        for p in self.project.load("neetcode.problems").load_problems():
            for name in (p.question, p.question[5:].replace("_", " "), p.title, p.slug, p.number, p.url):
                if p.title == "Binary Search" and name not in (p.question, p.number):
                    continue  # that's the module
                with self.subTest(name):
                    hits, _ = self.find.find([name])
                    self.assertEqual([hit.place.problem.slug for hit in hits], [p.slug])

    def test_variants(self):
        self.check({
            "reverse linked list": VARIANTS,
            "reverse linked list/stack": VARIANTS[1:],
            "reverse linked list stack": VARIANTS[1:],
            "reverselinkedlist/stack": VARIANTS[1:],
            "reverse_linked_list/it": VARIANTS[:1],
        })
        self.refuses("reverse linked list/foo", "has no 'foo' variant, only: ", "solve -n reverse linked list/foo")

    def test_classes_and_your_own_packages(self):
        self.check({
            "MyHashSet": ["main/neetcode_250/m_01_arrays_and_hashing/q_09_design_hashset/MyHashSet.java"],
            "myhashmap": ["main/data_structures/hashmap/using_arraylist/MyHashMap.java",
                          "main/neetcode_250/m_01_arrays_and_hashing/q_10_design_hashmap/MyHashMap.java"],
            "my linked": ["main/data_structures/linked_list/singly_linked_list/MyLinkedList.java"],
            "utils": ["main/neetcode_250/m_05_linked_list/utils/ListNode.java",
                      "main/neetcode_250/m_05_linked_list/utils/Utils.java"],
            "Main": ["main/Main.java"],
        })

    def test_part_of_a_name_and_modules(self):
        self.check({"trapping": [f"{TWO_POINTERS}/q_13_trapping_rain_water/{variant}/Solution.java"
                                 for variant in ("extra_space", "two_pointers")]})
        self.check({"two pointers": 13, "m_02_two_pointers": 13, "heap": 12, "binary search": 14, "704": 1}, self.questions)
        self.assertGreater(self.questions("all"), 250)
        self.assertEqual(self.files("lru cache"), [])  # known, but not started
        self.refuses("cat", "nothing matches")  # not con-cat-enation: a word has to begin with it

    def test_a_typo_is_never_opened_but_gets_a_suggestion(self):
        for typo, meant in {
            "trappin rain watr": "trapping rain water", "tow sum": "two sum", "revlinkedlist": "reverse linked list",
            "lru cahce": "lru cache", "MyHashSte": "MyHashSet", "contans duplicate": "contains duplicate",
            "longest repeting": "longest repeating character replacement", "twosun": "two sum",
            "mxiumum depth": "maximum depth of binary tree", "q_04_two_sun": "two sum",
        }.items():
            with self.subTest(typo):
                self.refuses(typo, f"nothing matches '{typo}'", "did you mean: ", meant)
        self.refuses("zzzzqq", "nothing matches", "see the whole list with: solve all")
        self.refuses("???", "nothing to search for")

    def test_without_a_name_it_is_the_folder_you_are_in(self):
        tests = "test/neetcode_250/m_05_linked_list/q_01_reverse_linked_list"
        for folder, files in {
            TWO_SUM: [f"{TWO_SUM}/Solution.java"],
            REVERSE: VARIANTS,
            f"{REVERSE}/stack": VARIANTS[1:],
            f"{REVERSE}/revise": REVISIONS[1:],  # the latest one
            tests: [f"{tests}/iterative/Test.java"],
            f"{tests}/iterative": [f"{tests}/iterative/Test.java"],
            "main/data_structures/linked_list/singly_linked_list": ["main/data_structures/linked_list/singly_linked_list/MyLinkedList.java"],
        }.items():
            with self.subTest(folder):
                self.assertEqual(self.files(folder=folder), files)
        self.assertEqual(self.files("two sum", folder=REVERSE), [f"{TWO_SUM}/Solution.java"])  # a name comes first
        self.assertEqual(self.questions(folder=TWO_POINTERS), 13)
        self.assertEqual(self.files(folder=f"{REVERSE}/revise", flags=["-r"]), REVISIONS)
        self.assertEqual(self.files(folder=REVERSE, flags=["-r"]), REVISIONS)
        self.assertEqual(self.files(folder=f"{REVERSE}/revise", flags=["-t"]), [f"{tests}/iterative/Test.java"])

    def test_anywhere_else_it_is_everything(self):
        gone = self.project.path("main/gone")
        for folder in ("/", "tools", "src", "main/", "main/neetcode_250", "home"):
            with self.subTest(folder):
                self.assertGreater(self.questions(folder=folder), 250)
        gone.mkdir()
        os.chdir(gone)
        gone.rmdir()  # a folder that was deleted while you were in it
        self.assertGreater(len(self.find.target([])[0]), 250)

    def test_paths(self):
        test = "test/neetcode_250/m_02_two_pointers/q_02_valid_palindrome/Test.java"
        for path, folder, file in (
            ("Solution.java", f"{REVERSE}/stack", VARIANTS[1]),
            (".", f"{REVERSE}/stack", VARIANTS[1]),
            ("m_05_linked_list/q_01_reverse_linked_list/stack/Solution.java", "/", VARIANTS[1]),
            (str(self.project.path(VARIANTS[1]).relative_to(self.project.root)), "/", VARIANTS[1]),
            (str(self.project.path(test)), "/", test),
            (str(self.project.path(REVISIONS[0])), "/", REVISIONS[0]),
        ):
            with self.subTest(path):
                self.assertEqual(self.files(path, folder), [file])
        self.assertEqual(self.files("..", f"{REVERSE}/stack"), VARIANTS)
        self.refuses("tools/README.md", "there is no problem in tools/README.md")
