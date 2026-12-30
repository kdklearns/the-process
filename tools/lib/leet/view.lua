-- Loaded by editor.lua for stats: makes attempts.md easy on the eyes. Neovim colours only
-- the + and - of a diff, so colour the whole line, plus ✓ and ✗ in the table. And it hides
-- the brackets around your bursts.

vim.wo.number = false
vim.wo.conceallevel = 2 -- hides the ``` and ** around things

vim.fn.matchadd('DiagnosticOk', '✓ [^|]*')
vim.fn.matchadd('DiagnosticError', '✗ [^|]*')

local buf = vim.api.nvim_get_current_buf()
local ns = vim.api.nvim_create_namespace('attempts')

local function paint()
  vim.api.nvim_buf_clear_namespace(buf, ns, 0, -1)
  local inside = false
  for i, line in ipairs(vim.api.nvim_buf_get_lines(buf, 0, -1, false)) do
    if line:match('^```') then
      inside = line:match('^`+diff$') ~= nil
    elseif inside then
      local group = ({ ['+'] = 'DiffAdd', ['-'] = 'DiffDelete', ['@'] = 'Comment' })[line:sub(1, 1)]
      -- Unchanged code steps back, so the change stands out.
      vim.api.nvim_buf_set_extmark(buf, ns, i - 1, 0, {
        line_hl_group = group,
        end_col = #line,
        hl_group = group or 'Normal',
        priority = 200,
      })
    else
      package.loaded.dsa_editor.show_brackets(buf, ns, i - 1, line)
    end
  end
end

paint()
vim.api.nvim_create_autocmd({ 'TextChanged', 'InsertLeave', 'FileChangedShellPost' }, { buffer = buf, callback = vim.schedule_wrap(paint) })
