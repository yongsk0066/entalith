local M = {}
local root = vim.fn.fnamemodify(debug.getinfo(1, 'S').source:sub(2), ':p:h:h:h:h')
local active = {}

local function client(buf)
  return vim.lsp.get_clients({ name = 'entalith', bufnr = buf })[1]
end

function M.cancel(buf)
  local job = active[buf]
  if job then
    active[buf] = nil
    if job.id and not job.client:is_stopped() then job.client:cancel_request(job.id) end
    -- Neovim consumes the protocol cancellation acknowledgment internally.
    job.done({code = -32800, message = 'Review cancelled'})
  end
end

local function source_digest(buf)
  local opts = vim.bo[buf]
  local sep = ({ dos = '\r\n', mac = '\r' })[opts.fileformat] or '\n'
  local lines = vim.api.nvim_buf_get_lines(buf, 0, -1, true)
  if opts.endofline then table.insert(lines, '') end
  return vim.fn.sha256(table.concat(lines, sep))
end

function M.review(buf, command, selection, done)
  local c = assert(client(buf), 'Entalith is not running')
  assert(not vim.bo[buf].modified, 'Save the contract first')
  local uri = vim.uri_from_bufnr(buf)
  local version = vim.lsp.util.buf_versions[buf]
  assert(version, 'Wait for document synchronization')
  local tick = vim.api.nvim_buf_get_changedtick(buf)
  local args = vim.tbl_extend('force', selection, { uri = uri, version = version })
  local params = { command = 'entalith.' .. command, arguments = { args } }
  M.cancel(buf)
  local job = { client = c, done = done }
  active[buf] = job
  local ok, id = c:request('workspace/executeCommand', params, function(err, result)
    if active[buf] ~= job then return end
    active[buf] = nil
    if not vim.api.nvim_buf_is_loaded(buf) or vim.bo[buf].modified
        or tick ~= vim.api.nvim_buf_get_changedtick(buf) or client(buf) ~= c
        or vim.uri_from_bufnr(buf) ~= uri or c:is_stopped() then
      done({ code = -32801, message = 'Review superseded' })
      return
    end
    if err then done(err) return end
    if result.uri ~= uri or result.command ~= command or result.version ~= version then
      done({ code = -32801, message = 'Different document or command' })
      return
    end
    local r = result.report
    if (r.approved or r.source_sha256) and r.source_sha256 ~= source_digest(buf) then
      done({ code = -32801, message = 'Review returned different text' })
      return
    end
    done(nil, result)
  end, buf)
  if not ok then
    active[buf] = nil
    error('Could not send the review request')
  end
  job.id = id
  return id
end

local function prompt(buf, command)
  local expect = vim.fn.input('Independent challenge or absolute goal path: ')
  if expect == '' then return end
  local args = { expect = expect }
  local image = vim.fn.input('Local Wasm path (optional): ', '', 'file')
  if image ~= '' then args.artifact = image end
  if command ~= 'check' then
    local auditing = command == 'audit'
    local q = auditing and 'Input bundle: ' or 'New output bundle (optional): '
    local bundle = vim.fn.input(q, '', 'file')
    if bundle ~= '' then args.bundle = bundle elseif auditing then return end
  end
  M.review(buf, command, args, function(err, result)
    if err then
      if err.code ~= -32800 and err.code ~= -32801 then
        vim.notify(err.message, vim.log.levels.ERROR)
      end
      return
    end
    local r = result.report
    local label = ('Historical snapshot v%d · %s · %s'):format(result.version, command, r.status)
    if r.artifact_sha256 then
      label = label .. (r.artifact_origin == 'embedded' and ' · embedded only' or ' · local image supplied')
    end
    vim.notify(label .. (r.reason and ' · ' .. r.reason or ''))
  end)
end

function M.setup(opts)
  opts = opts or {}
  local cmd = { vim.fs.joinpath(root, 'bin', 'entalith-lsp'), 'serve' }
  for key, flag in pairs({ prepared = '--prepared', imports = '--imports', lean_prefix = '--lean-prefix' }) do
    if opts[key] then
      assert(opts[key]:sub(1, 1) == '/', 'Entalith requires absolute installation paths')
      vim.list_extend(cmd, { flag, opts[key] })
    end
  end
  local group = vim.api.nvim_create_augroup('Entalith', { clear = true })
  local function attach(buf)
    vim.lsp.start({
      name = 'entalith',
      cmd = cmd,
      cmd_cwd = root,
      root_dir = root,
      offset_encoding = 'utf-16',
      flags = { allow_incremental_sync = false, debounce_text_changes = 20 },
      handlers = {
        ['textDocument/publishDiagnostics'] = function(err, data, ctx)
          if err or not data then return end
          if data.version then
            local b = vim.fn.bufnr(vim.uri_to_fname(data.uri))
            local current = vim.lsp.util.buf_versions[b]
            if current and current ~= data.version then return end
            if not current and #data.diagnostics > 0 then return end
          end
          vim.lsp.diagnostic.on_publish_diagnostics(err, data, ctx)
        end,
      },
    }, { bufnr = buf })
    for _, name in ipairs({ 'Check', 'Verify', 'Audit' }) do
      vim.api.nvim_buf_create_user_command(buf, 'Entalith' .. name, function()
        prompt(buf, name:lower())
      end, {})
    end
    vim.api.nvim_buf_create_user_command(buf, 'EntalithCancel', function() M.cancel(buf) end, {})
  end
  vim.api.nvim_create_autocmd('FileType', {
    group = group, pattern = 'entalith', callback = function(ev) attach(ev.buf) end,
  })
  vim.api.nvim_create_autocmd({ 'BufUnload', 'LspDetach', 'TextChanged', 'TextChangedI' }, {
    group = group, callback = function(ev) M.cancel(ev.buf) end,
  })
  for _, buf in ipairs(vim.api.nvim_list_bufs()) do
    if vim.api.nvim_buf_is_loaded(buf) and vim.bo[buf].filetype == 'entalith' then attach(buf) end
  end
end

return M
