# nvim cheat sheet (brb crying)

### To copy a line to another line as well
The format is `[from]t[to]` where `t` is short for `:copy`

| Command   | What it Does                     |
| --------- | -------------------------------- |
| :12t30    | Copy line 12 to line 30          |
| :t30      | Copy current line to line 30     |
| :12t.     | Copy line 12 to below the cursor |


### To cut some lines and move them elsewhere
The format changes to `<start>,<end>m<line-number>` add a ` | <line>d` to delete a certain line post the move </br>
Example `13,17m8 | 8d` in a way overwrites the content straight into line 8

### To replace all occurences of a word in a file
`:%s/\<old\>/new/g` (yeeet) </br>
`%` means the whole file, `g` means every match on a line, and `\< \>` match whole words only

*Faster variations (w/o typing the word)*
1. Place your cursor on the word you want to replace
2. Highlight all occurences by pressing `*`

- Run `:%s//new/g` The empty pattern resuses that search (huh?)
- `:%s//new/gc` asks before replacing each one (`y` yes, `n` no, `a` all of the rest, `q` quit, lol)
- `:8,20s//new/g` replaces only changes line 8 to 20, which is good for re-naming a variable in a scope

If shit hits the fan, `u` undoes the whole `:s` replacement



### Cool Tricks
- `di{` deletes everything inside the braces, so it empties a method or loop body. 
- `ci{` clears everything what's inside the braces and puts you in INSERT mode
- `yi{` yanks the whole body, and `ya{` includes the braces too!
- `yy` yanks the complete line where the cursor is currently at
