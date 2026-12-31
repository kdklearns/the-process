# Tests for tools/

```bash
tools/test/check                   # everything, about two minutes
tools/test/check pickers ctrl_d    # only tests with one of these words in their name
tools/test/check --live            # also ask the real LeetCode, with your login
```

You get one line per file, and for each failure what was expected and what was on the screen. The exit code is 1 if anything failed. It needs `nvim`, `tmux`, `fzf` and Java, and installs nothing.

## What is where

| Tests | What they check |
|---|---|
| `test_check.py` | `check` itself works in a terminal, and not only for an agent that has none. It cleans up when you stop it |
| `test_names.py` | how a name, number or URL becomes a question, and "did you mean" |
| `test_shell.py` | landing in the right folder, `Tab`, usage, unknown flags. In bash, and in zsh if it's installed |
| `test_pickers.py` | every command's picker |
| `test_editor.py` | nvim with the statement beside your code, and the terminal below it |
| `test_ghostty.py` | the same in a terminal like Ghostty: its keys, the mouse, pictures |
| `test_stopwatch.py` | `Ctrl+T`, breaks, crashes, and that the clock never disturbs what you're doing |
| `test_clock.py` | what the clock's files mean, also when many programs write at once, and that Python and nvim agree on it |
| `test_track.py` | `track`, the one clock it shares with `Ctrl+T`, and your prompt |
| `test_show.py` | the page of a day: that it's right, that what you write in it stays, and that an older one only gets what came later |
| `test_notes.py` | your notes and complexities: that the page and `attempts.md` say the same, whichever one you change, and that none gets lost |
| `test_times.py` | how long it took: that the page, `attempts.md` and the stopwatch say the same, whichever one you change. Also on random days |
| `test_report.py` | weeks and months, and that every number adds up |
| `test_new_questions.py` | `next`, `revise`, `solve -n`, `flyto -n`, and the files they make |
| `test_compile_and_run.py` | `compile`, `run` and `run -r` |
| `test_leetcode.py` | signing in, `run -l`, `submit`, `stats` |
| `test_download.py` | `download`, also on a bad connection, and opening questions without internet |
| `test_cases.py` | `run -c`: its judge with every kind of answer and crash, and the saved cases of all 250 questions |
| `test_attempts.py` | what `attempts.md` looks like |
| `test_debugger.py` | the keys and the screen of `debug` |
| `test_recorder.py` | what `debug` records: one test for each file in `programs/` |
| `test_your_code.py` | `compile` and `run` say the same as `javac` and `java`, on a copy of `src/` |
| `test_live.py` | the real LeetCode still answers like the fake one. Only with `--live` |

| The rest | |
|---|---|
| `harness.py` | what tests are written with: a project, a terminal, LeetCode |
| `example.py` | the small project that every test gets a copy of |
| `fake_leetcode.py` | answers in LeetCode's place |
| `Replay.java` | plays back the saved answers, to test the judge on every question without solving any |
| `programs/` | small Java programs for the recorder, with what it should show on top |

## When you change tools/

1. Write down what should happen as a test, and see it fail.
2. Make it work. `check <word>` runs only the tests you need, in seconds.
3. Run all of them before you call it done.

A test is what you type and what you should see:

```python
class Terminal(TestCase):
    def test_compile_needs_no_name(self):
        self.command("solve two sum")        # at the prompt
        self.cursor_in("Solution.java")      # wait for nvim
        self.press("C-_")                    # Ctrl+/, which tmux calls C-_
        self.cursor_in("terminal")
        self.type("compile")
        self.see("✓ compiles")               # wait for this on the screen
```

Without a terminal it's one line: `self.says("compile two sum", "✓ compiles", code=0)`. With `online = True` in the class, LeetCode answers too: see `fake_leetcode.py`.

For another time of day: `self.project.set_time("2026-11-13 22:55")`. Commands believe it, nvim and the prompt don't.

Some tests type or write random things. They're the same every time. For others: `SEED=7 tools/test/check anything`.

For the recorder, add a program to `programs/`. `python3 tools/test/test_recorder.py lists/circle` shows everything that is recorded, to copy the right parts from.

## What they can't tell you

- **Whether it's still fast.** On a busy computer such a test would fail for nothing. Time it before and after your change: `Tab` takes about 0.06 s, `compile` 0.45 s and `run` 0.5 s.
- **Whether a real submission works.** It would show on the LeetCode profile, so only the user does that.
- **Whether it works on a Mac.** They run on Linux, and only imitate the two things that are known to differ there: one in `shell.zsh`, and how `submit` asks for a note.
- **Whether every real statement looks right.** `--live` fetches one. If you change how they are converted, look at a few more.

## Rules

- **Nothing of yours is touched.** Every test has its own project and home folder in `/tmp`, which it deletes. Afterwards nothing may still be running, and that is checked too.
- **Never submit.** The fake LeetCode takes submissions. `--live` does a few Runs of Two Sum and can't submit.
- **No spoilers.** Example code compiles and does something else than solve the question.
- **Wait for something, not for some time.** `see` and `cursor_in` go on as soon as it's there. In a picker, `pick("pink")` presses Enter once the arrow is at that row.
- **Only Python's standard library**, like the tools themselves.
