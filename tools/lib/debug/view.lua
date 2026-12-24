-- Loaded by `debug`: runs the recorder and walks through what it recorded.
--
-- Every step is one line of the solution, with the panel's text as it was just
-- before that line ran. Nothing is running while you step, which is why going
-- backwards is as easy as going forwards.

local api, fn = vim.api, vim.fn
local root = fn.getcwd()
local test = vim.env.DEBUG_TEST
local revision = vim.env.DEBUG_REVISION or '' -- set by debug -r

local steps, at = {}, 0 -- at = #steps + 1 is the ending
local ending, failure -- how the recording ended, or why there is none
local limit = 5000
local job, run = nil, 0
local editing = false
local locked = {} -- buffers that have the debugger's keys

local marks = api.nvim_create_namespace('debug_marks')
local breaks = api.nvim_create_namespace('debug_breakpoints')
local problems = api.nvim_create_namespace('debug_problems')
local colours = {
  DebugLine = 'Visual', DebugChanged = 'WarningMsg', DebugPointer = 'Special',
  DebugTitle = 'Title', DebugError = 'ErrorMsg', DebugNote = 'Comment',
}
for name, link in pairs(colours) do
  api.nvim_set_hl(0, name, { link = link, default = true })
end

-- --- windows ------------------------------------------------------------------

local code, panel
local panel_buf = api.nvim_create_buf(false, true)
vim.bo[panel_buf].modifiable = false

local function set(win, options)
  for option, value in pairs(options) do
    api.nvim_set_option_value(option, value, { win = win, scope = 'local' })
  end
end

local function use_as_code(win)
  code = win
  set(code, { signcolumn = 'yes:2', scrolloff = 5 })
end

local function open_panel()
  vim.cmd('botright vsplit')
  panel = api.nvim_get_current_win()
  api.nvim_win_set_buf(panel, panel_buf)
  api.nvim_win_set_width(panel, math.max(40, math.floor(vim.o.columns * 0.45)))
  set(panel, {
    number = false, relativenumber = false, signcolumn = 'no', wrap = true, linebreak = true,
    cursorline = false, winfixwidth = true, list = false, spell = false, foldcolumn = '0',
  })
  api.nvim_set_current_win(code)
end

use_as_code(api.nvim_get_current_win())
open_panel()

local function tell(message)
  vim.cmd.redraw() -- first, or a pending redraw wipes the message
  api.nvim_echo({ { message, 'WarningMsg' } }, false, {})
end

local function buffer_of(file)
  local buf = fn.bufadd(root .. '/' .. file)
  if not api.nvim_buf_is_loaded(buf) then
    fn.bufload(buf)
  end
  vim.bo[buf].buflisted = true
  return buf
end

function _G.debug_status()
  if editing then
    return ' editing: save with :w to record it again, or leave with :qa'
  end
  local place = at > #steps and 'end' or tostring(at)
  local count = #steps .. (ending and '' or '…')
  local keys = vim.o.columns < 95 and 'n next p back s into o out b break c cont e edit q quit'
    or 'n next  p back  s into  o out  b break  c continue  e edit  q quit'
  return (' step %s of %s   %s%%<'):format(place, count, keys)
end
vim.o.laststatus = 3
vim.o.statusline = '%!v:lua.debug_status()'

-- --- showing a step -------------------------------------------------------------

local endings = {
  finished = 'Finished.',
  crashed = 'Crashed.',
  limit = 'Stopped after %d steps. An endless loop? Press m to record four times as many.',
  deep = 'Stopped %d calls deep. Is a base case missing? Press m to go four times deeper.',
  stuck = 'Stopped: 10 seconds without a new line of your solution. An endless loop in Test.java?',
}

local function panel_lines(step)
  local lines, colour = {}, {}
  local function add(text, group)
    for _, line in ipairs(vim.split(text, '\n', { plain = true })) do
      lines[#lines + 1] = line
      colour[#lines] = group
    end
  end
  local function section(title, texts)
    if texts and #texts > 0 then
      add('')
      add(title, 'DebugTitle')
      for _, text in ipairs(texts) do
        add('  ' .. text)
      end
    end
  end

  if failure then
    add(failure.title, 'DebugError')
    section('Details', failure.details)
  elseif step then
    if step.error ~= '' then
      add('✗ ' .. step.error, 'DebugError')
      add('')
    end
    if step.note ~= '' then
      add('↩ ' .. step.note, 'DebugNote')
      add('')
    end
    local changed = {}
    for _, i in ipairs(step.changed) do
      changed[i] = true
    end
    for i, text in ipairs(step.text) do
      add(text, changed[i] and 'DebugChanged' or text:match('^%s*%^') and 'DebugPointer'
        or text == 'Calls' and 'DebugTitle' or nil)
    end
    section('Output', step.output)
  elseif ending then
    if #steps == 0 and ending['end'] == 'finished' then
      add('Your solution never ran: ' .. test:match('[^/]+$') .. " doesn't call it.", 'DebugError')
    else
      local text = endings[ending['end']]:format(ending['end'] == 'deep' and limit / 5 or limit)
      add(text, ending['end'] == 'finished' and 'DebugTitle' or 'DebugError')
    end
    if ending.note ~= '' then
      add('')
      add('↩ ' .. ending.note, 'DebugNote')
    end
    section('Output', ending.output)
    section('Errors', ending.errors)
  else
    add('Recording…', 'DebugNote')
  end
  return lines, colour
end

local lock -- defined below

local function show()
  if not (api.nvim_win_is_valid(code) and api.nvim_win_is_valid(panel)) then
    return
  end
  local step = steps[at]
  local lines, colour = panel_lines(step)
  vim.bo[panel_buf].modifiable = true
  api.nvim_buf_set_lines(panel_buf, 0, -1, false, lines)
  vim.bo[panel_buf].modifiable = false
  api.nvim_buf_clear_namespace(panel_buf, marks, 0, -1)
  for i, group in pairs(colour) do
    api.nvim_buf_set_extmark(panel_buf, marks, i - 1, 0, { end_col = #lines[i], hl_group = group })
  end
  api.nvim_win_set_cursor(panel, { 1, 0 })

  for buf in pairs(locked) do
    if api.nvim_buf_is_valid(buf) then
      api.nvim_buf_clear_namespace(buf, marks, 0, -1)
    end
  end
  if step and step.file ~= '' then
    local buf = buffer_of(step.file)
    if api.nvim_win_get_buf(code) ~= buf then
      api.nvim_win_set_buf(code, buf)
    end
    lock(buf)
    local line = math.min(step.line, api.nvim_buf_line_count(buf))
    api.nvim_buf_set_extmark(buf, marks, line - 1, 0, {
      line_hl_group = 'DebugLine',
      sign_text = '▶',
      sign_hl_group = step.error ~= '' and 'DebugError' or 'DebugPointer',
      virt_text = step.error ~= '' and { { '  ✗ ' .. step.error:match('^[^:]*'), 'DebugError' } } or nil,
    })
    api.nvim_win_set_cursor(code, { line, 0 })
  end
  vim.cmd.redrawstatus()
end

-- --- moving -----------------------------------------------------------------------

local function last()
  return ending and #steps + 1 or #steps
end

--- Lines with a breakpoint, per file. Read from the buffers, so they move along
--- with edits.
local function breakpoints()
  local found = {}
  for _, buf in ipairs(api.nvim_list_bufs()) do
    if api.nvim_buf_is_loaded(buf) then
      local file = api.nvim_buf_get_name(buf):sub(#root + 2)
      for _, mark in ipairs(api.nvim_buf_get_extmarks(buf, breaks, 0, -1, {})) do
        found[file .. ':' .. mark[2] + 1] = true
      end
    end
  end
  return found
end

local function key_of(step)
  return ('%s:%d'):format(step.file, step.line)
end

--- Go to the first step from here in a direction that passes the test.
local function go(direction, wanted)
  if #steps == 0 then
    return
  end
  local from = at
  local i = at + direction
  while steps[i] and not wanted(steps[i]) do
    i = i + direction
  end
  at = math.max(1, math.min(i, last()))
  if at == from and direction > 0 then
    tell(ending and "That's the end. p goes back." or 'Still recording, one moment…')
  end
  show()
end

local function depth()
  return steps[at] and steps[at].depth or math.huge
end

local move = {}

function move.next()
  local here, stops = depth(), breakpoints()
  go(1, function(step)
    -- "middle": a call just returned into this line. Only a stop when we were in it.
    return step.depth < here or step.depth == here and not step.middle
      or step.error ~= '' or stops[key_of(step)] and not step.middle
  end)
end

function move.back()
  local here = depth()
  go(-1, function(step)
    return step.depth < here or step.depth == here and not step.middle
  end)
end

function move.into()
  go(1, function()
    return true
  end)
end

function move.back_into()
  go(-1, function()
    return true
  end)
end

function move.out()
  local here, stops = depth(), breakpoints()
  go(1, function(step)
    return step.depth < here or step.error ~= '' or stops[key_of(step)] and not step.middle
  end)
end

function move.continue()
  local stops = breakpoints()
  go(1, function(step)
    return stops[key_of(step)] and not step.middle or step.error ~= ''
  end)
end

function move.back_continue()
  local stops = breakpoints()
  go(-1, function(step)
    return stops[key_of(step)] and not step.middle
  end)
end

--- The next time the line under the cursor runs.
function move.here()
  local file = api.nvim_buf_get_name(api.nvim_win_get_buf(code)):sub(#root + 2)
  local line = api.nvim_win_get_cursor(code)[1]
  for i = at + 1, #steps do
    if steps[i].line == line and steps[i].file == file and not steps[i].middle then
      at = i
      return show()
    end
  end
  tell('Line ' .. line .. " doesn't run again after this step")
end

-- --- the rest of the keys ---------------------------------------------------------

local function toggle_breakpoint()
  local buf = api.nvim_win_get_buf(code)
  local line = api.nvim_win_get_cursor(code)[1]
  local old = api.nvim_buf_get_extmarks(buf, breaks, { line - 1, 0 }, { line - 1, -1 }, {})
  if #old > 0 then
    for _, mark in ipairs(old) do
      api.nvim_buf_del_extmark(buf, breaks, mark[1])
    end
    return
  end
  api.nvim_buf_set_extmark(buf, breaks, line - 1, 0, { sign_text = '●', sign_hl_group = 'DebugError' })
  if ending then
    local key = ('%s:%d'):format(api.nvim_buf_get_name(buf):sub(#root + 2), line)
    for _, step in ipairs(steps) do
      if key_of(step) == key then
        return
      end
    end
    tell('Line ' .. line .. ' never runs in this test')
  end
end

local function unlock()
  for buf in pairs(locked) do
    if api.nvim_buf_is_valid(buf) then
      api.nvim_buf_clear_namespace(buf, marks, 0, -1)
      if buf ~= panel_buf then
        vim.bo[buf].modifiable = true
      end
      for _, map in ipairs(locked[buf]) do
        pcall(vim.keymap.del, 'n', map, { buffer = buf })
      end
    end
  end
  locked = {}
end

local function stop()
  run = run + 1 -- whatever the old recorder still says is ignored
  if job then
    fn.jobstop(job)
    job = nil
  end
end

local function edit()
  if not ending and not failure then
    stop()
  end
  editing = true
  unlock()
  vim.cmd.redrawstatus()
end

local start -- defined below

local function more()
  if limit >= 80000 then
    tell('That is as much as fits in a recording. A smaller test shows more.')
  elseif ending and (ending['end'] == 'limit' or ending['end'] == 'deep') then
    limit = limit * 4
    start(at)
  else
    tell('The whole run is already recorded')
  end
end

local function quit()
  local ok, message = pcall(vim.cmd, 'qa')
  if not ok then
    tell((tostring(message):gsub('^.-(E%d+:)', '%1')))
  end
end

local keys = {
  { 'n', move.next }, { '<F8>', move.next }, { '<Right>', move.next },
  { 'p', move.back }, { '<Left>', move.back },
  { 's', move.into }, { '<F7>', move.into }, { 'S', move.back_into },
  { 'o', move.out }, { '<S-F8>', move.out }, { '<F20>', move.out },
  { 'c', move.continue }, { '<F9>', move.continue }, { 'C', move.back_continue },
  { '<CR>', move.here, once = true }, { 'b', toggle_breakpoint, once = true },
  { 'm', more, once = true }, { 'e', edit, once = true }, { 'q', quit, once = true },
}

function lock(buf)
  if locked[buf] or editing then
    return
  end
  locked[buf] = {}
  vim.bo[buf].modifiable = false
  for _, key in ipairs(keys) do
    local action = key[2]
    vim.keymap.set('n', key[1], function()
      api.nvim_echo({ { '' } }, false, {})
      for _ = 1, key.once and 1 or vim.v.count1 do
        action()
      end
    end, { buffer = buf, nowait = true })
    table.insert(locked[buf], key[1])
  end
end

-- --- recording ----------------------------------------------------------------------

--- Compile errors, next to the lines they are about.
local function show_compile_errors(output)
  local first
  local found = {}
  for _, line in ipairs(output) do
    local file, number, message = line:match('^(%S+%.java):(%d+): error: (.*)')
    if file then
      found[file] = found[file] or {}
      table.insert(found[file], { lnum = tonumber(number) - 1, col = 0, message = message })
      first = first or { file = file, line = tonumber(number) }
    end
  end
  for file, diagnostics in pairs(found) do
    vim.diagnostic.set(problems, buffer_of(file), diagnostics, { virtual_text = true })
  end
  if first then
    local buf = buffer_of(first.file)
    api.nvim_win_set_buf(code, buf)
    api.nvim_win_set_cursor(code, { math.min(first.line, api.nvim_buf_line_count(buf)), 0 })
  end
end

function start(resume)
  stop()
  steps, at, ending, failure = {}, 0, nil, nil
  editing = false
  vim.diagnostic.reset(problems)
  lock(panel_buf)
  lock(api.nvim_win_get_buf(code))
  show()

  local mine, partial, complaints, drawn = run, '', {}, 0
  local function receive(line)
    local ok, step = pcall(vim.json.decode, line)
    if not ok then
      complaints[#complaints + 1] = line
    elseif step['end'] then
      ending = step
    else
      steps[#steps + 1] = step
    end
  end

  job = fn.jobstart({ root .. '/tools/bin/debug', '--record', test, tostring(api.nvim_win_get_width(panel) - 1), tostring(limit), revision }, {
    cwd = root,
    on_stdout = function(_, data)
      if mine ~= run then
        return
      end
      data[1] = partial .. data[1]
      partial = table.remove(data)
      vim.iter(data):each(receive)
      if at == 0 and #steps >= (resume or 1) then
        at = resume or 1
        show()
      elseif vim.uv.now() - drawn > 100 then
        drawn = vim.uv.now()
        vim.cmd.redrawstatus()
      end
    end,
    on_stderr = function(_, data)
      vim.list_extend(complaints, vim.tbl_filter(function(line)
        return line ~= ''
      end, data))
    end,
    on_exit = function(_, status)
      if mine ~= run then
        return
      end
      job = nil
      if status == 3 then
        failure = { title = "This doesn't compile. Fix it and save with :w to try again.", details = complaints }
        edit()
        show_compile_errors(complaints)
      elseif not ending then
        failure = { title = 'The recorder stopped unexpectedly.', details = complaints }
      end
      if at == 0 then
        at = math.min(resume or 1, last())
        show()
      end
      vim.cmd.redrawstatus()
    end,
  })
  if job <= 0 then
    failure = { title = 'Could not start tools/bin/debug', details = {} }
    job = nil
    show()
  end
end

local group = api.nvim_create_augroup('debug_view', {})
api.nvim_create_autocmd('BufWritePost', {
  group = group,
  pattern = root .. '/src/*.java',
  callback = function()
    if editing then
      vim.schedule(start)
    end
  end,
})
api.nvim_create_autocmd('FileChangedShellPost', { -- edited in another terminal
  group = group,
  pattern = root .. '/src/*.java',
  callback = function()
    vim.schedule(start)
  end,
})
api.nvim_create_autocmd('WinClosed', { -- closing either side closes the debugger
  group = group,
  callback = function(event)
    local closed = tonumber(event.match)
    if closed ~= code and closed ~= panel then
      return
    end
    local buf = event.buf
    vim.schedule(function()
      if pcall(vim.cmd, 'qa') then
        return
      end
      -- There are unsaved edits, so put the closed side back.
      if closed == code then
        api.nvim_set_current_win(panel)
        vim.cmd('leftabove vsplit')
        use_as_code(api.nvim_get_current_win())
        api.nvim_win_set_buf(code, buf)
        local old = panel
        panel = nil -- so that closing it doesn't end up here again
        api.nvim_win_close(old, true)
      end
      open_panel()
      show()
      tell('Not saved yet. :w saves and records again, :qa! throws the changes away')
    end)
  end,
})
api.nvim_create_autocmd('VimLeavePre', { group = group, callback = stop })

if vim.v.vim_did_enter == 1 then
  start()
else
  api.nvim_create_autocmd('VimEnter', { once = true, callback = vim.schedule_wrap(function()
    start()
  end) })
end
