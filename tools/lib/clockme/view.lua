-- Loaded by editor.lua for show: paints the page of a day in the colours of your projects. The
-- file itself has none, because Markdown doesn't.
--
-- data: colours = project -> #a6d189, below = what stands under the page, show = the command, given =
-- the notes that show copied from this page to attempts.md. It wants that back after :w

local api, fn = vim.api, vim.fn
local ns = api.nvim_create_namespace('dsa_page')

-- The nearest of the 256 colours, for a terminal that doesn't know more
local function plain(colour)
  local r, g, b = colour:match('#(%x%x)(%x%x)(%x%x)')
  local function step(part)
    return math.floor(tonumber(part, 16) / 255 * 5 + 0.5)
  end
  return 16 + 36 * step(r) + 6 * step(g) + step(b)
end

-- 1h 15m -> 75
local function minutes_in(text)
  return (tonumber(text:match('(%d+)h')) or 0) * 60 + (tonumber(text:match('(%d+)m')) or 0)
end

return function(data)
  local buf, win = api.nvim_get_current_buf(), api.nvim_get_current_win()
  local groups, picture, times = {}, {}, {} -- the first and last line of the picture, and of the exact times
  local before -- the exact times, as they were painted
  vim.b[buf].dsa_given = vim.b[buf].dsa_given or data.given

  for name, colour in pairs(data.colours) do
    groups[name] = 'DsaProject' .. vim.tbl_count(groups)
    api.nvim_set_hl(0, groups[name], { fg = colour, ctermfg = plain(colour) })
  end
  for option, value in pairs({
    number = false, wrap = true, linebreak = true, conceallevel = 2, foldmethod = 'manual', foldenable = true,
    foldtext = "'… the exact times. To open them: e, on the picture'",
  }) do
    api.nvim_set_option_value(option, value, { win = win, scope = 'local' })
  end

  local function colour(line, from, to, group)
    api.nvim_buf_set_extmark(buf, ns, line - 1, from - 1, { end_col = to, hl_group = group, priority = 200 })
  end

  local function paint_row(number, line, group)
    local from = 1
    while group do
      local first = line:find('[\226]\150', from) -- where a block begins: ▌ ▐ and █ start with these two bytes
      if not first then
        break
      end
      local last = first + 2
      while line:sub(last + 1, last + 2) == '\226\150' do
        last = last + 3
      end
      colour(number, first, last, group)
      from = last + 1
    end
  end

  local function paint_text(number, line)
    package.loaded.dsa_editor.show_brackets(buf, ns, number - 1, line)
    for from, to in line:gmatch('()</?sup>()') do -- 13<sup>th</sup> is for GitHub
      api.nvim_buf_set_extmark(buf, ns, number - 1, from - 1, { end_col = to - 1, conceal = '' })
    end
    local mark, tries = line:find('✓ %d+ tr%a+')
    if mark then
      colour(number, mark, tries, 'DiagnosticOk')
    end
    mark, tries = line:find('✗ %d+ tr%a+')
    if mark then
      colour(number, mark, tries, 'DiagnosticError')
    end
    local from, to, time, limit = line:find('(%d*h? ?%d+m) of (%d+)m')
    if from and line:find('^%a+ · ') then
      colour(number, from, to, minutes_in(time) > tonumber(limit) and 'DiagnosticError' or 'DiagnosticOk')
    end
  end

  local function paint()
    local lines, project = api.nvim_buf_get_lines(buf, 0, -1, false), nil
    api.nvim_buf_clear_namespace(buf, ns, 0, -1)
    picture, times = {}, {}
    for number, line in ipairs(lines) do
      if times[1] and not times[2] then
        times[2] = vim.startswith(line, '-->') and number or nil
      elseif vim.startswith(line, '<!-- clock') then
        times[1] = number
      elseif picture[1] and not picture[2] then
        if vim.startswith(line, '```') then
          picture[2] = number
        else
          local name = line:match('^(%S+)  ')
          if name then
            project = groups[name]
            colour(number, 1, #name, project or 'Normal')
          end
          paint_row(number, line, project)
        end
      elseif not picture[1] and line == '```text' then
        picture[1] = number
      else
        paint_text(number, line)
      end
    end
    if data.below and #lines > 0 then
      local line = math.max(1, (times[1] or #lines + 1) - 2)
      api.nvim_buf_set_extmark(buf, ns, line - 1, 0, {
        virt_lines = { { { '' } }, { { 'Revise next  ', 'Title' }, { data.below, 'Comment' } } },
      })
    end
  end

  local function fold()
    if times[2] and api.nvim_win_is_valid(win) and api.nvim_win_get_buf(win) == buf then
      api.nvim_win_call(win, function()
        vim.cmd('silent! normal! zE')
        vim.cmd(('silent! %d,%dfold'):format(times[1], times[2]))
      end)
    end
  end

  -- What's in there now. After you save, show compares it with what was there before.
  local function read_times()
    return times[2] and api.nvim_buf_get_lines(buf, times[1], times[2] - 1, false) or {}
  end

  local function fresh()
    paint()
    fold()
    before = read_times()
  end

  fresh()
  api.nvim_win_set_cursor(win, { math.min((picture[1] or 0) + 2, api.nvim_buf_line_count(buf)), 0 })

  -- On the picture, e opens the times behind it. Everywhere else it goes to the end of a word.
  vim.keymap.set('n', 'e', function()
    local line = fn.line('.')
    if times[2] and picture[2] and line >= picture[1] and line <= picture[2] then
      return ('<Cmd>%d<CR><Cmd>silent! foldopen<CR><Cmd>echo "Change what is wrong. :w paints the page again"<CR>'):format(times[1] + 1)
    end
    return 'e'
  end, { buffer = buf, expr = true, desc = 'Open the exact times' })

  local group = api.nvim_create_augroup('dsa_page_' .. buf, {})
  api.nvim_create_autocmd({ 'TextChanged', 'InsertLeave' }, { group = group, buffer = buf, callback = paint })
  api.nvim_create_autocmd({ 'BufReadPost', 'FileChangedShellPost' }, { group = group, buffer = buf, callback = vim.schedule_wrap(fresh) })
  api.nvim_create_autocmd('BufWritePost', {
    group = group,
    buffer = buf,
    callback = function()
      paint()
      local now = read_times()
      local sent = vim.list_extend(vim.list_slice(before), { vim.b[buf].dsa_given })
      local done = vim.system({ data.show, '--repaint', api.nvim_buf_get_name(buf) }, { text = true, stdin = sent }):wait(20000)
      if done.code == 0 then
        before, vim.b[buf].dsa_given = now, vim.trim(done.stdout)
      else
        vim.schedule(function()
          api.nvim_echo({ { vim.trim(done.stderr ~= '' and done.stderr or 'show took too long, so the page is as you wrote it') } }, true, { err = true })
        end)
      end
      vim.cmd('silent! checktime')
    end,
  })
end
