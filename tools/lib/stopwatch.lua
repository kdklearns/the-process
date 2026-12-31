-- The stopwatch: Ctrl+T starts and pauses it, and the time is at the bottom right of
-- your code.
--
-- Every solution has its own time, in a small file. stopwatch.py says what's in it.
-- That's how submit can read and stop it, and why it's still there tomorrow.
--
-- When you worked goes on the clock, which track uses too: see clockme/clock.py.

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
--           seconds = until since, if it's running, saved = when, text = what's in the file,
--           folder = of the clock, name =, label = and colour = there, stamp = when it began there,
--           began = the same as a number, seen = what the clock looked like after that }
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

-- --- the files ---------------------------------------------------------------

local function contents(file)
  local opened = io.open(file)
  local text = opened and opened:read('a')
  if opened then
    opened:close()
  end
  return text or nil
end

-- Whole or not at all, because others could be reading it
local function replace(file, text)
  fn.mkdir(vim.fs.dirname(file), 'p', tonumber('700', 8))
  local draft = file .. '.new'
  local opened = assert(io.open(draft, 'w'))
  assert(opened:write(text))
  assert(opened:close())
  assert(os.rename(draft, file))
end

-- The seconds, the state and, if it's running, when that was. nil if it's damaged
local function parse(text)
  local seconds, state, at = (text or '0.0 paused\n'):match('^(%d+%.%d) (%l+) ?(%d*%.?%d*)\n$')
  if (state == 'paused' or state == 'accepted') and at == '' or state == 'running' and tonumber(at) then
    return tonumber(seconds), state, tonumber(at)
  end
end

-- --- the clock that track uses too -------------------------------------------
--
-- A file per month, and lines are only ever added. So nothing gets lost, whoever writes at the
-- same time. What began last is on the clock, until a stop with the moment it began.

-- The names of the newest two files, oldest first
local function months(folder)
  local names = {}
  for name in vim.fs.dir(folder) do
    if name:match('^%d%d%d%d%-%d%d$') then
      names[#names + 1] = name
    end
  end
  table.sort(names)
  return vim.list_slice(names, math.max(1, #names - 1))
end

-- Differs as soon as somebody has written something. Until then there's nothing to read.
local function signature(folder)
  return vim.iter(months(folder)):map(function(name)
    return name .. ' ' .. (uv.fs_stat(folder .. '/' .. name) or { size = 0 }).size
  end):join(' ')
end

-- Everything that was on it, oldest first: { at =, stamp =, verb =, what =, over = when it ended, if it did,
-- dropped = you took it off a page }, from when on it was free before the last one began, and our own one
local function look(clock)
  local all, by_stamp = {}, {}
  for _, name in ipairs(months(clock.folder)) do
    for line in (contents(clock.folder .. '/' .. name) or ''):gmatch('[^\n]+') do
      local stamp, verb, what = line:match('^(%d+%.%d%d%d)\t(%l+)\t(.+)$')
      local at, burst = tonumber(stamp), by_stamp[what]
      if verb == 'solve' or verb == 'track' then
        by_stamp[stamp] = { at = at, stamp = stamp, verb = verb, what = what }
        all[#all + 1] = by_stamp[stamp]
      elseif burst and (verb == 'stop' or verb == 'drop') then
        burst.over, burst.dropped = math.min(burst.over or at, at), burst.dropped or verb == 'drop'
      end
    end
  end
  local free, began = 0, all[#all] and all[#all].at
  for i = #all - 1, 1, -1 do -- there's one clock, so nothing goes on after a later one began
    local burst = all[i]
    burst.over = math.min(burst.over or began, began)
    began = math.min(began, burst.at)
    if burst.over > burst.at and not burst.dropped then
      free = math.max(free, burst.over)
    end
  end
  return all, free, by_stamp[clock.stamp]
end

-- Add these lines, all in one go
local function write_down(clock, lines)
  local ok, problem = pcall(function()
    fn.mkdir(clock.folder, 'p', tonumber('700', 8))
    local month, newest = os.date('%Y-%m'), months(clock.folder)
    newest = newest[#newest] or month
    local file = clock.folder .. '/' .. (newest > month and newest or month) -- also if the computer's date goes back
    if (contents(file) or ''):find('[^\n]$') then
      lines = '\n' .. lines -- the last line was cut off, when the disk was full
    end
    local opened = assert(io.open(file, 'a'))
    assert(opened:write(lines))
    assert(opened:close())
  end)
  if not ok then
    fail('The clock can\'t save this:' .. problem:match('[^:]*$'))
  end
  return ok
end

local function stop_line(stamp, at)
  return ('%.3f\tstop\t%s\n'):format(at, stamp)
end

-- If the last one is a question whose nvim was killed, it ended when that was last seen
local function end_what_crashed(clock, last)
  if not last or last.over or last.verb ~= 'solve' then
    return ''
  end
  local file = vim.fs.dirname(clock.file) .. '/' .. last.what:gsub('/', '.')
  local _, state, at = parse(contents(file))
  if state == 'running' and now() - at < STILL_RUNNING then
    return ''
  end
  last.over = math.max(last.at, at or (uv.fs_stat(file) or { mtime = { sec = last.at } }).mtime.sec)
  return stop_line(last.stamp, last.over)
end

-- With :Time you say how long you've been at it, so your day has to say that too. Returns the seconds it has too
-- few, the lines that take off what it has too many, and how many those are. They go off the end, because that's
-- when you forgot to pause it. Other days stay as they are.
local function correct(clock, all, so_far, accepted, seconds)
  local t = os.date('*t')
  local morning = os.time({ year = t.year, month = t.month, day = t.day - (t.hour < clock.night and 1 or 0), hour = clock.night })
  local mine, today, earlier = {}, 0, 0
  for i = #all, 1, -1 do -- the last one first, until that's all the stopwatch has
    local burst = all[i]
    local over = burst.over or now()
    local length = math.min(over - burst.at, so_far)
    if burst.verb == 'solve' and burst.what == clock.name and not burst.dropped and length > 0 then
      so_far = so_far - length
      if over > morning then
        today = today + length
        mine[#mine + 1] = { stamp = burst.stamp, at = burst.at, over = over, length = length }
      else
        earlier = earlier + length
      end
    end
  end
  if accepted and today == 0 then
    earlier = 0 -- you solved it on another day, and now you do it again
  end
  local wanted = seconds > earlier - 60 and math.max(0, seconds - earlier) or math.min(seconds, today)
  local off, lines = today - wanted, ''
  local left = off
  for _, burst in ipairs(mine) do
    if left >= 1 then
      local less = math.min(burst.length, left)
      lines = lines .. stop_line(burst.stamp, math.max(burst.over - less, burst.at))
      left = left - less
    end
  end
  return math.max(0, -off), lines, lines ~= '' and off or 0
end

-- On the clock from that moment on. That ends whatever else is on it. Returns if that could be saved.
local function begin(clock, at, before)
  clock.began, clock.stamp, clock.seen = at, ('%.3f'):format(at), nil
  local ok = write_down(clock, before .. ('%s\tsolve\t%s\n'):format(clock.stamp, clock.name))
  pcall(replace, clock.folder .. '/now', -- for your prompt, see shell.bash
    ('%s\t%s\t%s\t%s\n'):format(clock.stamp, clock.colour, clock.label, clock.file))
  return ok
end

local function finish(clock, at)
  write_down(clock, stop_line(clock.stamp, at))
  if vim.startswith(contents(clock.folder .. '/now') or '', clock.stamp) then
    os.remove(clock.folder .. '/now')
  end
end

-- When something else came on the clock, like with track. nil if we're still on it
local function taken_over(clock)
  local seen = signature(clock.folder)
  if seen ~= clock.seen then
    clock.seen = seen
    local _, _, ours = look(clock)
    return ours and ours.over
  end
end

-- --- the time of a solution --------------------------------------------------

-- Write the time down, without a break that may not count. If that doesn't work, it says
-- why, stops and returns false.
local function save(clock)
  local at = away() and last_key or now()
  clock.saved, clock.earlier = at, clock.text
  clock.text = ('%.1f %s'):format(total(clock, at), clock.state)
    .. (clock.state == 'running' and (' %.1f\n'):format(at) or '\n')
  local ok, problem = pcall(replace, clock.file, clock.text)
  if not ok then
    fail('The stopwatch can\'t save your time:' .. problem:match('[^:]*$'))
    if clock == running then
      stopped(total(clock, at), 'paused')
      if clock.stamp then
        finish(clock, at)
      end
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
    local clock, at = running, now()
    if not counts then
      clock.seconds, clock.since = total(clock, last_key), at
    end
    close_question()
    if not counts then
      begin(clock, at, stop_line(clock.stamp, math.max(clock.began, last_key)))
    end
    last_key = at
    save(clock)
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
  local clock, at = running, away() and last_key or now()
  stopped(total(clock, at), 'paused')
  save(clock)
  finish(clock, at)
end

local tick

local function next_tick() -- when the next second is full
  timer:start(1010 - math.floor(total(running) % 1 * 1000), 0, tick)
end

-- Every second, while it runs
-- You corrected an earlier burst, and show wrote that into this file. It leaves the moment as this nvim wrote it, now or just before.
local function corrected(clock, text)
  local _, state, at = parse(text)
  local _, _, ours = parse(clock.text)
  local _, _, earlier = parse(clock.earlier)
  return state == 'running' and text ~= clock.text and (at == ours or at == earlier)
end

local function every_second()
  local clock = running
  if not clock then
    return
  end
  local text = contents(clock.file)
  local seconds, state, at = parse(text)
  if corrected(clock, text) then
    clock.seconds = clock.seconds + seconds - total(clock, at)
    if not save(clock) then
      return draw()
    end
    text = clock.text
  end
  local ended = taken_over(clock)
  if text and text ~= clock.text and seconds then -- submit stopped it, or it runs in another nvim now
    stopped(seconds, state == 'accepted' and state or 'paused')
  elseif ended then
    stopped(math.max(0, total(clock, ended)), 'paused')
    save(clock)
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

-- As on a page: 45m, or 1h 05m
local function in_minutes(seconds)
  local minutes = math.floor((seconds + 30) / 60)
  return minutes < 60 and minutes .. 'm' or ('%dh %02dm'):format(math.floor(minutes / 60), minutes % 60)
end

-- What track had on the clock is no longer on it, and what :Time took off. One line, so that nvim doesn't wait for Enter.
local function say_what_changed(last, less)
  local said = {}
  if last and last.verb == 'track' and not last.over then
    said[1] = 'Stopped: ' .. last.what:gsub('\t', ', ')
  end
  if less >= 30 then
    said[#said + 1] = in_minutes(less) .. ' off your day too'
  end
  if said[1] then
    api.nvim_echo({ { fn.strcharpart(table.concat(said, '. '), 0, vim.o.columns - 12), 'Comment' } }, false, {})
  end
end

-- How long you've been at it, and if that was accepted. From the file, which submit or another nvim may have
-- changed. nil if it's damaged
local function so_far(clock)
  local seconds, state, at = parse(contents(clock.file))
  if clock == running then
    seconds = total(clock)
  elseif at and now() - at < STILL_RUNNING then
    seconds = seconds + now() - at
  end
  return seconds, state == 'accepted'
end

-- Goes on from there, or from these seconds, because you typed :Time
local function start(clock, seconds)
  local goes_on = running == clock
  local spent, accepted = so_far(clock)
  if not (seconds or spent) then
    return fail('The time of this solution is damaged. To start over: :Time 0')
  end
  if running and not goes_on then
    pause()
  end
  local all, free = look(clock)
  local last = all[#all]
  local before = end_what_crashed(clock, last) -- first, because it may be this solution
  local sooner, lines, less = 0, '', 0
  if seconds then
    sooner, lines, less = correct(clock, all, spent or 0, accepted, seconds)
  end
  if last and not goes_on and not last.dropped and (last.over or now()) > last.at then
    free = math.max(free, last.over or last.at)
  end
  local at = math.min(now(), math.max(free, (goes_on and lines == '' and clock.began or now()) - sooner))

  local old = { clock.seconds, clock.state }
  clock.seconds, clock.state, clock.since = seconds or spent, 'running', now()
  if not save(clock) then
    clock.seconds, clock.state = unpack(old)
    return
  end
  if (not goes_on or lines ~= '' or at < clock.began) and begin(clock, at, before .. lines) then
    say_what_changed(last, less)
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

-- Is this another go, after real work? Or weren't you at it at all? Then your day shouldn't have that time either.
local function start_over(clock)
  local spent, accepted = so_far(clock)
  local all = look(clock)
  local before = end_what_crashed(clock, all[#all])
  local _, lines, less = correct(clock, all, spent or 0, accepted, 0)
  if clock == running then
    stopped(0, 'paused')
    finish(clock, now())
  elseif before ~= '' then
    write_down(clock, before)
  end
  clock.seconds, clock.state, clock.blank = 0, 'paused', true
  save(clock)
  draw()
  if less >= 30 and fn.confirm(('Your day has %s of this. Do they count?'):format(in_minutes(less)), '&Yes\n&No') == 2 then
    write_down(clock, lines)
  end
end

-- :Time 10 goes on from 10 minutes, and :Time 0 starts over.
function M.set(text)
  local clock, seconds = this(), seconds_in(vim.trim(text))
  if clock and not seconds then
    fail(':Time needs minutes, like :Time 10 or :Time 12:30. To start over: :Time 0')
  elseif clock and seconds > 0 then
    start(clock, seconds)
  elseif clock then
    start_over(clock)
  end
  draw()
end

local function from_its_file(clock)
  local seconds, state = parse(contents(clock.file))
  clock.seconds, clock.state = seconds or 0, state == 'accepted' and state or 'paused'
end

-- Something else may have changed the time: submit, or show because you corrected it. One that runs sees that itself.
function M.look_again()
  for _, clock in pairs(clocks) do
    if clock ~= running then
      from_its_file(clock)
    end
  end
  draw()
end

-- This tab is for this solution. what: see for_nvim in stopwatch.py
function M.attach(what)
  local clock = clocks[what.file] or {}
  clocks[what.file], tabs[api.nvim_get_current_tabpage()] = clock, clock
  clock.limit = nil
  for name, value in pairs(what) do
    clock[name] = value
  end
  if clock ~= running then
    from_its_file(clock)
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
