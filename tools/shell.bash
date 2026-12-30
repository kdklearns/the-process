# For ~/.bashrc:  source ~/learns/the-process/tools/shell.bash
#
# Puts the commands on your PATH, completes names with Tab, shows what's on the clock
# in your prompt, and lets next, solve, revise and flyto change folders. A command can't
# do that for the shell that started it, so they write the folder down and these
# functions go there.

_dsa_bin=$(builtin cd -- "$(dirname -- "${BASH_SOURCE[0]}")/bin" >/dev/null && pwd)
[[ :$PATH: == *":$_dsa_bin:"* ]] || PATH=$PATH:$_dsa_bin

_dsa_land() {
    local note number folder status
    note=$(command mktemp) || return
    exec {number}<>"$note"
    command rm -f -- "$note" # it works while it's open, and can't stay behind if you close the window
    DSA_LAND=/dev/fd/$number "$_dsa_bin/$1" "${@:2}"
    status=$?
    folder=$(</dev/fd/"$number")
    exec {number}<&-
    [[ -z $folder || $folder == "$PWD" ]] || builtin cd -- "$folder" || status=1
    return "$status"
}

next()   { _dsa_land next "$@"; }
solve()  { _dsa_land solve "$@"; }
revise() { _dsa_land revise "$@"; }
flyto()  { _dsa_land flyto "$@"; }

# Tab: every command lists the names it can work with, so run only offers
# questions with a test. Works with spaces (two sum) and with two_sum or two-sum.
_dsa_complete() {
    local current=${COMP_WORDS[COMP_CWORD]} before='' join=' ' word
    local flags=()
    for word in "${COMP_WORDS[@]:1:COMP_CWORD-1}"; do
        if [[ $word == -* ]]; then flags+=("$word"); else before+="$word "; fi
    done
    case $current in
        -*) before='' ;;
        *_*) join=_ ;;
        *-*) join=- ;;
    esac
    mapfile -t COMPREPLY < <("$_dsa_bin/${1##*/}" --names "${flags[@]}" 2>/dev/null |
        awk -v typed="$before$current" -v skip="${#before}" -v join="$join" '
            index(tolower($0), tolower(typed)) == 1 { print substr($0, skip + 1); found = 1; next }
            join != " " { gsub(/ /, join); names[++count] = $0 }
            END { for (i = 1; i <= count && !found; i++)
                if (index(tolower(names[i]), tolower(typed)) == 1) print substr(names[i], skip + 1) }')
}
complete -o default -F _dsa_complete next solve revise compile run debug submit stats flyto track show

# What's on the clock comes first in your prompt: ● core-java 45m. It only reads a tiny file, so
# this starts no program and takes no time. In nvim a question's stopwatch is right above it.
_dsa_clock() {
    local since colour name file state seen minutes
    _dsa_now=
    { IFS=$'\t' read -r since colour name file < ~/.config/the-process/clock/now; } 2>/dev/null || return 0
    since=${since%%[!0-9]*} colour=${colour%%[!0-9;]*} # nothing but numbers, even if the file is damaged
    if [[ -n $file ]]; then
        { read -r _ state seen < "$file"; } 2>/dev/null
        seen=${seen%%[!0-9]*}
        [[ -z ${NVIM-} && $state == running && $((EPOCHSECONDS - ${seen:-0})) -lt 60 ]] || return 0
    fi
    [[ -n $since && -n $name ]] || return 0
    minutes=$(((EPOCHSECONDS - since) / 60))
    if ((minutes >= 60)); then printf -v minutes '%dh %02d' $((minutes / 60)) $((minutes % 60)); fi
    _dsa_now=$'\001\e[38;2;'$colour$'m\002●\001\e[0m\002 '"$name ${minutes}m "
}
if [[ $- == *i* ]]; then # each only once, also when you load your ~/.bashrc again
    [[ ${PROMPT_COMMAND[*]} == *_dsa_clock* ]] || PROMPT_COMMAND=${PROMPT_COMMAND:+$PROMPT_COMMAND$'\n'}_dsa_clock
    [[ $PS1 == *_dsa_now* ]] || PS1='${_dsa_now}'$PS1
fi
