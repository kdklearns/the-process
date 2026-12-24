# For ~/.bashrc:  source ~/learns/the-process/tools/shell.bash
#
# Puts the commands on your PATH, completes names with Tab, and lets next, solve,
# revise and flyto change folders. A command can't do that for the shell that
# started it, so they write the folder down and these functions go there.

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
            { if (join != " ") gsub(/ /, join) }
            index(tolower($0), tolower(typed)) == 1 { print substr($0, skip + 1) }')
}
complete -o default -F _dsa_complete next solve revise compile run debug submit stats flyto
