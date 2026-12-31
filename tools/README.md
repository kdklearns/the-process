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
| `track` | time anything that isn't a question: a lecture, notes, a side quest |
| `show` | see what you did: a day, a week or a month |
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
show today    # your day, on one page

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
| type `:Time 10` | goes on from 10 minutes, for when you forgot to start or to pause it. Your day then has 10 too |
| type `:Time 0` | starts over, and asks if your day keeps what it has |
| start something with `track` | pauses, because there's one clock |

**It turns red** after 15 minutes for Easy, 25 for Medium and 40 for Hard. You can change that at the top of `tools/lib/stopwatch.py`.

**It never starts by itself.** On a blank file, `Ctrl+T: start the clock` reminds you.

**Your times** are in `attempts.md`, next to every `run -l`, `run -c` and `submit`, with the bursts they came in: `45m 21s [15m, 20m, 10m]`. Is one wrong? Type over it, and your day follows. `stats all` shows how long each question took you, and then its revisions: `41m 10s → 12m 30s`.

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
- **Accepted? It asks for a note**, one line while it's fresh. It goes in `attempts.md` and on the page of the day. `Enter` skips it, and the next accepted one asks again.
- **Submitted that solution again?** It shows the note you have. Change it, or press `Enter` to keep it. A new approach or a revision gets its own.
- **The complexity comes from you.** Write it above the method: `// T.C. O(N), S.C. O(1)`. LeetCode doesn't say it, and in an interview you have to.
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
- **Your notes are safe.** What you write under an attempt is on the page of that day too, see [show](#show). What you write above the table is only here. Leave the table rows and the `## 3:` headings as they are.
- **It shows your old code**, so don't open it before a revision.

## track

One clock for everything that isn't a question. Starting something stops whatever was running, also a question's stopwatch, and `Ctrl+T` stops this.

| Command | What it does |
|---|---|
| `track core-java L28 wildcards` | start it: the project, then what you're doing |
| `track core-java L28 since 14:10` | the same, for when you forgot to start it |
| `track` | stop it. If nothing is running, pick something to go on with |
| `track core-java` | pick from what you did for that project |
| `track all` | pick from everything, also while something is running |

- **A new project** asks for its colour first. `Esc` if it was a typo, and nothing is created. Colours are in `journal/projects.tsv`: change one there, and every page follows.
- **Notes or tools in this repo?** `track the-process drafting notes`
- **Your prompt** starts with what's running: `● core-java 45m`. It changes with every new prompt, so it doesn't tick.
- **Forgot to stop?** After 3 hours, the next `track` or `show` asks when you really stopped.

## show

| Command | What it does |
|---|---|
| `show today` | today's page, to read and to write your notes in |
| `show 14 nov` | another day. Also `yesterday` and `14 nov 26` |
| `show week` | this week, right in the terminal |
| `show november` | pick the whole month, one of its weeks or one of its days |
| `show` | pick from everything, with today on top |

`show` paints a page from what `Ctrl+T`, `track`, `run` and `submit` wrote down while you worked. Run it as often as you like. It also paints the days you forgot.

- **What you write in a page stays there.** `show` only changes its own lines: the total and picture at the top, the line under a heading, and the commits. The last commit is on top, as in `git log`.
- **A note can wait until the evening.** Write it under the question. So can the complexity: type it where it says `T.C. ?`.
- **The page and `attempts.md` say the same.** Change or delete your note, the complexity or your time in one of them, and the other follows. So does the stopwatch. If `show`, `stats` or `solve` opened it, that's right after `:w`. After a plain `nvim attempts.md`, or a change on GitHub, it's at your next `show` or `stats`, whatever you open with that.
- **Would something get lost?** Then you see both, and pick the one you keep.
- **Something came later?** Open that day again, and it's on the page: a complexity, a commit, a submission on the website. What the page already said stays, even if your code has changed since.
- **A time is wrong?** Type over it where you see it: `8m` instead of `23m`, on the page or in `attempts.md`. What's too much comes off your longest burst, because that's where you forgot to pause.
- **Want it to the second?** Press `e` on the picture for the exact times, which GitHub doesn't show. Correct or delete a line, and `:w` does the rest.
- **The time is red** when it's over the limit: `1h 15m of 25m`.
- **`no time`** means that you handed something in without `Ctrl+T`.
- **A day ends at 4 in the morning.** At 00:30, `show today` is still the day you worked on. A commit stays on the day you first made it, also if you amend or rebase it later.
- **All numbers add up.** Every burst is rounded to whole minutes, and every total is their sum, from the day to the month.

```text
journal/
├── log/2026/11/13th_NOV_2026.md              a day
├── report/2026/11/09th_to_15th_NOV_2026.md   a week
├── report/2026/11/NOV_2026.md                a month
└── projects.tsv                              your projects and their colours
```

- **A month's folder has only its own days.** So a week that runs into the next month is in two parts, `28th_to_31st_DEC_2026.md` and `01st_to_03rd_JAN_2027.md`, and the weeks add up to the month. `show week` always shows all seven days.
- **You never have to touch a report.** The next `show` makes it again from the pages of the days.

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
| `has a time I can't use` | a line of the exact times on that page can't be right. It says which and why. Until then, the page stays as it is |
| `The clock can't save this` | `~/.config/the-process/clock` can't be written. The stopwatch itself goes on |
| `E948: Job still running` | something still runs in the terminal: `Ctrl+/` shows it. Stop it, or quit with `:qa!` |
| `cannot find symbol` in `guess_number_higher_or_lower` or `find_in_mountain_array` | normal: they call classes that only exist on LeetCode. `run -c` has them too |

## Setup on a new machine

Needs `nvim` (0.13 or newer for pictures), `fzf`, `python3`, a JDK (21 or newer), `curl` and `magick` for pictures, and `bat` for coloured previews (optional). Then, once, and in a new terminal afterwards:

```bash
echo 'source ~/learns/the-process/tools/shell.bash' >> ~/.bashrc    # Linux, with bash
echo 'source ~/learns/the-process/tools/shell.zsh' >> ~/.zshrc      # a Mac, with zsh
```

It makes the commands work from anywhere, completes names with `Tab`, shows what's on the clock in your prompt, and lets `next`, `solve`, `revise` and `flyto` change your folder. Then run `download`.

### On two computers

Git keeps them the same: your code, `attempts.md` and the pages in `journal/` are all in the repo.

- **Before you start:** `git pull`
- **When you leave:** stop the clock and commit your code. Then run `show today`, commit `journal/` and `git push`. In that order the page has those commits too, and nothing is left that could block your next `git pull`.
- **Your times add up:** they're on the page, and the other computer only adds its own.
- **Only on each computer itself:** your LeetCode login, what `download` saved, and the clock. So delete a wrong time on the computer that clocked it, or it comes back.

Forgot to pull, and git reports a conflict in `journal/`? If it's only in a report, `show today` puts it right. If it's in a page, take the one that you pushed from the other computer, and `show today` adds the times of this one again:

```bash
git checkout origin/main -- journal/log    # only for a page: copy what you wrote in this one's first
show today
git add journal && git rebase --continue    # or git commit, if git status says you're merging
```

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
    ├── clockme/      track and show: the clock, the pages, your notes and times, the reports and their colours
    ├── neetcode/     the list, the saved cases, and fetching statements, pictures and starter code
    ├── leet/         running and submitting on LeetCode, the judge of run -c, and attempts.md
    └── debug/        the recorder and its screen
```

- `neetcode/problems.tsv` is the list, in NeetCode's order. Statements come from `~/.local/share/the-process` if `download` put them there, else from LeetCode's public API. Pictures are converted for the terminal once, and kept in `~/.cache/nvim/problem-images`.
- The stopwatch keeps a tiny file for each solution in `~/.config/the-process/stopwatch`. Only an open nvim counts, so nothing runs in the background.
- The clock is a text file per month in `~/.config/the-process/clock`. Starting and stopping only add a line to it. So nothing runs in the background here either, and a crash can't undo anything. `clockme/clock.py` explains the lines.
- `~/.config/the-process/notes.json` has what your pages and `attempts.md` said the last time, so `show` can tell which one you changed. `clockme/notes.py` and `clockme/times.py` explain it.
- `debug` uses the same interface as jdb and IntelliJ. It puts a breakpoint on every line and only reads memory, never calls your code.
- `compile` does only the first of these two steps, into a folder it throws away. `run` does both:

```bash
javac --release 21 -g -d target/dsa -sourcepath src/main/java:src/test/java <path to Test.java>
java -Xmx512m -cp target/dsa <package>.Test
```

`javac` also gets `-J-XX:TieredStopAtLevel=1 -J-XX:+UseSerialGC`, which makes it start faster and use less memory. Both get `-XX:-UsePerfData`, so Java can't print a warning of its own between your output.
