-- The stopwatch: Ctrl+T starts and pauses it, and the time is at the bottom right of
-- your code.
--
-- Every solution has its own time, in a small file. stopwatch.py says what's in it.
-- That's how submit can read and stop it, and why it's still there tomorrow.

local M = {}
package.loaded.dsa_stopwatch = M

local api, fn, uv = vim.api, vim.fn, vim.uv
local SAVE = 30 -- seconds between writing the time down
local AWAY = 20 * 60 -- seconds without a key until it asks if they count
local STILL_RUNNING = 60 -- as in stopwatch.py
local SHOWN = '%{%v:lua.package.loaded.dsa_stopwatch.text()%}' -- in the status line
local HINT = '  Ctrl+T: start the clock '
local ANSWERS = { y = true, Y = true, n = false, N = false, ['<Esc>'] = false }

-- file -> { file =, limit =, blank =, state = running, paused or accepted,
--           seconds = until since, if it's running, saved = when, text = what's in the file }
local clocks = {}
local tabs = {} -- tab page -> its clock
local running -- the clock that runs. You can only solve one thing at a time
local last_key = 0 -- when you hit it. After a long break it stays that, until you say if the break counts
local question -- the box that asks if a break counts: { buf =, win =, ready = from when it takes an answer }
local timer = assert(uv.new_timer())
local listener = api.nvim_create_namespace('dsa_stopwatch')
local stopped

local function now()
  local seconds, micro = uv.gettimeofday()
  return seconds + micro / 1e6
end

local function away()
  return running and now() - last_key >= AWAY
end

-- What's on the clock, or was at some moment
local function total(clock, at)
  return clock.seconds + (clock.state == 'running' and (at or now()) - clock.since or 0)
end

-- At "Press ENTER" and the like. nvim shows no new windows until you answer that.
local function at_a_prompt()
  return api.nvim_get_mode().mode:sub(1, 1) == 'r'
end

local function fail(text)
  api.nvim_echo({ { text } }, true, { err = true })
end

-- --- the file ----------------------------------------------------------------

local function contents(file)
  local opened = io.open(file)
  local text = opened and opened:read('a')
  if opened then
    opened:close()
  end
  return text or nil
end

-- The seconds, the state and, if it's running, when that was. nil if it's damaged
local function parse(text)
  local seconds, state, at = (text or '0.0 paused\n'):match('^(%d+%.%d) (%l+) ?(%d*%.?%d*)\n$')
  if (state == 'paused' or state == 'accepted') and at == '' or state == 'running' and tonumber(at) then
    return tonumber(seconds), state, tonumber(at)
  end
end

-- Write the time down, without a break that may not count. If that doesn't work, it says
-- why, stops and returns false.
local function save(clock)
  local at = away() and last_key or now()
  clock.saved = at
  clock.text = ('%.1f %s'):format(total(clock, at), clock.state)
    .. (clock.state == 'running' and (' %.1f\n'):format(at) or '\n')
  local ok, problem = pcall(function()
    fn.mkdir(vim.fs.dirname(clock.file), 'p', tonumber('700', 8))
    local draft = clock.file .. '.new' -- submit could be reading it, so never half a file
    local opened = assert(io.open(draft, 'w'))
    assert(opened:write(clock.text))
    assert(opened:close())
    assert(os.rename(draft, clock.file))
  end)
  if not ok then
    fail('The stopwatch can\'t save your time:' .. problem:match('[^:]*$'))
    if clock == running then
      stopped(total(clock, at), 'paused')
    end
  end
  return ok
end

-- --- on the screen -----------------------------------------------------------

local function spoken(seconds)
  local hours, minutes = math.floor(seconds / 3600), math.floor(seconds / 60)
  if hours > 0 then
    return ('%d:%02d:%02d'):format(hours, minutes % 60, seconds % 60)
  end
  return ('%d:%02d'):format(minutes, seconds % 60)
end

local function is_statement(buf)
  return vim.fs.basename(api.nvim_buf_get_name(buf)) == 'problem.md'
end

-- For the status line. While nvim draws one, its window is the current one.
function M.text()
  local clock = tabs[api.nvim_get_current_tabpage()]
  if not clock or vim.bo.buftype ~= '' or is_statement(0) then
    return ''
  end
  local seconds = total(clock)
  if clock.state ~= 'running' and seconds == 0 then
    local room = api.nvim_win_get_width(0) - #fn.expand('%:t') - 19 -- next to the name and the position
    return clock.blank and #HINT <= room and HINT or ''
  end
  local text = ({ running = ' %s ', paused = ' %s paused ', accepted = ' ✓ %s ' })[clock.state]:format(spoken(seconds))
  return ' ' .. (clock.limit and seconds >= clock.limit and '%#DsaLate#' .. text .. '%*' or text)
end

local function draw()
  vim.cmd('redrawstatus!')
end

-- Is your code still open? That window may show something else for a moment.
local function is_open(clock)
  for tab, its in pairs(tabs) do
    for _, win in ipairs(its == clock and api.nvim_tabpage_is_valid(tab) and api.nvim_tabpage_list_wins(tab) or {}) do
      local buf = api.nvim_win_get_buf(win)
      if api.nvim_win_get_config(win).relative == '' and vim.bo[buf].buftype ~= 'terminal' and not is_statement(buf) then
        return true
      end
    end
  end
  return false
end

-- --- after a break -----------------------------------------------------------

local function close_question()
  if question then
    pcall(api.nvim_buf_delete, question.buf, { force = true })
    question = nil
  end
end

local function you_see(win)
  return api.nvim_win_is_valid(win) and api.nvim_win_get_tabpage(win) == api.nvim_get_current_tabpage()
end

-- A box in the middle. The cursor stays where it is, and on_key gets the answer. Keys do
-- nothing else until then, so there must never be a question that you don't see.
local function ask()
  if question and not you_see(question.win) then
    close_question()
  end
  if not question then
    local buf = api.nvim_create_buf(false, true)
    local ok, win = pcall(api.nvim_open_win, buf, false, {
      relative = 'editor', style = 'minimal', border = 'rounded', focusable = false, zindex = 200, width = 40, height = 2,
      row = math.max(0, math.floor(vim.o.lines / 2) - 3), col = math.max(0, math.floor(vim.o.columns / 2) - 21),
    })
    if not ok then -- so don't wait for an answer either. The next tick tries again
      return api.nvim_buf_delete(buf, { force = true })
    end
    question = { buf = buf, win = win, ready = now() + 1 } -- a key you hit just now is no answer
  end
  local minutes = math.floor((now() - last_key) / 60)
  api.nvim_buf_set_lines(question.buf, 0, -1, false, {
    (' You haven\'t typed for %s. '):format(minutes < 120 and minutes .. ' minutes' or math.floor(minutes / 60) .. ' hours'),
    ' Does that time count?   y: yes   n: no ',
  })
  vim.cmd.redraw()
end

local function answer(counts)
  if question and running then
    if not counts then
      running.seconds, running.since = total(running, last_key), now()
    end
    close_question()
    last_key = now()
    save(running)
    vim.cmd.redraw()
    draw()
  end
end

-- Every key, in any mode. typed is empty if a mapping made it.
local function on_key(_, typed)
  if not question then
    if typed ~= '' and not away() then
      last_key = now()
    end
    return nil
  end
  local counts = ANSWERS[fn.keytrans(typed)]
  if counts ~= nil and now() > question.ready then
    vim.schedule(function()
      answer(counts)
    end)
  end
  return '' -- so it does nothing else
end

-- --- starting and stopping ---------------------------------------------------

-- What's left to do when it no longer runs, whoever stopped it
function stopped(seconds, state)
  running.seconds, running.state = seconds, state
  running = nil
  timer:stop()
  vim.on_key(nil, listener)
  close_question()
end

local function pause()
  local clock = running
  stopped(total(clock, away() and last_key), 'paused')
  save(clock)
end

local tick

local function next_tick() -- when the next second is full
  timer:start(1010 - math.floor(total(running) % 1 * 1000), 0, tick)
end

-- Every second, while it runs
local function every_second()
  local clock = running
  if not clock then
    return
  end
  local text = contents(clock.file)
  local seconds, state = parse(text)
  if text and text ~= clock.text and seconds then -- submit stopped it, or it runs in another nvim now
    stopped(seconds, state == 'accepted' and state or 'paused')
  elseif not is_open(clock) then
    pause()
  elseif away() then
    if clock.saved ~= last_key then
      save(clock)
    end
    if running and not at_a_prompt() then
      ask()
    end
  elseif text ~= clock.text or now() - clock.saved >= SAVE then
    save(clock)
  end
  draw()
  if running then
    next_tick()
  end
end
tick = vim.schedule_wrap(every_second)

-- Without seconds it goes on from what's in the file, which submit or another nvim may have changed.
local function start(clock, seconds)
  if not seconds then
    local at
    seconds, _, at = parse(contents(clock.file))
    if not seconds then
      return fail('The time of this solution is damaged. To start over: :Time 0')
    end
    seconds = seconds + (at and now() - at < STILL_RUNNING and now() - at or 0)
  end
  if running then
    pause()
  end
  local before = { clock.seconds, clock.state }
  clock.seconds, clock.state, clock.since = seconds, 'running', now()
  if not save(clock) then
    clock.seconds, clock.state = unpack(before)
    return
  end
  running, last_key = clock, now()
  vim.on_key(on_key, listener)
  next_tick()
end

-- --- what editor.lua calls ---------------------------------------------------

-- The clock of this tab. In a tab without one it's the one that runs, so you can always pause it.
local function this()
  local clock = tabs[api.nvim_get_current_tabpage()] or running
  if not clock then
    fail('The stopwatch needs a question. To open one: solve')
  end
  return clock
end

function M.toggle()
  if vim.bo.buftype == 'help' then
    return api.nvim_feedkeys(vim.keycode('<C-t>'), 'n', false) -- there it goes back after following a link
  end
  local clock = this()
  if clock and clock == running then
    pause()
  elseif clock then
    start(clock)
  end
  draw()
end

-- 10, 12:30 or 1:02:30 -> seconds. nil if it's something else
local function seconds_in(text)
  local hours, minutes, seconds = text:match('^(%d%d?):([0-5]%d):([0-5]%d)$')
  if not hours then
    minutes, seconds = text:match('^(%d%d?%d?):([0-5]%d)$')
  end
  minutes = minutes or text:match('^%d%d?%d?$')
  return minutes and (hours or 0) * 3600 + minutes * 60 + (seconds or 0)
end

-- :Time 10 goes on from 10 minutes, and :Time 0 starts over.
function M.set(text)
  local clock, seconds = this(), seconds_in(vim.trim(text))
  if clock and not seconds then
    fail(':Time needs minutes, like :Time 10 or :Time 12:30. To start over: :Time 0')
  elseif clock and seconds > 0 then
    start(clock, seconds)
  elseif clock then
    if clock == running then
      stopped(0, 'paused')
    end
    clock.seconds, clock.state, clock.blank = 0, 'paused', true
    save(clock)
  end
  draw()
end

-- This tab is for this solution. what: see for_nvim in stopwatch.py
function M.attach(what)
  local clock = clocks[what.file] or { file = what.file }
  clocks[what.file], tabs[api.nvim_get_current_tabpage()] = clock, clock
  clock.limit, clock.blank = what.limit, what.blank
  if clock ~= running then
    local seconds, state = parse(contents(clock.file))
    clock.seconds, clock.state = seconds or 0, state == 'accepted' and state or 'paused'
  end
  -- For all windows, because one of its own would get lost when the window shows another file.
  local line = vim.go.statusline
  if not line:find(SHOWN, 1, true) then
    vim.go.statusline = (vim.startswith(line, '%!') and '%{%' .. line:sub(3) .. '%}' or line) .. SHOWN
  end
end

-- nvim closes, or Ctrl+Z puts it aside
function M.close()
  if running then
    pause()
  end
end

local function set_colour()
  api.nvim_set_hl(0, 'DsaLate', { fg = '#ffffff', bg = '#b3261e', ctermfg = 15, ctermbg = 1, bold = true })
end
set_colour()
api.nvim_create_autocmd('ColorScheme', { callback = set_colour })

return M
