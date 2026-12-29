"""Stands in for leetcode.com: a small web server on this computer that answers the same way.
For tests with `online = True`:

    self.leetcode.answers("Wrong Answer", lastTestcase="[3,3]")   the next verdict
    self.leetcode.submitted                                       the code that was handed in
    self.leetcode.pictures["/rain.png"] = PNG                     at https://leetcode.com/rain.png

test_live.py asks the real one, to see if it still answers like this.
"""

import http.server
import json
import re
import threading
import time
from types import SimpleNamespace

STATUS = {
    "Accepted": 10, "Wrong Answer": 11, "Memory Limit Exceeded": 12, "Output Limit Exceeded": 13,
    "Time Limit Exceeded": 14, "Runtime Error": 15, "Internal Error": 16, "Compile Error": 20,
}
LIST_NODE = """/**
 * Definition for singly-linked list.
 * public class ListNode {
 *     int val;
 *     ListNode next;
 *     ListNode() {}
 *     ListNode(int val) { this.val = val; }
 * }
 */
"""
TREE_NODE = LIST_NODE.replace("singly-linked list", "a binary tree node").replace("ListNode", "TreeNode")
NODE = """/*
// Definition for a Node.
class Node {
    public int val;
    public List<Node> neighbors;
}
*/

"""
PNG = b"\x89PNG\r\n\x1a\n and the rest of it"
METHOD = "class Solution {\n    public %s {\n        \n    }\n}"
STARTERS = {
    "two-sum": METHOD % "int[] twoSum(int[] nums, int target)",
    "reverse-linked-list": LIST_NODE + METHOD % "ListNode reverseList(ListNode head)",
    "merge-two-sorted-lists": LIST_NODE + METHOD % "ListNode mergeTwoLists(ListNode list1, ListNode list2)",
    "linked-list-cycle": LIST_NODE + "public " + METHOD % "boolean hasCycle(ListNode head)",
    "invert-binary-tree": TREE_NODE + METHOD % "TreeNode invertTree(TreeNode root)",
    "clone-graph": NODE + METHOD % "Node cloneGraph(Node node)",
    "lru-cache": "class LRUCache {\n\n    public LRUCache(int capacity) {\n        \n    }\n    \n"
                 "    public int get(int key) {\n        \n    }\n}\n\n/**\n * Your LRUCache object will be"
                 " instantiated and called as such:\n * LRUCache obj = new LRUCache(capacity);\n */",
}
PARAMETERS = {"two-sum": ["nums", "target"]}


class LeetCode:
    def __init__(self):
        self.logins = {"a-login"}            # the cookies it accepts
        self.premium = {"meeting-rooms-ii"}  # only shown to those who are signed in
        self.statements = {}                 # slug: HTML, for a statement of your own
        self.unknown = set()                 # slugs it doesn't have
        self.history = []                    # submissions, oldest first: see submission()
        self.judging = 1                     # how often it says that it's still judging, before the verdict
        self.comparing = 1                   # and after that, before it knows how many others you beat
        self.breaks = 0                      # so many times it says nothing about submissions, as if too busy
        self.trouble = {}                    # part of a path: an HTTP status, "hang up", "half" an answer or "wait"
        self.patience = float("inf")         # after so many requests it hangs up on all of them
        self.pictures = {}                   # path: bytes
        self.requests = []                   # everything that was asked, with the login that came with it
        self.answers("Accepted")

        self.closed = threading.Event()
        site = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                self.do_POST()

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"] or 0)) or "{}")
                cookie = re.search(r"LEETCODE_SESSION=([^;]*)", self.headers["Cookie"] or "")
                request = SimpleNamespace(path=self.path, body=body, login=cookie and cookie[1])
                site.requests.append(request)
                trouble = next((what for part, what in site.trouble.items() if part in self.path), None)
                if trouble == "hang up" or len(site.requests) > site.patience:
                    self.connection.close()
                    return
                public = self.path == "/graphql" or self.path in site.pictures
                if trouble == "wait":
                    site.closed.wait(60)
                    return
                half = trouble == "half"
                status = not half and trouble or (403 if request.login not in site.logins and not public else 200)
                if status != 200:
                    answer = b"<title>Just a moment...</title>"
                else:
                    answer = site.pictures.get(self.path) or json.dumps(site.answer(request)).encode()
                self.send_response(status)
                if status == 302:
                    self.send_header("Location", f"{site.address}/another-site")
                self.send_header("Content-Length", str(len(answer)))
                self.end_headers()
                self.wfile.write(answer[:len(answer) // 2] if half else answer)

            def log_message(self, *_):
                pass

        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.daemon_threads = True
        self.address = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, args=(0.05,), daemon=True).start()

    def close(self):
        self.closed.set()
        self.server.shutdown()
        self.server.server_close()

    # --- what a test says or asks ---

    def answers(self, verdict, **details):
        """The verdict on what's handed in next. The details have LeetCode's own names."""
        self.verdict, self.details = verdict, details

    def submission(self, slug, verdict="Accepted", code="class Solution {\n}", **details):
        """One that was made on the website"""
        number = 1000 + len(self.history)
        self.history.append((number, slug, self.record(verdict, code, **details)))
        return number

    @property
    def submitted(self):
        return [r.body["typed_code"] for r in self.requests if r.path.endswith("/submit/")]

    @property
    def tried(self):
        return [r.body["typed_code"] for r in self.requests if r.path.endswith("/interpret_solution/")]

    # --- what it answers ---

    def record(self, verdict, code, **details):
        passed = verdict == "Accepted"
        return {
            "statusCode": STATUS.get(verdict, 99), "timestamp": str(int(time.time())), "code": code,
            "runtimeDisplay": "2 ms" if passed else "N/A", "runtimePercentile": 99.4 if passed else None,
            "runtimeDistribution": '{"distribution": [["1", 5], ["2", 60], ["3", 9]]}' if passed else None,
            "memoryDisplay": "46 MB" if passed else "N/A", "memoryPercentile": 20.1 if passed else None,
            "totalCorrect": 66 if passed else 41, "totalTestcases": 66, "lastTestcase": "", "expectedOutput": "",
            "codeOutput": "", "stdOutput": "", "compileError": None, "runtimeError": None, **details}

    def answer(self, request):
        if request.path == "/graphql":
            return {"data": self.query(request.body["query"], request.body["variables"], request.login in self.logins)}
        slug = request.path.split("/")[2]
        if request.path.endswith("/submit/"):
            number = 5000 + len(self.history)
            self.history.append((number, slug, self.record(self.verdict, request.body["typed_code"], **self.details)))
            return {"submission_id": number}
        if request.path.endswith("/interpret_solution/"):
            return {"interpret_id": "runcode_1"}
        self.judging -= (busy := self.judging > 0)  # /submissions/detail/<number>/check/
        if busy:
            return {"state": "STARTED"}
        code = STATUS.get(self.verdict, 99)
        right = self.verdict == "Accepted"
        return {"state": "SUCCESS", "status_code": 10 if code == 11 else code, "status_msg": self.verdict,
                "compare_result": "11" if right else "10", "total_correct": 2 if right else 1, "total_testcases": 2,
                **self.details}

    def query(self, text, variables, signed_in):
        if "submissionList" in text:
            if not signed_in:
                return {"submissionList": None}
            mine = [(n, slug) for n, slug, _ in reversed(self.history) if variables["s"] in ("", slug)]
            page = mine[variables["o"]:variables["o"] + 20]
            return {"submissionList": {"hasNext": len(mine) > variables["o"] + 20,
                                       "submissions": [{"id": str(n), "titleSlug": slug} for n, slug in page]}}
        if "submissionDetails" in text:
            self.breaks -= (busy := self.breaks > 0)
            records = {} if busy or not signed_in else {n: record for n, _, record in self.history}
            if records and self.comparing:
                self.comparing -= 1
                records = {n: record | {"runtimePercentile": None} for n, record in records.items()}
            return {f"s{n}": records.get(int(n)) for n in re.findall(r"s(\d+): submissionDetails", text)}
        user = {"userStatus": {"isSignedIn": signed_in}}
        if several := re.findall(r'(\w+): question\(titleSlug: "([\w-]+)"\)', text):
            return {**user, **{name: self.question(slug, signed_in) for name, slug in several}}
        return {**user, "question": self.question(variables["s"], signed_in)} if "question(" in text else user

    def question(self, slug, signed_in):
        if slug in self.unknown:
            return None
        shown = signed_in or slug not in self.premium
        code = STARTERS.get(slug, METHOD % "int answer(int[] nums)")
        return {
            "content": self.statements.get(slug, f"<p>The statement of <code>{slug}</code>, from LeetCode.</p>") if shown else None,
            "codeSnippets": [{"langSlug": "java", "code": code}] if shown else None,
            "questionId": "1", "enableRunCode": True, "exampleTestcaseList": ["[2,7]\n9", "[3,3]\n6"],
            "metaData": json.dumps({"params": [{"name": name} for name in PARAMETERS.get(slug, ["nums"])]})}
