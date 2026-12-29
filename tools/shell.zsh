# For the end of ~/.zshrc:  source ~/learns/the-process/tools/shell.zsh
#
# The same as shell.bash, for zsh, so for a Mac: puts the commands on your PATH, completes names
# with Tab, and lets next, solve, revise and flyto change folders. A command can't do that for the
# shell that started it, so they write the folder down and these functions go there.

_dsa_bin=${${(%):-%x}:A:h}/bin
[[ :$PATH: == *":$_dsa_bin:"* ]] || PATH=$PATH:$_dsa_bin

_dsa_land() {
    emulate -L zsh # whatever your own options are
    local note folder result out back
    note=$(command mktemp) || return
    exec {out}>"$note" {back}<"$note" # twice, because on a Mac /dev/fd/9 has the same position as 9
    command rm -f -- "$note" # it works while it's open, and can't stay behind if you close the window
    DSA_LAND=/dev/fd/$out "$_dsa_bin/$1" "${@:2}"
    result=$?
    IFS= read -r -u $back folder
    exec {out}>&- {back}<&-
    [[ -z $folder || $folder == $PWD ]] || builtin cd -- "$folder" || result=1
    return $result
}

function next   { _dsa_land next "$@" }
function solve  { _dsa_land solve "$@" }
function revise { _dsa_land revise "$@" }
function flyto  { _dsa_land flyto "$@" }

# Tab: every command lists the names it can work with, so run only offers questions with a test.
# Works with spaces (two sum) and with two_sum or two-sum.
_dsa_complete() {
    emulate -L zsh
    local current=$PREFIX before= join=' ' word
    local -a flags names
    for word in "${(@)words[2,CURRENT-1]}"; do
        if [[ $word == -* ]]; then flags+=("$word"); else before+="$word "; fi
    done
    case $current in
        (-*) before= ;;
        (*_*) join=_ ;;
        (*-*) join=- ;;
    esac
    for word in "${(@f)$("$_dsa_bin/$service" --names $flags 2>/dev/null)}"; do
        word=${word// /$join}
        [[ -n $word && ${(L)word} == "${(L)before}${(L)current}"* ]] && names+=("${word[$#before+1,-1]}")
    done
    if (( $#names )); then compadd -Q -U -- "${names[@]}"; else _files; fi
}
(( $+functions[compdef] )) || { autoload -Uz compinit && compinit -i }
compdef _dsa_complete next solve revise compile run debug submit stats flyto
