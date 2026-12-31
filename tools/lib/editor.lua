-- What next, solve, revise and stats open: the statement on the left, your code on
-- the right and, with Ctrl+/, a terminal below them. Ctrl+/ again goes back up to the
-- code, while the terminal stays. Ctrl+D closes it.
--
-- Every tab works in its problem's folder, so `compile`, `run` and `submit` need no
-- name in that terminal. When you quit, shell.bash goes to the folder of the tab you
-- were in.

if package.loaded.dsa_editor then
  return package.loaded.dsa_editor
end
local M = {}
package.loaded.dsa_editor = M

local api, fn = vim.api, vim.fn
local lib = fn.fnamemodify(debug.getinfo(1, 'S').source:sub(2), ':p:h')
local repo = fn.fnamemodify(lib, ':h:h') .. '/'
local folders = {} -- per tab page
local terminals = {} -- per tab page: { buf =, win =, from = the window you came from }
local new_files = {} -- path -> its first text, written only when you save it
local keys = { '<C-/>', '<C-_>' } -- both are Ctrl+/: Ghostty on a Mac sends the second
local stopwatch = dofile(lib .. '/stopwatch.lua')

-- From editor.py and shell.bash, and not for the programs you start in here
local first_panes, landing = vim.env.DSA_PANES, vim.env.DSA_LAND
vim.env.DSA_PANES, vim.env.DSA_LAND, vim.env.DSA_EDITOR = nil, nil, nil

-- At the bottom of the screen, until something else is there
local function hint(text, group)
  vim.schedule(function()
    api.nvim_echo({ { fn.strcharpart(text:match('[^\n]*'), 0, vim.o.columns - 12), group or 'Comment' } }, false, {})
  end)
end

-- --- your notes --------------------------------------------------------------
--
-- What you write about a question is in its attempts.md and on the page of that day. After you save one of
-- them, show does the same to the other. It gets the text as you saw it, and then it knows what you changed.

local seen = {} -- per buffer: its text when you opened or saved it

local function text_of(buf)
  return table.concat(api.nvim_buf_get_lines(buf, 0, -1, false), '\n')
end

local function see(buf)
  local name = api.nvim_buf_get_name(buf)
  if vim.startswith(name, repo .. 'journal/log/') or vim.startswith(name, repo) and vim.endswith(name, '/attempts.md') then
    seen[buf] = text_of(buf)
  end
end

local function saved(buf)
  if not seen[buf] then
    return
  end
  local before, now = {}, {}
  for one, text in pairs(seen) do
    local changed = vim.bo[one].modified
    if changed then -- show writes this file too. If you were still typing in there, nvim wouldn't know which one to keep
      api.nvim_buf_call(one, function()
        vim.cmd('silent! write')
      end)
    end
    if one == buf or changed and not vim.bo[one].modified then
      before[api.nvim_buf_get_name(one)], now[one] = text, text_of(one)
    end
  end
  local show = { fn.fnamemodify(lib, ':h') .. '/bin/show', '--saved' }
  local done = vim.system(show, { text = true, stdin = vim.json.encode(before) }):wait(20000)
  if done.code ~= 0 then
    vim.schedule(function()
      api.nvim_echo({ { vim.trim(done.stderr ~= '' and done.stderr or 'show took too long, so only this file is saved') } }, true, { err = true })
    end)
  else
    seen = vim.tbl_extend('force', seen, now)
    if done.stderr ~= '' then -- it's done, but there's something you should know
      hint(done.stderr, 'WarningMsg')
    end
  end
  vim.cmd('silent! checktime')
  stopwatch.look_again()
end

-- --- the terminal ------------------------------------------------------------

local function windows(tab)
  return api.nvim_tabpage_is_valid(tab) and api.nvim_tabpage_list_wins(tab) or {}
end

local function visible(t)
  return t and t.win and api.nvim_win_is_valid(t.win) and api.nvim_win_get_buf(t.win) == t.buf
end

-- Commands read what's on disk, so save this repo's files before you type one.
local function save()
  for _, buf in ipairs(api.nvim_list_bufs()) do
    if vim.bo[buf].modified and vim.bo[buf].buftype == '' and vim.startswith(api.nvim_buf_get_name(buf), repo) then
      api.nvim_buf_call(buf, function()
        vim.cmd('silent! write')
      end)
      if not vim.bo[buf].modified then
        saved(buf) -- nvim doesn't say so itself, because this runs in an autocmd
      end
    end
  end
end

-- Is something running in it, or is the shell just waiting for you?
local function busy(t)
  local pid = api.nvim_buf_is_valid(t.buf) and vim.b[t.buf].terminal_job_pid
  return pid and #api.nvim_get_proc_children(pid) > 0
end

-- Is it a picker, less or the question for a note? They wait for you as well, so there's nothing to lose.
local function waiting(t)
  local pids = api.nvim_get_proc_children(vim.b[t.buf].terminal_job_pid)
  for _, pid in ipairs(pids) do -- gets longer on the way: compile starts fzf, and git starts less
    local found, name = pcall(fn.readfile, ('/proc/%d/comm'):format(pid))
    if found and vim.list_contains({ 'fzf', 'less', 'note' }, name[1]) then
      return true
    end
    vim.list_extend(pids, api.nvim_get_proc_children(pid))
  end
  return false
end

local function go_to(win)
  if win and api.nvim_win_is_valid(win) then
    api.nvim_set_current_win(win)
  end
end

-- Back to where you were. The terminal stays, so you can still read it.
local function up(t)
  if t.from and api.nvim_win_is_valid(t.from) then
    go_to(t.from)
  else
    vim.cmd.wincmd('k')
  end
end

-- Close this tab, or nvim if there's no other
local function leave()
  local done, problem = pcall(vim.cmd, #api.nvim_list_tabpages() > 1 and 'tabclose' or 'qa')
  if not done then -- something isn't saved
    api.nvim_echo({ { (problem:gsub('^.-(E%d+:)', '%1')) } }, true, { err = true })
  end
end

-- Ctrl+D. The shell only closes at an empty prompt, and once you've scrolled or clicked in
-- there it doesn't even get the key. So this does it, whatever you were doing. What still
-- runs goes on, out of sight: you wouldn't want to miss what LeetCode says.
local function close(t)
  local win = api.nvim_get_current_win()
  local goes_on = busy(t) and not waiting(t)
  if #windows(api.nvim_get_current_tabpage()) > 1 then
    up(t) -- first, so that a Ctrl+/ right after this one works too
  elseif goes_on then -- closing nvim would stop it
    vim.cmd.stopinsert()
    return hint('Still running. :qa stops it')
  else
    leave()
  end
  if goes_on then
    api.nvim_win_hide(win)
    hint('Still running in the terminal. Ctrl+/ shows it')
  elseif api.nvim_buf_is_valid(t.buf) then
    api.nvim_buf_delete(t.buf, { force = true })
  end
end

local function start_shell(t)
  local buf = t.buf
  fn.jobstart({ vim.o.shell }, {
    term = true,
    on_exit = vim.schedule_wrap(function()
      if api.nvim_buf_is_valid(buf) then
        api.nvim_buf_delete(buf, { force = true })
      end
    end),
  })
  for _, key in ipairs(keys) do
    vim.keymap.set({ 't', 'n' }, key, function()
      up(t)
    end, { buffer = buf, desc = 'Back up to the code' })
  end
  vim.keymap.set({ 't', 'n', 'x' }, '<C-d>', function()
    close(t)
  end, { buffer = buf, desc = 'Close the terminal' })
end

-- Its status line says what the keys do from where you are: up in your code, Ctrl+D scrolls.
local BAR = " terminal%=%{win_getid() == g:actual_curwin ? 'Ctrl+/: back to your code   Ctrl+D: close' : 'Ctrl+/: go down to it'} "

local function open_terminal(t)
  local fresh = not (t.buf and api.nvim_buf_is_valid(t.buf))
  if fresh then
    t.buf = api.nvim_create_buf(false, true)
  end
  local height = math.max(10, math.floor(vim.o.lines * 0.35))
  t.win = api.nvim_open_win(t.buf, true, { split = 'below', win = -1, height = height })
  if fresh then
    start_shell(t)
  end
  vim.wo[t.win].statusline = BAR
  vim.wo[t.win].winfixheight = true
end

-- Into the terminal, opening it if it isn't there
local function down()
  local tab = api.nvim_get_current_tabpage()
  local t = terminals[tab] or {}
  terminals[tab] = t
  t.from = api.nvim_get_current_win()
  if visible(t) then
    go_to(t.win)
  else
    open_terminal(t)
  end
  vim.cmd.startinsert()
end

-- --- opening -----------------------------------------------------------------

local function edit(path)
  vim.cmd.edit(fn.fnameescape(path))
end

local function set_up()
  if M.ready then
    return
  end
  M.ready = true
  for _, key in ipairs(keys) do
    vim.keymap.set('n', key, down, { desc = 'Down into the terminal' })
    vim.keymap.set({ 'i', 'x' }, key, '<Esc>' .. key, { remap = true })
  end
  vim.keymap.set({ 'n', 'i', 'x' }, '<C-t>', stopwatch.toggle, { desc = 'Start or pause the stopwatch' })
  api.nvim_create_user_command('Time', function(command)
    stopwatch.set(command.args)
  end, { nargs = '?', desc = 'Set the stopwatch, in minutes' })

  local group = api.nvim_create_augroup('dsa_editor', {})
  local function on(events, callback)
    api.nvim_create_autocmd(events, { group = group, callback = callback })
  end
  -- Being in the terminal means typing in it, however you got there. Not when it's all
  -- that's left: going in saves your files, and closing them shouldn't.
  on('WinEnter', function()
    local tab = api.nvim_get_current_tabpage()
    local t = terminals[tab]
    if visible(t) and api.nvim_get_current_win() == t.win and #windows(tab) > 1 then
      local before = fn.win_getid(fn.winnr('#'))
      t.from = before ~= 0 and before or t.from
      vim.cmd.startinsert()
    end
  end)
  on('TermEnter', save)
  on({ 'TermLeave', 'TermClose', 'TabEnter' }, function() -- changed by a program in there?
    vim.schedule(function()
      vim.cmd('silent! checktime')
      stopwatch.look_again()
    end)
  end)
  on('FocusGained', stopwatch.look_again) -- or in another window
  on({ 'BufReadPost', 'FileChangedShellPost' }, function(event)
    see(event.buf)
  end)
  on('BufWritePost', function(event)
    if event.match == api.nvim_buf_get_name(event.buf) then -- and not :w another-file
      saved(event.buf)
    end
  end)
  on('BufUnload', function(event)
    seen[event.buf] = nil
  end)
  on('BufNewFile', function(event)
    local text = new_files[fn.fnamemodify(event.file, ':p')]
    if text then
      api.nvim_buf_set_lines(event.buf, 0, -1, false, vim.split(vim.trim(text), '\n'))
      vim.bo[event.buf].modified = false
    end
  end)
  on('BufWritePre', function(event)
    if new_files[fn.fnamemodify(event.file, ':p')] then
      fn.mkdir(fn.fnamemodify(event.file, ':p:h'), 'p')
    end
  end)

  -- :wqa refuses to quit while a shell is open, even an idle one. If something is
  -- running in it, nvim asks as usual.
  on('ExitPre', function()
    for _, t in pairs(terminals) do
      if t.buf and api.nvim_buf_is_valid(t.buf) and (not busy(t) or waiting(t)) then
        fn.jobstop(vim.b[t.buf].terminal_job_id)
        fn.jobwait({ vim.b[t.buf].terminal_job_id }, 500)
      end
    end
  end)
  -- Closing the terminal while you're in it brings you back to where you were. nvim
  -- would pick a window itself, also when the shell ends.
  on('WinClosed', function(event)
    for _, t in pairs(terminals) do
      if t.win == tonumber(event.match) and t.win == api.nvim_get_current_win() then
        vim.schedule(function()
          go_to(t.from)
        end)
      end
    end
  end)
  -- An idle terminal on its own is no reason to stay open.
  on('WinClosed', vim.schedule_wrap(function()
    for tab, t in pairs(terminals) do
      if visible(t) and #windows(tab) == 1 and not busy(t) then
        api.nvim_set_current_tabpage(tab)
        leave()
      end
    end
  end))
  on({ 'VimLeavePre', 'VimSuspend' }, stopwatch.close)
  on('VimLeavePre', function()
    local folder = folders[api.nvim_get_current_tabpage()]
    if landing and folder then
      pcall(fn.writefile, { folder }, landing)
    end
  end)
end

-- panes: right and folder, and maybe left, other (a Ctrl-^ away), new, stopwatch, and a view with its data
function M.open(panes)
  set_up()
  if panes.inside then
    vim.schedule(function() -- first let the command that asked finish
      vim.cmd.stopinsert()
      for _, tab in ipairs(api.nvim_list_tabpages()) do
        for _, win in ipairs(windows(tab)) do
          if api.nvim_buf_get_name(api.nvim_win_get_buf(win)) == panes.right then
            return go_to(win) -- it's already open
          end
        end
      end
      vim.cmd.tabnew()
      M.lay_out(panes)
    end)
  else
    M.lay_out(panes)
  end
  return true
end

function M.lay_out(panes)
  for path, text in pairs(panes.new or {}) do
    new_files[path] = text
  end
  folders[api.nvim_get_current_tabpage()] = panes.folder
  vim.cmd.tcd(fn.fnameescape(panes.folder))
  if panes.left then
    edit(panes.left)
    vim.cmd('rightbelow vsplit')
  end
  edit(panes.right)
  if panes.other then
    vim.cmd.balt(fn.fnameescape(panes.other))
  end
  if panes.view then
    local view = dofile(lib .. '/' .. panes.view)
    if view then
      view(panes.data)
    end
  end
  if panes.stopwatch then
    stopwatch.attach(panes.stopwatch)
  end
  hint(panes.say or 'Ctrl+/: terminal' .. (panes.other and '   Ctrl+6: ' .. fn.fnamemodify(panes.other, ':t') or '')
    .. (panes.stopwatch and '   Ctrl+T: stopwatch' or ''), panes.say and 'WarningMsg')
end

-- For the views: nvim hides the brackets of [15m, 20m], because in Markdown that could be a link.
function M.show_brackets(buf, namespace, row, line)
  for from, to in line:gmatch('()%[[^%[%]]*()%]') do
    if line:sub(to + 1, to + 1) ~= '(' then
      for _, at in ipairs({ from, to }) do
        api.nvim_buf_set_extmark(buf, namespace, row, at - 1, { end_col = at, conceal = line:sub(at, at), priority = 200 })
      end
    end
  end
end

function M.start()
  M.open(vim.json.decode(first_panes))
end

-- A program that needs the whole screen, like debug: a tab that closes with it.
function M.full_screen(spec)
  set_up()
  vim.schedule(function()
    local from = api.nvim_get_current_win()
    vim.cmd.tabnew()
    local buf = api.nvim_get_current_buf()
    vim.bo[buf].bufhidden = 'wipe'
    fn.jobstart(spec.command, {
      term = true,
      cwd = spec.folder,
      env = spec.env,
      on_exit = vim.schedule_wrap(function()
        if api.nvim_buf_is_valid(buf) then
          api.nvim_buf_delete(buf, { force = true })
        end
        go_to(from)
        vim.cmd('silent! checktime')
        if vim.bo.buftype == 'terminal' then
          vim.cmd.startinsert()
        end
      end),
    })
    vim.cmd.startinsert()
  end)
  return true
end

return M
