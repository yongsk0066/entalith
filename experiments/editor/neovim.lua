-- Runs in a stock headless Neovim with no user configuration.
local home = assert(vim.env.ENTALITH_TEST_DIR)
vim.opt.rtp:prepend(home .. '/client/editors/neovim')
vim.cmd('filetype on')
vim.cmd('syntax enable')
vim.cmd('runtime plugin/entalith.lua')
local api = require('entalith')
local configured = false
local jobs = {}
local b, client
local function request(method, params)
  local answer, err = client:request_sync('textDocument/' .. method, params, 10000, b)
  assert(answer, vim.inspect(err))
  assert(not answer.err, vim.inspect(answer.err))
  return answer.result ~= vim.NIL and answer.result or nil
end

local function perform(input)
  local op = input.op
  if op == 'version' then
    local v = vim.version()
    return ('%d.%d.%d'):format(v.major, v.minor, v.patch)
  elseif op == 'open' then
    if not configured then
      api.setup({ prepared = vim.fn.readfile(home .. '/prepared')[1] })
      configured = true
    end
    vim.cmd('edit ' .. vim.fn.fnameescape(home .. '/cases/' .. input.name .. '.ent'))
    b = vim.api.nvim_get_current_buf()
    assert(vim.bo.filetype == 'entalith', vim.bo.filetype)
    assert(vim.wait(90000, function()
      client = vim.lsp.get_clients({ name = 'entalith', bufnr = b })[1]
      return client ~= nil and vim.lsp.util.buf_versions[b] ~= nil
    end, 10), 'no LSP attachment')
    return vim.lsp.util.buf_versions[b]
  elseif op == 'stop' or op == 'disconnect' then
    if configured then vim.api.nvim_del_augroup_by_name('Entalith'); configured = false end
    for _, c in ipairs(vim.lsp.get_clients({name = 'entalith'})) do c:stop() end
    vim.wait(6000, function() return #vim.lsp.get_clients({name = 'entalith'}) == 0 end, 20)
    return true
  elseif op == 'syntax' then
    vim.cmd('edit ' .. vim.fn.fnameescape(home .. '/cases/' .. input.name .. '.ent'))
    local out = {}
    for i, line in ipairs(vim.api.nvim_buf_get_lines(0, 0, -1, false)) do
      for col, word in line:gmatch('()([%w_]+)') do
        if word == 'call' or word == 'impossible' or word == 'observes'
            or word == 'symmetric' or word == 'take' or word == 'narrow'
            or vim.tbl_contains(input.tokens or {}, word) then
          table.insert(out, { word, vim.fn.synIDattr(vim.fn.synID(i, col, 1), 'name') })
        end
      end
    end
    return out
  end
  local params = { textDocument = { uri = vim.uri_from_bufnr(b) },
                   position = { line = input.line or 0, character = input.col or 0 } }
  if op == 'change' then
    local text = input.text:gsub('\r\n', '\n'):gsub('\n$', '')
    -- Break undo history between independent simulated user edits.
    vim.cmd('let &undolevels = &undolevels')
    vim.api.nvim_buf_set_lines(b, 0, -1, false, vim.split(text, '\n', { plain = true }))
    return vim.api.nvim_buf_get_changedtick(b)
  elseif op == 'undo' then
    vim.cmd('silent undo')
    return vim.api.nvim_buf_get_changedtick(b)
  elseif op == 'attachment' then
    local copy = vim.api.nvim_get_current_buf()
    assert(copy ~= b and vim.bo[copy].filetype == 'json' and vim.api.nvim_buf_get_name(copy) == '')
    return table.concat(vim.api.nvim_buf_get_lines(copy, 0, -1, true), '\n') .. '\n'
  elseif op == 'text' then
    local sep = vim.bo[b].fileformat == 'dos' and '\r\n' or '\n'
    return table.concat(vim.api.nvim_buf_get_lines(b, 0, -1, false), sep) .. (vim.bo[b].endofline and sep or '')
  elseif op == 'save' then
    vim.cmd('silent write')
    return true
  elseif op == 'close' then
    vim.api.nvim_buf_delete(b, {force = true})
    return not vim.api.nvim_buf_is_loaded(b)
  elseif op == 'stale_clear' then
    local before = vim.diagnostic.get(b)
    client.handlers['textDocument/publishDiagnostics'](nil, {
      uri = params.textDocument.uri, version = vim.lsp.util.buf_versions[b]-1, diagnostics = {},
    }, { client_id = client.id })
    return #before > 0 and vim.deep_equal(before, vim.diagnostic.get(b))
  elseif op == 'diagnostics' then
    return vim.tbl_map(function(d)
      local range = d.user_data.lsp.range
      return {line=d.lnum, col=range.start.character, endcol=range['end'].character,
              text=d.message, phase=d.code}
    end, vim.diagnostic.get(b))
  elseif op == 'hover' then
    local result = request('hover', params)
    return result and result.contents.value or ''
  elseif op == 'definition' then
    local result = request('definition', params)
    return result and {result.range.start.line} or {}
  elseif op == 'symbols' then
    return vim.tbl_map(function(s) return s.name end, request('documentSymbol', params))
  elseif op == 'completion' then
    return vim.tbl_map(function(x) return x.label end, request('completion', params))
  elseif op == 'preview' or op == 'apply' then
    local done = function(err, result)
      jobs[input.id] = err and {error=err.message, code=err.code} or {result=result}
    end
    local ok, msg
    if op == 'preview' then
      ok, msg = pcall(api.preview, b, input.selection, done)
    else
      ok, msg = pcall(api.apply_repair, b, input.offer, input.proposal, done)
    end
    if not ok then jobs[input.id] = {error = tostring(msg)} end
    return true
  elseif op == 'begin' then
    jobs[input.id] = nil
    local ok, msg = pcall(api.review, b, input.mode, input.selection, function(err, result)
      jobs[input.id] = err and {error=err.message, code=err.code} or {report=result.report}
    end)
    if not ok then jobs[input.id] = {error = tostring(msg)} end
    return true
  elseif op == 'cancel' then
    vim.cmd('EntalithCancel')
    return true
  elseif op == 'job' then
    return jobs[input.id] or vim.NIL
  end
  error('unknown request')
end

while true do
  local path = home .. '/command'
  assert(vim.wait(360000, function() return vim.uv.fs_stat(path) ~= nil end, 10), 'test timeout')
  local input = vim.json.decode(table.concat(vim.fn.readfile(path), '\n'))
  vim.fn.delete(path)
  local ok, result = pcall(perform, input)
  local answer = ok and {value = result} or {error = tostring(result)}
  vim.fn.writefile({vim.json.encode(answer)}, home .. '/writing')
  vim.fn.rename(home .. '/writing', home .. '/answer')
  if input.op == 'stop' then break end
end
