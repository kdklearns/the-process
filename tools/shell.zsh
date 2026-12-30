# For the end of ~/.zshrc:  source ~/learns/the-process/tools/shell.zsh
#
# The same as shell.bash, for zsh, so for a Mac: puts the commands on your PATH, completes names
# with Tab, shows what's on the clock in your prompt, and lets next, solve, revise and flyto change
# folders. A command can't do that for the shell that started it, so they write the folder down and
# these functions go there.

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
    local -a flags names joined
    for word in "${(@)words[2,CURRENT-1]}"; do
        if [[ $word == -* ]]; then flags+=("$word"); else before+="$word "; fi
    done
    case $current in
        (-*) before= ;;
        (*_*) join=_ ;;
        (*-*) join=- ;;
    esac
    for word in "${(@f)$("$_dsa_bin/$service" --names $flags 2>/dev/null)}"; do
        [[ -n $word && ${(L)word} == "${(L)before}${(L)current}"* ]] && names+=("${word[$#before+1,-1]}")
        word=${word// /$join}
        [[ -n $word && ${(L)word} == "${(L)before}${(L)current}"* ]] && joined+=("${word[$#before+1,-1]}")
    done
    (( $#names )) || names=("${joined[@]}")
    if (( $#names )); then compadd -Q -U -- "${names[@]}"; else _files; fi
}
(( $+functions[compdef] )) || { autoload -Uz compinit && compinit -i }
compdef _dsa_complete next solve revise compile run debug submit stats flyto track show

# What's on the clock comes first in your prompt: ● core-java 45m. It only reads a tiny file, so
# this starts no program and takes no time. In nvim a question's stopwatch is right above it.
zmodload zsh/datetime
_dsa_clock() {
    emulate -L zsh
    local since colour name file state seen before=${_dsa_now-}
    integer minutes
    typeset -g _dsa_now=
    { IFS=$'\t' read -r since colour name file < ~/.config/the-process/clock/now } 2>/dev/null
    since=${since%%[^0-9]*} colour=${colour%%[^0-9;]*} # nothing but numbers, even if the file is damaged
    if [[ -n $file ]]; then
        { read -r _ state seen < $file } 2>/dev/null
        seen=${seen%%[^0-9]*}
        [[ -z ${NVIM-} && $state == running && $(( EPOCHSECONDS - ${seen:-0} )) -lt 60 ]] || since=
    fi
    if [[ -n $since && -n $name ]]; then
        (( minutes = (EPOCHSECONDS - since) / 60 ))
        # In psvar, because your prompt may run what looks like a command in it.
        psvar[9]="$name ${minutes}m"
        (( minutes < 60 )) || psvar[9]="$name $(( minutes / 60 ))h ${(l:2::0:)$(( minutes % 60 ))}m"
        _dsa_now=$'%{\e[38;2;'$colour$'m%}●%{\e[0m%} %9v '
    fi
    PROMPT=$_dsa_now${PROMPT#"$before"}
}
autoload -Uz add-zsh-hook && add-zsh-hook precmd _dsa_clock
