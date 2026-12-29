"""What LeetCode knows about a problem: its statement, pictures and starter code.

download saves all of that on this computer. LeetCode is only asked for what isn't there.
"""

import getpass
import hashlib
import html.parser
import json
import os
import re
import secrets
import sys

from command import NAME, SAVED, SETTINGS, die, say
from neetcode.problems import PROBLEMS, package_of, without_comments, write_new

API = "https://leetcode.com/graphql"
SESSION = SETTINGS / "leetcode_session"
SYNCED = SETTINGS / "last_synced"  # the newest submission that stats has recorded
QUESTIONS, PICTURES = SAVED / "questions", SAVED / "pictures"  # view.lua knows PICTURES too


# --- asking LeetCode ----------------------------------------------------------


def get(url, data=None, headers=None, redirect=False, timeout=20):
    """What is at this address, as bytes"""
    import http.client  # only now: they're slow to load, and most questions don't need them
    import urllib.request

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        """So the login cookie can't be forwarded to another site."""

        def redirect_request(self, *args):
            return None

    headers = headers or {"User-Agent": "Mozilla/5.0"}
    opener = urllib.request.build_opener(*[] if redirect else [NoRedirect])
    try:
        with opener.open(urllib.request.Request(url, data, headers), timeout=timeout) as response:
            return response.read()
    except http.client.HTTPException as error:  # it stopped halfway
        raise OSError(repr(error)) from error


def send(url, body=None, session=None, timeout=20):
    """One request to LeetCode, signed in if there's a session. Returns its JSON."""
    headers = {
        "Content-Type": "application/json",
        "Referer": "https://leetcode.com",
        "User-Agent": "Mozilla/5.0",
    }
    if session:
        token = secrets.token_hex(32)
        headers["Cookie"] = f"csrftoken={token}; LEETCODE_SESSION={session}"
        headers["x-csrftoken"] = token
    return json.loads(get(url, None if body is None else json.dumps(body).encode(), headers, timeout=timeout))


class NoAnswer(SystemExit):
    """Ends the program like die(), unless a command can say what would help."""


def ask(query, variables=None, session=None, timeout=20):
    """Send one GraphQL query to LeetCode and return its data."""
    try:
        return send(API, {"query": query, "variables": variables or {}}, session, timeout)["data"]
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise NoAnswer(f"{NAME}: could not get an answer from LeetCode ({error}). Nothing was changed.") from None


def fetch(slug):
    """(statement as HTML, Java starter code), from this computer if it's here"""
    if found := saved(slug):
        return found
    query = (
        "query q($s: String!) { question(titleSlug: $s) "
        "{ content codeSnippets { langSlug code } } userStatus { isSignedIn } }"
    )
    try:
        answer = ask(query, {"s": slug})
    except NoAnswer as error:
        sys.exit(f"{error}\n  to open any question without internet, run this once while you're online: download")
    if not answer["question"]:
        die(f"LeetCode doesn't know '{slug}'. Nothing was created.")
    if not answer["question"]["content"]:  # Premium: ask again, signed in
        answer = signed_in(lambda session: ask(query, {"s": slug}, session))
        if not answer["question"] or not answer["question"]["content"]:
            die("this one is for LeetCode Premium, which your account doesn't have. Nothing was created.")
    return answer["question"]["content"], starter_of(answer["question"])


def starter_of(question):
    java = [s["code"] for s in question["codeSnippets"] or [] if s["langSlug"] == "java"]
    return java[0].replace("\r\n", "\n") if java else None


def fetch_several(slugs, session=None):
    """({slug: (statement, starter code)}, are you signed in?), with a single request. Without
    those that LeetCode doesn't show you. Raises an error if there's no answer or a strange one."""
    query = "{ userStatus { isSignedIn } " + " ".join(
        f'q{i}: question(titleSlug: "{slug}") {{ content codeSnippets {{ langSlug code }} }}'
        for i, slug in enumerate(slugs)) + " }"
    answer = send(API, {"query": query, "variables": {}}, session)["data"]
    signed_in = bool((answer["userStatus"] or {}).get("isSignedIn"))
    found = {slug: answer[f"q{i}"] for i, slug in enumerate(slugs)}
    return {slug: (question["content"], starter_of(question)) for slug, question in found.items()
            if question and question["content"]}, signed_in


# --- on this computer ---------------------------------------------------------


def saved(slug):
    """(statement as HTML, Java starter code), or None if it isn't here or damaged"""
    try:
        found = json.loads((QUESTIONS / f"{slug}.json").read_text(encoding="utf-8"))
        statement, starter = found["statement"], found["starter"]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return (statement, starter) if statement and isinstance(statement, str) else None


def save(slug, statement, starter):
    keep(QUESTIONS / f"{slug}.json", json.dumps({"statement": statement, "starter": starter}).encode())


def picture(url):
    """Where a picture is saved. view.lua gives it the same name."""
    return PICTURES / hashlib.sha256(url.encode()).hexdigest()


def keep(file, data):
    """Write it whole or not at all, also if you press Ctrl+C or the disk is full."""
    file.parent.mkdir(parents=True, exist_ok=True)
    draft = file.with_name(f"{file.name}.{os.getpid()}")
    try:
        draft.write_bytes(data)
        draft.replace(file)
    finally:
        draft.unlink(missing_ok=True)


# --- signing in ---------------------------------------------------------------


def session():
    """The saved login. Asks for it if there is none."""
    if not SESSION.exists():
        login("you're not signed in to LeetCode yet.")
    return SESSION.read_text().strip()


def signed_in(request):
    """request(session), again after a new login if the saved one has expired.
    The answer must have userStatus { isSignedIn }."""
    answer = request(session())
    if (answer.get("userStatus") or {}).get("isSignedIn"):
        return answer
    login("your LeetCode login has expired.")
    return request(session())


def login(why):
    """Ask for the browser's LeetCode login and save it."""
    if not (sys.stdin.isatty() and sys.stderr.isatty()):
        die(f"{why} Run this in a terminal, and it will ask you to sign in.")
    say(f"{why[0].upper()}{why[1:]} In a browser where you're signed in to leetcode.com:\n"
        "  1. press F12 and open Application (Chrome) or Storage (Firefox)\n"
        "  2. open Cookies > https://leetcode.com\n"
        "  3. in the table, double-click the Value of LEETCODE_SESSION and copy it\n"
        "     (if a side panel shows it as a list of 3, that's the same value cut at its dots)\n\n"
        "It works like a password: never share or commit it.")
    pasted = getpass.getpass("Paste it here (stays hidden): ").strip()
    pasted = pasted.removeprefix("LEETCODE_SESSION=").rstrip(";")
    # It's a JWT: three long parts joined by dots. Browsers may show, and copy,
    # those parts as a list.
    parts = re.findall(r"[\w-]{20,}", pasted, re.ASCII)
    if len(parts) == 3:
        pasted = ".".join(parts)
    if not re.fullmatch(r"[\w.%=+/-]+", pasted, re.ASCII):
        die("that doesn't look like the cookie's value. Nothing was saved.")

    status = ask("{ userStatus { isSignedIn } }", session=pasted)["userStatus"]
    if not status or not status["isSignedIn"]:
        die("LeetCode didn't accept it. Nothing was saved.")
    SESSION.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    SESSION.unlink(missing_ok=True)
    with open(os.open(SESSION, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as file:
        file.write(pasted)
    SYNCED.unlink(missing_ok=True)  # it may be another account
    say(f"Signed in. Saved to {SESSION}\n")


# --- HTML to Markdown --------------------------------------------------------

SUPER = dict(zip("0123456789+-=()abcdefghijklmnoprstuvwxyz",
                 "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ᵃᵇᶜᵈᵉᶠᵍʰⁱʲᵏˡᵐⁿᵒᵖʳˢᵗᵘᵛʷˣʸᶻ"))
SUB = dict(zip("0123456789+-=()aehijklmnoprstuvx",
               "₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎ₐₑₕᵢⱼₖₗₘₙₒₚᵣₛₜᵤᵥₓ"))
BLOCKS = {"p", "div", "ul", "ol", "pre", "table", "img"}


class Node:
    def __init__(self, tag, attrs=()):
        self.tag, self.attrs, self.children = tag, dict(attrs), []


class TreeBuilder(html.parser.HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.root = Node("root")
        self.stack = [self.root]
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attrs):
        node = Node(tag, attrs)
        self.stack[-1].children.append(node)
        if tag not in ("img", "br", "hr"):
            self.stack.append(node)

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        # Zero-width characters are copy-paste leftovers in some statements.
        data = re.sub("[\u200b\u200c\u200d\ufeff]", "", data).replace("\xa0", " ")
        self.stack[-1].children.append(data)


def script(text, table, mark):
    """10<sup>4</sup> -> 10⁴, or 10^q when Unicode has no such character."""
    text = text.strip()
    if all(c in table or c == " " for c in text):
        return "".join(table.get(c, "") for c in text)
    return mark + (text if len(text) == 1 else f"({text})")


def plain(node):
    """Text only, for code spans and fenced blocks."""
    if isinstance(node, str):
        return node
    if node.tag == "br":
        return "\n"
    text = "".join(map(plain, node.children))
    if node.tag == "sup":
        return script(text, SUPER, "^")
    if node.tag == "sub":
        return script(text, SUB, "_")
    return text


def wrap(text, mark):
    """Markdown needs the marks to touch the words: ' in-place ' -> ' **in-place** '"""
    core = text.strip()
    if not core:
        return text
    start = text.index(core)
    return f"{text[:start]}{mark}{core}{mark}{text[start + len(core):]}"


def inline(node):
    if isinstance(node, str):
        return re.sub(r"\s+", " ", node).replace("*", r"\*")
    if node.tag == "code":
        if any(getattr(child, "tag", "") == "br" for child in node.children):
            lines = [line.strip() for line in plain(node).splitlines() if line.strip()]
            return "\n".join(f"`{line}`" for line in lines)
        return wrap(re.sub(r"\s+", " ", plain(node)), "`")
    if node.tag in ("sup", "sub"):
        return plain(node)
    if node.tag == "br":
        return "\n"
    if node.tag == "img":
        return ""  # images are blocks, see render()
    text = "".join(map(inline, node.children))
    if node.tag in ("strong", "b") and "**" not in text:
        return wrap(text, "**")
    if node.tag in ("em", "i") and "*" not in text:
        return wrap(text, "*")
    if node.tag == "a" and text.strip():
        href = node.attrs.get("href") or ""
        if href.startswith("/"):
            href = "https://leetcode.com" + href
        return f"[{text.strip()}]({href})"
    return text


def images(node, title):
    if isinstance(node, str):
        return []
    if node.tag == "img":
        source = (node.attrs.get("src") or "").replace(" ", "%20")
        return [f"![{node.attrs.get('alt') or title}]({source})"]
    return [image for child in node.children for image in images(child, title)]


def fence(text):
    lines = [line.rstrip() for line in text.strip("\n").splitlines()]
    return "```text\n" + "\n".join(lines).strip() + "\n```"


def paragraph(text):
    """One paragraph of Markdown, turned into a heading where it acts as one."""
    text = re.sub(r" *\n *", "\n\n", re.sub(r" {2,}", " ", text)).strip()
    if m := re.fullmatch(r"\*\*(Example ?\d*|Constraints|Custom Judge) ?:?\*\*:?", text):
        return [f"## {m[1]}"]
    if m := re.match(r"\*\*Follow[- ]?up ?:?\*\*:?\s*", text, re.I):
        return ["## Follow-up", text[m.end():]]
    return [text]


def example_pre(node, title):
    """<pre>Input: ... Output: ... Explanation: ...</pre>"""
    text = plain(node)
    blocks = images(node, title)
    m = re.search(r"^[ \t]*Explanation:?[ \t]*", text, re.M)
    if m and "\n" not in text[m.end():].strip() and text[:m.start()].strip():
        explanation = text[m.end():].strip()
        blocks.append(fence(text[: m.start()]))
        if explanation:
            blocks.append("Explanation: " + re.sub(r"([*_`<])", r"\\\1", explanation))
    else:
        blocks.append(fence(text))  # several lines: keep their alignment
    return blocks


def example_div(node, title):
    """The same three parts, as paragraphs in <div class="example-block">"""
    blocks, given = [], []
    for block in node.children:
        text = plain(block).strip()
        if re.match(r"(Input|Output)\b", text):
            blocks += images(block, title)
            given.append(re.sub(r"\s*\n\s*", "\n", text))
            continue
        if given and text:
            blocks.append(fence("\n".join(given)))
            given = []
        blocks += render([block], title)
    if given:
        blocks.append(fence("\n".join(given)))

    for i, block in enumerate(blocks):
        if m := re.match(r"\*\*Explanation ?:?\*\*:?\s*", block):
            rest = block[m.end():]
            if not rest and i + 1 < len(blocks) and re.match(r"[^-!|#>\d]", blocks[i + 1]) \
                    and not blocks[i + 1].startswith("```"):
                rest = blocks.pop(i + 1)
            blocks[i] = f"Explanation: {rest}".rstrip()
            break
    return blocks


def list_items(node, title):
    lines, number = [], 0
    for item in node.children:
        if isinstance(item, str) or item.tag != "li":
            continue
        number += 1
        bullet = f"{number}. " if node.tag == "ol" else "- "
        blocks = render(item.children, title)
        text = blocks[0] if blocks else ""
        for block in blocks[1:]:
            text += ("\n" if re.match(r"- |\d+\. ", block) else "\n\n") + block
        pad = " " * len(bullet)
        lines.append(bullet + re.sub(r"\n(?=[^\n])", "\n" + pad, text))
    return "\n".join(lines)


def table(node):
    rows = []

    def collect(n):
        if isinstance(n, str):
            return
        if n.tag == "tr":
            cells = [c for c in n.children if not isinstance(c, str)]
            rows.append([re.sub(r"\s+", " ", inline(c)).strip().replace("|", r"\|") for c in cells])
        else:
            for child in n.children:
                collect(child)

    collect(node)
    if not rows:
        return ""
    lines = ["| " + " | ".join(row) + " |" for row in rows]
    lines.insert(1, "|" + "---|" * len(rows[0]))
    return "\n".join(lines)


def render(nodes, title):
    """A list of Markdown blocks, to be joined by blank lines."""
    blocks, run = [], []

    def flush():
        text = "".join(map(inline, run))
        run.clear()
        if text.strip():
            blocks.extend(b for b in paragraph(text) if b)

    for node in nodes:
        if isinstance(node, str) or node.tag not in BLOCKS:
            run.append(node)
            if not isinstance(node, str) and (found := images(node, title)):
                flush()
                blocks += found
            continue
        flush()
        classes = node.attrs.get("class") or ""
        if "simple-translate" in classes:
            continue  # a browser extension's leftovers, saved into one statement
        if node.tag == "img":
            blocks += images(node, title)
        elif node.tag == "pre":
            blocks += example_pre(node, title)
        elif node.tag in ("ul", "ol"):
            blocks.append(list_items(node, title))
        elif node.tag == "table":
            blocks.append(table(node))
        elif "example-block" in classes:
            blocks += example_div(node, title)
        else:
            blocks += render(node.children, title)
    flush()
    return [b for b in blocks if b.strip()]


def problem_md(problem, content):
    head = f"# {problem.title}\n\n[LeetCode {problem.number}]({problem.url}) · {problem.difficulty}"
    return "\n\n".join([head, *render(TreeBuilder(content).root.children, problem.title)]) + "\n"


# --- Solution.java -----------------------------------------------------------


def commented_class(java):
    """ListNode, TreeNode and Node come as a class inside a comment. Return it
    as (name, source) with public members, or None."""
    for comment in re.findall(r"/\*.*?\*/", java, re.S):
        lines = [re.sub(r"^ ?\* ?", "", line) for line in comment.strip("/").splitlines()]
        body = "\n".join(line for line in lines if not line.startswith("//"))
        if m := re.search(r"^(?:public )?class (\w+) \{\n.*?^\}", body, re.M | re.S):
            source = re.sub(r"^(    )(?!public\b)(?=\w)", r"\1public ", m[0], flags=re.M)
            return m[1], re.sub(r"^(?!public )", "public ", source, count=1)
    return None


def java_files(problem, starter, directory=None, class_name=None):
    """(path, {path: text}) for a fresh solution, plus the node class if it needs
    one. Revisions pass their own directory and class name."""
    directory = directory or problem.dir
    starter = (starter or "class Solution {\n    \n}").rstrip()
    original = re.search(r"^(?:public )?class (\w+)", without_comments(starter), re.M)[1]
    imports, files = [], {}

    if helper := commented_class(starter):
        name, source = helper
        home = PROBLEMS / problem.module / "utils"
        if name == "Node":
            home = problem.dir  # a different Node in every problem that has one
        elif not (home / f"{name}.java").exists():
            elsewhere = sorted(PROBLEMS.glob(f"*/utils/{name}.java"))
            home = elsewhere[0].parent if elsewhere else home
        needs = "".join(f"import java.util.{t};\n" for t in ("ArrayList", "List")
                        if re.search(rf"\b{t}<", source))
        files[home / f"{name}.java"] = "\n".join(
            [f"package {package_of(home)};\n", *([needs] if needs else []), f"{source}\n"])
        if home != directory:
            imports.append(f"import {package_of(home)}.{name};\n")
    if re.search(r"\bList<", without_comments(starter)):
        imports.append("import java.util.List;\n")

    path = directory / f"{original}.java"
    if class_name:
        # A class name can't start with a digit but a file name can, and Java
        # allows the two to differ as long as the class isn't public.
        path = directory / f"{class_name.lstrip('_')}.java"
        starter = re.sub(rf"\b{original}\b", class_name, starter)
        starter = re.sub(rf"^public (?=class {class_name}\b)", "", starter, flags=re.M)
    text = "\n".join([f"package {package_of(directory)};\n", *imports, starter + "\n"])
    return path, {**files, path: text}


# --- creating files ----------------------------------------------------------


def create(problem, folder=None, class_name=None, code=True):
    """problem.md, and LeetCode's starter code in the folder. Returns the code's path.
    Nothing that exists is overwritten."""
    content, starter = fetch(problem.slug)
    # Build every file before writing the first one, so a failure leaves nothing.
    text = problem_md(problem, content)
    path, files = java_files(problem, starter, folder, class_name)
    for file, source in files.items() if code else ():
        write_new(file, source)
    write_new(problem.dir / "problem.md", text)
    return path
