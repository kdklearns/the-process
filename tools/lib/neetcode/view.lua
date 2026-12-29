-- Loaded by editor.lua: tidies the problem.md window, draws its pictures, and puts
-- the cursor inside the solution.
--
-- Pictures use vim.ui.img, which is built into Neovim 0.13 and speaks the kitty
-- graphics protocol (Ghostty, kitty, WezTerm). It wants PNG bytes and a screen
-- position, so this file downloads, converts, and follows the text as it moves.

local api, fn = vim.api, vim.fn
local ns = api.nvim_create_namespace('problem_images')
local cache = fn.stdpath('cache') .. '/problem-images'
local saved = vim.env.HOME .. '/.local/share/the-process/pictures/' -- of download, see leetcode.py
local cell_w = tonumber(vim.env.CELL_WIDTH) or 10
local cell_h = tonumber(vim.env.CELL_HEIGHT) or 20

local win, buf
for _, w in ipairs(api.nvim_tabpage_list_wins(0)) do
  if api.nvim_buf_get_name(api.nvim_win_get_buf(w)):match('problem%.md$') then
    win, buf = w, api.nvim_win_get_buf(w)
  end
end
if not win then
  return
end

for option, value in pairs({ number = false, wrap = true, linebreak = true, conceallevel = 2 }) do
  api.nvim_set_option_value(option, value, { win = win, scope = 'local' })
end

-- Start in the solution, on the first empty line inside a method.
vim.cmd('wincmd l')
if api.nvim_get_current_win() ~= win then
  fn.search([[^\s\+$]], 'cw')
  vim.cmd('normal! $')
end

local images = {} -- { mark, data, width, height (pixels), cols, rows, id }

-- Reserve empty lines under the link, as tall as the picture will be.
local function reserve(image)
  local room = api.nvim_win_get_width(win) - 4
  local tallest = math.max(6, math.floor(api.nvim_win_get_height(win) * 0.6))
  local scale = math.min(1, room * cell_w / image.width, tallest * cell_h / image.height)
  image.cols = math.max(1, math.floor(image.width * scale / cell_w))
  image.rows = math.max(1, math.ceil(image.height * scale / cell_h))

  local blank = {}
  for i = 1, image.rows + 1 do
    blank[i] = { { '' } }
  end
  local line = api.nvim_buf_get_extmark_by_id(buf, ns, image.mark, {})[1]
  api.nvim_buf_set_extmark(buf, ns, line, 0, { id = image.mark, virt_lines = blank })
end

local function hide(image)
  if image.id then
    vim.ui.img.del(image.id)
    image.id = nil
  end
end

-- Put each picture on its reserved lines, or hide it when they aren't all visible.
local function draw()
  local visible = api.nvim_win_is_valid(win)
    and api.nvim_win_get_buf(win) == buf
    and api.nvim_win_get_tabpage(win) == api.nvim_get_current_tabpage()
  if visible then
    vim.cmd.redraw()
  end
  for _, image in ipairs(images) do
    local opts
    if visible then
      local line = api.nvim_buf_get_extmark_by_id(buf, ns, image.mark, {})[1]
      local text = api.nvim_buf_get_lines(buf, line, line + 1, false)[1] or ''
      local pos = fn.screenpos(win, line + 1, math.max(1, #text))
      local info = fn.getwininfo(win)[1]
      if pos.row > 0 and pos.row + image.rows <= info.winrow + info.height - 1 then
        opts = {
          row = pos.row + 1,
          col = info.wincol + info.textoff + 1,
          width = image.cols,
          height = image.rows,
        }
      end
    end
    if not opts then
      hide(image)
    elseif image.id then
      vim.ui.img.set(image.id, opts)
    else
      image.id = vim.ui.img.set(image.data, opts)
    end
  end
end

local pending = false
local function draw_soon()
  if not pending then
    pending = true
    vim.schedule(function()
      pending = false
      draw()
    end)
  end
end

-- Get it from what download has saved, or else from the internet. Convert it to PNG once, and
-- keep that in ~/.cache/nvim/problem-images.
-- White background: many diagrams are black lines on transparency.
local function with_png(url, done)
  local png = ('%s/%s.png'):format(cache, fn.sha256(url))
  if vim.uv.fs_stat(png) then
    return done(png)
  end
  fn.mkdir(cache, 'p')
  local part = ('%s.%d'):format(png, fn.getpid())
  local get = { 'curl', '-fsSL', '--max-time', '20', '-o', part, '--', url }
  if vim.uv.fs_stat(saved .. fn.sha256(url)) then
    get = { 'cp', saved .. fn.sha256(url), part }
  end
  local convert = {
    'magick', part .. '[0]', '-background', 'white', '-alpha', 'remove',
    '-resize', '1200x1200>', 'png:' .. part .. '.png',
  }
  vim.system(get, {}, vim.schedule_wrap(function(got)
    if got.code ~= 0 then
      return done(nil)
    end
    vim.system(convert, {}, vim.schedule_wrap(function(made)
      os.remove(part)
      done(made.code == 0 and os.rename(part .. '.png', png) and png or nil)
    end))
  end))
end

local function note(line, text)
  api.nvim_buf_set_extmark(buf, ns, line, 0, { virt_lines = { { { text, 'Comment' } } } })
end

local function show_images()
  local links = {}
  for i, line in ipairs(api.nvim_buf_get_lines(buf, 0, -1, false)) do
    local url = line:match('!%[.-%]%((https?://[^%s)]+)%)')
    if url then
      links[#links + 1] = { line = i - 1, url = url }
    end
  end
  if #links == 0 then
    return
  end

  -- _supported asks the terminal itself, so it also gives the right answer over SSH.
  local ok, supported = pcall(function()
    return vim.ui.img._supported()
  end)
  if not (ok and supported) then
    for _, link in ipairs(links) do
      note(link.line, '(this terminal cannot draw pictures: use Ghostty, outside tmux)')
    end
    return
  end

  for _, link in ipairs(links) do
    local mark = api.nvim_buf_set_extmark(buf, ns, link.line, 0, {})
    with_png(link.url, function(png)
      if not png then
        return note(link.line, '(could not load this picture)')
      end
      local data = fn.readblob(png)
      local w1, w2, w3, w4, h1, h2, h3, h4 = data:byte(17, 24) -- PNG header: width, height
      local image = {
        mark = mark,
        data = data,
        width = ((w1 * 256 + w2) * 256 + w3) * 256 + w4,
        height = ((h1 * 256 + h2) * 256 + h3) * 256 + h4,
      }
      images[#images + 1] = image
      reserve(image)
      draw_soon()
    end)
  end

  local group = api.nvim_create_augroup('problem_images_' .. buf, {})
  api.nvim_create_autocmd(
    { 'WinScrolled', 'WinClosed', 'WinEnter', 'BufWinEnter', 'TabEnter', 'TextChanged', 'InsertLeave' },
    { group = group, callback = draw_soon }
  )
  api.nvim_create_autocmd({ 'VimResized', 'WinResized' }, {
    group = group,
    callback = function()
      if api.nvim_win_is_valid(win) then
        vim.iter(images):each(reserve)
      end
      draw_soon()
    end,
  })
end

if vim.v.vim_did_enter == 1 then
  show_images()
else
  api.nvim_create_autocmd('VimEnter', { once = true, callback = vim.schedule_wrap(show_images) })
end
