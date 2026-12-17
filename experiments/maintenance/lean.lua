-- Exercise Lean's installed language server through Neovim's standard LSP client.
local uv = vim.uv
local cwd = assert(uv.cwd())
local info = vim.json.decode(table.concat(vim.fn.readfile(cwd .. '/inputs.json'), '\n'))
local b = vim.api.nvim_get_current_buf()
local rows = {}
local function time()
  return uv.hrtime() / 1e6
end

local start = time()
vim.cmd('edit Study.lean')
b = vim.api.nvim_get_current_buf()
vim.bo[b].filetype = 'lean'
local client
local id = assert(vim.lsp.start({
  name = 'lean',
  cmd = { assert(vim.env.LEAN_SYSROOT) .. '/bin/lean', '--server' },
  root_dir = cwd,
  flags = { debounce_text_changes = 0 },
}))
assert(vim.wait(60000, function()
  client = vim.lsp.get_client_by_id(id)
  return client and client.initialized and vim.lsp.util.buf_versions[b] ~= nil
end, 5), 'no Lean language server')

local function check(name, tick)
  local version = vim.lsp.util.buf_versions[b]
  local result, err = client:request_sync('textDocument/waitForDiagnostics', {
    uri = vim.uri_from_bufnr(b), version = version,
  }, 60000, b)
  assert(result and not result.err, vim.inspect(err or (result and result.err)))
  local issues = vim.diagnostic.get(b, { severity = vim.diagnostic.severity.ERROR })
  local elapsed = time() - tick
  rows[name] = { ms = elapsed, version = version, errors = #issues }
  if name == 'changed' then
    assert(#issues > 0, 'unchanged proof passed the new type')
    local first = issues[1]
    assert(first.message:lower():find('type mismatch', 1, true), first.message)
    assert(first.lnum + 1 == vim.api.nvim_buf_line_count(b), first.message)
    rows[name].line = first.lnum + 1
  else
    assert(#issues == 0, vim.inspect(issues))
  end
end

local function replace(text)
  local before = vim.lsp.util.buf_versions[b]
  local lines = vim.split(text:gsub('\n$', ''), '\n', { plain = true })
  vim.api.nvim_buf_set_lines(b, 0, -1, false, lines)
  assert(vim.wait(10000, function() return vim.lsp.util.buf_versions[b] > before end, 5),
         'version did not advance')
end

check('initial', start)
local tick = time()
replace(info.changed)
check('changed', tick)
if info.repaired then
  tick = time()
  replace(info.repaired)
  check('repaired', tick)
  -- Save only the supplied theorem. The independent check below uses its own goal.
  replace(info.source)
  vim.cmd('silent write')
end
local version = vim.version()
rows.client = ('%d.%d.%d'):format(version.major, version.minor, version.patch)
vim.fn.writefile({ vim.json.encode(rows) }, 'feedback.json')
client:stop()
assert(vim.wait(15000, function() return client:is_stopped() end, 20), 'Lean did not stop')
