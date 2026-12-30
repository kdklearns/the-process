"""What every command shares: its options, its messages and the picker."""

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SETTINGS = Path.home() / ".config/the-process"  # your login and the stopwatch, never in the repo
SAVED = Path.home() / ".local/share/the-process"  # all statements and pictures, thanks to download
NAME = Path(sys.argv[0]).stem  # solve, run, ...

PREVIEW = "bat --color=always --style=numbers -- {2} 2>/dev/null || cat -- {2} 2>/dev/null || echo '(not started yet)'"


def die(message):
    sys.exit(f"{NAME}: {message}")


def say(message):
    """For you to read, not for a program the output is piped into"""
    print(message, file=sys.stderr, flush=True)


def arguments(usage, allowed="", names=None):
    """({"-r", "-l"}, ["two", "sum"]) for: run -rl two sum

    names(flags) lists what Tab can complete, see shell.bash."""
    flags, words, completing = set(), [], False
    for arg in sys.argv[1:]:
        if arg in ("-h", "--help"):
            print(usage.strip())
            sys.exit()
        if arg == "--names" and names:
            completing = True
        elif not arg.startswith("-"):
            words.append(arg)
        elif set(arg[1:]) <= set(allowed):
            flags.update("-" + letter for letter in arg[1:])
        elif not completing:
            die(f"there is no {arg} (try {NAME} -h)")
    if completing:
        print("\n".join([*("-" + letter for letter in allowed), *names(flags)]))
        sys.exit()
    return flags, words


def pick(header, rows, several=False, start=0, below=False, colours=False):
    """Choose from [(text, file to preview)] with fzf. Returns the chosen indexes.
    Without a terminal it can't ask, so it lists them and stops."""
    if not (sys.stderr.isatty() and shutil.which("fzf") and has_terminal()):
        say(f"{NAME}: {header}")
        say("\n".join(re.sub(r"\033\[[\d;]*m", "", f"  {text}") for text, _ in rows))
        sys.exit(1)
    preview = [f"--preview={PREVIEW}", f"--preview-window={'down,65%' if below else 'right,55%,<100(down,50%)'}"]
    # Typing selects the best match. Without --sync, load could still move that if you type quickly.
    fzf = subprocess.run(
        ["fzf", "--sync", "--layout=reverse", "--height=80%", f"--header={header}", "--delimiter=\t", "--with-nth=3",
         f"--bind=load:pos({start + 1}),change:first", *(preview if any(file for _, file in rows) else []),
         *(["--multi"] if several else []), *(["--ansi"] if colours else [])],
        input="\n".join(f"{i}\t{file or ''}\t{text}" for i, (text, file) in enumerate(rows)),
        stdout=subprocess.PIPE, text=True)
    if fzf.returncode:  # Esc
        sys.exit(1)
    return [int(line.split("\t")[0]) for line in fzf.stdout.splitlines()]


def has_terminal():
    try:
        open("/dev/tty").close()
        return True
    except OSError:
        return False


def run(main):
    try:
        main()
        sys.stdout.flush()
    except KeyboardInterrupt:
        sys.exit(130)
    except BrokenPipeError:  # show week | head
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        sys.exit(1)
    except OSError as error:  # the disk is full, or a file isn't yours to change
        die(f"{error.strerror or error}" + (f": {error.filename}" if error.filename else ""))
