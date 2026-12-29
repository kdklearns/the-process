# Manual

**The folder you're in is the question you're on.** `next`, `solve`, `revise` and `flyto` take you to a question's folder. There, no other command needs a name.

| Command | Use it to |
|---|---|
| `next` | start the next question |
| `solve` | open any question: statement on the left, your code on the right |
| `revise` | solve an old one again, from a blank file |
| `compile` | check that your code compiles |
| `run` | run it, on your own test, LeetCode's examples or the saved cases |
| `debug` | walk through a run line by line, with lists and trees drawn |
| `submit` | submit it to LeetCode |
| `stats` | see every attempt: how long it took, what went wrong and what fixed it |
| `flyto` | go to a question's folder |
| `download` | save all 250 questions on this computer, once |

Flags mean the same everywhere:

| Flag | Meaning | Works with |
|---|---|---|
| `-t` | the test | `solve`, `compile`, `flyto` |
| `-r` | a revision | `solve`, `compile`, `run`, `debug`, `submit`, `flyto` |
| `-l` | on LeetCode | `run` |
| `-c` | on the saved cases | `run` |
| `-n` | new: create it if it's missing | `solve`, `flyto` |

Every command has a short `-h`, and `Tab` completes names.

## The usual loop

```bash
next          # read it, press Ctrl+T, solve it. Ctrl+/ opens a terminal below your code
compile       # any typos?
run -l        # LeetCode's example cases. Without internet: run -c
submit        # the real thing
stats         # what went wrong, and what fixed it

revise two sum    # weeks later: can you still do it?
```

With a test of your own: `solve -t` starts one, `run` runs it, and `debug` shows what your code does with it.

## Without internet

Run this once on each computer, while it's online. It's the same in bash and zsh:

```bash
~/learns/the-process/tools/bin/download
```

It saves every statement, picture and starter code, about 3 MB. From then on `next`, `solve` and `revise` open any question at once, with or without internet.

**`run -c` checks your code**, on up to 130 cases for each question. They're in the repo, so there's nothing to download.

- **They aren't LeetCode's own**, because those are private. They're small, so code that is too slow can pass. `submit` has the last word.
- **It stops at the first case that goes wrong** and shows it. LeetCode's examples come first, then the smallest cases.
- **Only `run -l` and `submit`** still need internet.
- **The 7 Premium questions** are saved if you're signed in and have Premium. If not, `download` says so.
- **To get everything afresh**, delete `~/.local/share/the-process` and run `download` again.

## Keys in nvim

| Key | What it does |
|---|---|
| `Ctrl+/` | go down to the terminal. It opens if it isn't there |
| `Ctrl+/` again | go back up to your code. The terminal stays open |
| `Ctrl+D` | close the terminal, when you're in it. What's still running goes on: `Ctrl+/` shows it |
| `Ctrl+T` | start or pause the stopwatch |
| `Ctrl+6` | switch between your solution and its test |
| `Ctrl+W`, then `h` or `l` | go to the statement or your code |
| `:qa` | close everything. `:wqa` saves first |

**In the terminal**, just type `compile`, `run` or `submit`. It's already in the question's folder, and going there saves your files.

**To scroll it**, use the trackpad. Press `i` to type again.

**`solve`, `next`, `revise` and `stats`** open in a new tab there. `:tabclose` brings you back.

**To jump to an error**, put `vim.opt.makeprg = "compile %"` in your `init.lua`. Then `:make` goes to the first one, and `:cnext` to the next.

**Pictures** show in Ghostty, also over SSH, but not inside tmux. If one looks out of place, scroll a line.

## Stopwatch

`Ctrl+T` starts it. The time is at the bottom right of your code.

| When you | The stopwatch |
|---|---|
| press `Ctrl+T` again | pauses, or goes on |
| close nvim | pauses. Next time, `Ctrl+T` goes on from there |
| get a `submit` accepted | stops: `✓ 24:10` |
| `revise` | is at 0:00, because every revision has its own time |
| walk away | asks if that time counts, after 20 minutes without a key |
| type `:Time 10` | goes on from 10 minutes, for when you forgot to start it |
| type `:Time 0` | starts over |

**It turns red** after 15 minutes for Easy, 25 for Medium and 40 for Hard. You can change that at the top of `tools/lib/stopwatch.py`.

**It never starts by itself.** On a blank file, `Ctrl+T: start the clock` reminds you.

**Your times** are in `attempts.md`, next to every `run -l`, `run -c` and `submit`. `stats all` shows how long each question took you, and then its revisions: `41:10 → 12:30`.

**In the terminal below**, `Ctrl+T` belongs to the shell. Go up with `Ctrl+/` first.

## Naming a question

```bash
solve two sum                     # the name. two_sum and two-sum work too
solve trapping                    # part of it
solve 42                          # LeetCode's number, or a pasted URL
solve MyHashSet                   # a class
solve reverse linked list/stack   # one of several variants
solve two pointers                # a module: pick from it
solve all                         # pick from everything
```

This works for every command except `next`, which only takes a module.

- **No name** means the question whose folder you're in. Anywhere else, you pick from a list.
- **An exact name wins.** `two sum` is Two Sum, not Two Sum II. `binary search` is the module; the question is `704`.
- **Several matches** open a picker: type to filter, `Enter` to choose, `Esc` to cancel. In `compile` and `run`, `Tab` marks several.
- **No match** stops with a "did you mean", and nothing is created.

## next, solve and revise

All three open the statement on the left and code on the right. When you quit, you're in the question's folder (`cd -` goes back).

| Command | What it does |
|---|---|
| `next` | the first question you haven't started, after the one you began last |
| `next trees` | the same, within a module |
| `solve two sum` | your solution. Starts the question if it's new |
| `solve -t two sum` | its `Test.java` instead, started for you if there is none |
| `solve -r two sum` | one of your revisions |
| `solve trees` | pick from a module. ✓ = started |
| `solve -n linked list cycle/fast` | a new variant, in a folder of its own |
| `solve -n linked list/my question` | a question that isn't in the NeetCode 250 |
| `revise two sum` | a blank file for today |
| `revise` | pick from everything you've started, most neglected first |

- **"Started" means there's code in it.** Until then, `next` brings you back to the same question.
- **Nothing is ever overwritten**, and a new test is saved only when you `:w`.
- **`ListNode`, `TreeNode` and `Node`** are added for you when a question needs them.

Each day you revise gets its own file. In the `revise` folder, `compile`, `run`, `debug` and `submit` use the latest one:

```text
q_04_two_sum/
├── problem.md
├── attempts.md
├── Solution.java
└── revise/
    ├── 2026_12_23_Revision.java
    └── 2027_01_15_Revision.java
```

The class inside is called `_2026_12_23_Revision`. `submit` and `run -l` rename it to `Solution` for LeetCode. If you paste it there yourself, rename it too.

## compile

| Command | What it does |
|---|---|
| `compile two sum` | check your solution |
| `compile -t two sum ii` | check its `Test.java`, and the code that uses |
| `compile -r two sum` | check a revision |

It checks the saved file, so `:w` first. Nothing is run.

## run

| Command | What it does |
|---|---|
| `run two sum ii` | compile and run its `Test.java` |
| `run -l two sum` | run it on LeetCode's example cases, like the Run button there |
| `run -c two sum` | run it on the saved cases, without internet |
| `run -r two sum ii` | one of your revisions, on your `Test.java`. Also with `-l` or `-c` |

**More than one test?** `run -r` uses the question's own `Test.java`, or else the one you edited last. To choose, add the variant: `run -r trapping rain water/extra_space`.

## debug

`debug reorder list` runs the question's `Test.java`, records every line of your solution, and opens the recording: code on the left, variables on the right. `▶` marks the line that runs **next**, and changed values are highlighted. `debug -r reorder list` does the same with one of your revisions.

```text
head     = (1)
current  = (2)
prev     = (1)
tempNext = (3)

2 → 1 → null
^current
    ^head,prev
3 → 4 → 5 → null
^tempNext
```

| Key | Action |
|---|---|
| `n` / `p` | next / previous line, without going into calls |
| `s` / `S` | one step forwards / backwards, into calls too |
| `o` | out of this call |
| `b` | breakpoint on the cursor's line, on or off |
| `c` / `C` | on to the next / previous breakpoint. Without one, `c` goes to the crash or the end |
| `Enter` | to the next time the cursor's line runs |
| `e` | edit the code. `:w` records it again |
| `q` | quit |

`10n` goes 10 lines ahead.

- **Crashed?** `c` takes you to the line that threw, with every variable as it was.
- **Endless loop or recursion?** It stops by itself after 5,000 steps or 1,000 nested calls. `m` records four times as many.
- **Drawn for you:** lists (also doubly linked, joined or circular), trees, tries, graphs, 2-D grids, and `^i` under the array or string that `i` indexes.
- **`↩ maxDepth returned 3`** is what the last call gave back.
- **You can't change values.** It's a recording: edit the code or the test instead.
- **Keep the test small.** Big inputs work, but 100+ nodes take a while to record. You can start stepping before it's done.
- **Memory:** around 100 MB for under a second, while it records.

## submit

`submit two sum` sends your solution, `submit -r two sum` a revision. It counts on your LeetCode profile like any other.

- **Nothing is sent** if the code is blank, doesn't compile, or lacks the class or method LeetCode calls.
- **It sends a cleaned copy:** no `package` line, no imports from this repo, and LeetCode's class name. Error messages show the line numbers of your own file.
- **It's unofficial**, so it can stop working one day. You can always submit on the website: `stats` adds that too.

### Signing in

The first time a command needs your LeetCode account, it asks for your browser's `LEETCODE_SESSION` cookie and shows you where to find it. That's for `run -l`, `submit` and the 7 questions that need Premium.

- **Treat the cookie like a password.** It's saved in `~/.config/the-process/leetcode_session`, outside the repo and readable only by you. It's sent only to leetcode.com.
- **It expires now and then.** You're asked again when it does.
- **To sign out**, delete that file.

## stats

| Command | What it does |
|---|---|
| `stats two sum` | open its `attempts.md`, with changes in red and green |
| `stats sliding window` | pick from a module, latest attempt first. The first line adds them all up |
| `stats all` | the same for everything: your times, tries until accepted, why submissions failed, what's getting rusty |
| `stats all \| less` | print the numbers instead, for another program or an agent |

Every `run -l`, `run -c` and `submit` lands in the question's `attempts.md`: the result, the time on your stopwatch, the case that failed, and for accepted ones how your runtime compares with everyone else's. What you submit on the website is added when you open `stats`.

- **Failed attempts keep their code.** Once you try again, it turns into a diff: `-` is what you had, `+` what you changed it to. The one before an accepted submission is called "What fixed it" and shows the whole solution.
- **Your notes are safe.** Write under an attempt or above the table, and they stay there. Leave the table rows and the `## 3:` headings as they are.
- **It shows your old code**, so don't open it before a revision.

## flyto

| Command | Where you go |
|---|---|
| `flyto two sum` | the question's folder |
| `flyto two pointers` | the module's folder |
| `flyto -t two sum ii` | the folder of its test |
| `flyto -r two sum` | its `revise` folder |
| `flyto -n lru cache` | its folder, started first: statement and starter code |
| `flyto` | back to the question from its tests or revisions, else pick one |

`-n` only accepts questions from the NeetCode 250, so a typo creates nothing. `flyto -t -n` starts a `Test.java` as well.

Start `claude` in there and it still reads the project's `CLAUDE.md`. `claude -c` continues your last chat in that folder.

## When something's off

| What you see | What it means |
|---|---|
| `command not found`, or you don't land in the folder | `shell.bash` or `shell.zsh` isn't loaded, see below |
| `nothing matches '...'` | a typo, or it isn't there: `solve all` shows everything |
| `you haven't started ... yet` | there's no code in it. `solve` starts it |
| `no Test.java for ... yet` | write one with `solve -t`, or use `run -l` |
| `could not get an answer from LeetCode` | no connection, or LeetCode is down. Nothing was changed. See [Without internet](#without-internet) |
| `LeetCode's answer made no sense` | the wifi wants you to sign in first, in a browser |
| `probably its bot check` | LeetCode blocked the terminal, not your code. Submit on the website |
| `LeetCode calls ...` | your method has another name, parameters or return type than on LeetCode |
| `The test expects something this revision does not have` | `Test.java` calls a method LeetCode's version lacks. Add it to the revision, or take it out of the test |
| `the class to test should be called ...` | the class in that revision was renamed. Without the right name, your old solution would be tested |
| `Your solution never ran` in `debug` | `Test.java` doesn't call it yet |
| `OutOfMemoryError` | your code asked for more than 512 MB. Usually an endless loop |
| `10 seconds without a new line` in `debug` | an endless loop in the test, or something very slow |
| `has a table row I can't read` | `attempts.md` was edited or has a merge conflict. Fix that line |
| `E948: Job still running` | something still runs in the terminal: `Ctrl+/` shows it. Stop it, or quit with `:qa!` |
| `cannot find symbol` in `guess_number_higher_or_lower` or `find_in_mountain_array` | normal: they call classes that only exist on LeetCode. `run -c` has them too |

## Setup on a new machine

Needs `nvim` (0.13 or newer for pictures), `fzf`, `python3`, a JDK (21 or newer), `curl` and `magick` for pictures, and `bat` for coloured previews (optional). Then, once, and in a new terminal afterwards:

```bash
echo 'source ~/learns/the-process/tools/shell.bash' >> ~/.bashrc    # Linux, with bash
echo 'source ~/learns/the-process/tools/shell.zsh' >> ~/.zshrc      # a Mac, with zsh
```

It makes the commands work from anywhere, completes names with `Tab`, and lets `next`, `solve`, `revise` and `flyto` change your folder. Then run `download`.

## Under the hood

```text
tools/
├── bin/            the commands. Each only says what is special about it
├── shell.bash      for your ~/.bashrc. shell.zsh is the same for ~/.zshrc
├── test/           test/check tests all of it. Run it after changing something here
└── lib/
    ├── command.py    flags, messages and the picker
    ├── find.py       what a name, number, URL or folder means, for every command
    ├── editor.py     opens nvim. editor.lua does the layout and the terminal
    ├── java.py       compiling and running, also a revision in place of your solution
    ├── stopwatch.py  where your times are kept. stopwatch.lua shows them in nvim
    ├── neetcode/     the list, the saved cases, and fetching statements, pictures and starter code
    ├── leet/         running and submitting on LeetCode, the judge of run -c, and attempts.md
    └── debug/        the recorder and its screen
```

- `neetcode/problems.tsv` is the list, in NeetCode's order. Statements come from `~/.local/share/the-process` if `download` put them there, else from LeetCode's public API. Pictures are converted for the terminal once, and kept in `~/.cache/nvim/problem-images`.
- The stopwatch keeps a tiny file for each solution in `~/.config/the-process/stopwatch`. Only an open nvim counts, so nothing runs in the background.
- `debug` uses the same interface as jdb and IntelliJ. It puts a breakpoint on every line and only reads memory, never calls your code.
- `compile` does only the first of these two steps, into a folder it throws away. `run` does both:

```bash
javac --release 21 -g -d target/dsa -sourcepath src/main/java:src/test/java <path to Test.java>
java -Xmx512m -cp target/dsa <package>.Test
```

`javac` also gets `-J-XX:TieredStopAtLevel=1 -J-XX:+UseSerialGC`, which makes it start faster and use less memory. Both get `-XX:-UsePerfData`, so Java can't print a warning of its own between your output.
