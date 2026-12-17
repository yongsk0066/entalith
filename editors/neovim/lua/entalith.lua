local M = {}
local root = vim.fn.fnamemodify(debug.getinfo(1, 'S').source:sub(2), ':p:h:h:h:h')
local active, offers = {}, {}

local function client(buf)
  return vim.lsp.get_clients({ name = 'entalith', bufnr = buf })[1]
end

function M.cancel(buf)
  offers[buf] = nil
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
  local caps = c.server_capabilities
  local api = vim.tbl_get(caps, 'experimental', 'entalith') or {}
  local commands = vim.tbl_get(caps, 'executeCommandProvider', 'commands') or {}
  if api.review ~= 1 or not vim.tbl_contains(commands, 'entalith.' .. command) then
    done({ code = -32601, message = 'Review protocol unavailable. Use the matching CLI or restart the server.' })
    return
  end
  if command == 'impact' and api.impact ~= 1 then
    done({ code = -32601, message = 'Project analysis unavailable. Use entalith-repair --project.' })
    return
  end
  if (command == 'repair' and selection.refresh and api.refresh ~= 1) or
      (command == 'resolveRepair' and selection.attachment and api.attachment ~= 1) then
    done({ code = -32601, message = 'This feature requires a matching server. Use entalith-repair.' })
    return
  end
  if command == 'repair' and (selection.previous or selection.previousExpect) and api.changes ~= 1 then
    done({ code = -32601, message = 'Change analysis unavailable. Use the CLI or an ordinary repair.' })
    return
  end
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
    if command == 'impact' and (r.approved ~= false or not r.forecast
        or selection.replay ~= (type(r.comparison) == 'table')) then
      done({ code = -32603, message = 'Unexpected impact response' })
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

local function stamps(paths)
  local result = {}
  for _, path in ipairs(paths) do
    local s = vim.uv.fs_stat(path)
    if not s then return nil end
    table.insert(result, {s.dev, s.ino, s.size, s.mtime, s.ctime})
  end
  return result
end

function M.preview(buf, selection, done)
  local inputs = vim.deepcopy(selection)
  local paths = { vim.api.nvim_buf_get_name(buf) }
  if inputs.expect:sub(1, 1) == '/' then table.insert(paths, inputs.expect) end
  for _, field in ipairs({ 'artifact', 'previous', 'previousExpect' }) do
    if inputs[field] then table.insert(paths, inputs[field]) end
  end
  local before = assert(stamps(paths), 'Select saved inputs')
  return M.review(buf, 'repair', inputs, function(err, result)
    if err then done(err) return end
    local installed = stamps(result.watched)
    if not installed or vim.api.nvim_get_current_buf() ~= buf or not vim.deep_equal(before, stamps(paths))
        or result.report.approved ~= false or result.report.format ~= 'entalith.repair/1' then
      done({code = -32801, message = 'Repair preview expired'})
      return
    end
    offers[buf] = {reply = result, tick = vim.api.nvim_buf_get_changedtick(buf),
                   before = installed}
    done(nil, result)
  end)
end

function M.apply_repair(buf, offer, id, done)
  local saved = offers[buf]
  if not saved or saved.reply.offer ~= offer or vim.api.nvim_get_current_buf() ~= buf
      or vim.api.nvim_buf_get_changedtick(buf) ~= saved.tick then
    done({code = -32801, message = 'Repair expired. Request a fresh preview.'})
    return
  end
  local chosen
  for _, p in ipairs(saved.reply.report.proposals) do
    if p.id == id then chosen = p end
  end
  local separate = false
  for _, p in ipairs(saved.reply.report.attachments or {}) do
    if p.id == id then chosen, separate = p, true end
  end
  assert(chosen, 'Select a proposal from this preview')
  offers[buf] = nil
  local args = separate and {offer = offer, attachment = id} or {offer = offer, proposal = id}
  return M.review(buf, 'resolveRepair', args, function(err, result)
    if err then done(err) return end
    local r = result.report
    if not vim.deep_equal(stamps(saved.reply.watched), saved.before) or result.version ~= saved.reply.version
        or vim.api.nvim_get_current_buf() ~= buf or result.opened ~= saved.reply.opened
        or result.inputs ~= saved.reply.inputs or r.goal_sha256 ~= saved.reply.report.goal_sha256
        or (r.attachment == true) ~= separate
        or r.approved ~= false or r.proposal ~= id or r.proposed_sha256 ~= chosen.proposed_sha256
        or vim.fn.sha256(r.text) ~= chosen.proposed_sha256 then
      done({code = -32801, message = 'Repair inputs or proposed bytes changed'})
      return
    end
    local text = r.text:gsub('\r\n', '\n'):gsub('\n$', '')
    if separate then
      local copy = vim.api.nvim_create_buf(true, false)
      vim.bo[copy].modeline = false
      vim.bo[copy].filetype = 'json'
      vim.bo[copy].fileformat = 'unix'
      vim.bo[copy].endofline = true
      vim.api.nvim_buf_set_lines(copy, 0, -1, true, vim.split(text, '\n', {plain = true}))
      vim.api.nvim_set_current_buf(copy)
      if source_digest(copy) ~= chosen.proposed_sha256 then
        done({code = -32801, message = 'Inspect the new JSON buffer. Its bytes changed.'})
        return
      end
      vim.notify('Save as a new .json, then verify with --claim ' .. chosen.route .. ' and the current goal.')
      done(nil, r.proposed_sha256)
      return
    end
    local ok = pcall(vim.api.nvim_buf_set_lines, buf, 0, -1, true, vim.split(text, '\n', {plain = true}))
    if not ok or source_digest(buf) ~= chosen.proposed_sha256 then
      done({code = -32801, message = 'Inspect the buffer. Repair did not apply exactly.'})
      return
    end
    -- Preserve a missing final newline on the next explicit write.
    if not vim.bo[buf].endofline and vim.bo[buf].fixendofline then
      vim.bo[buf].fixendofline = false
      vim.api.nvim_create_autocmd('BufWritePost', {buffer = buf, once = true, callback = function()
        vim.bo[buf].fixendofline = true
      end})
    end
    done(nil, r.proposed_sha256)
  end)
end

local function compare(buf, result)
  local r = result.report
  local impact = result.command == 'impact'
  local lines = impact and {('Advisory snapshot v%d. Press q to close.'):format(result.version),
                            r.forecast.project_sha256}
    or {'Advisory only. Press q to close or a route number to review and apply.',
        tostring(r.goal ~= vim.NIL and r.goal or 'Incomplete goal'), r.goal_sha256}
  local proposals = impact and {} or vim.list_extend(vim.deepcopy(r.proposals), r.attachments or {})
  for _, note in ipairs(r.notes) do
    vim.list_extend(lines, vim.split(note, '\n', {plain = true}))
  end
  for i, p in ipairs(proposals) do
    table.insert(lines, '')
    table.insert(lines, ('[%d] %s'):format(i, p.route))
    vim.list_extend(lines, vim.split(p.detail .. '\n' .. p.diff, '\n', {plain = true}))
  end
  local scratch = vim.api.nvim_create_buf(false, true)
  vim.bo[scratch].bufhidden = 'wipe'
  vim.bo[scratch].modeline = false
  vim.api.nvim_buf_set_lines(scratch, 0, -1, true, lines)
  vim.bo[scratch].modifiable = false
  vim.bo[scratch].filetype = 'diff'
  local win = vim.api.nvim_open_win(scratch, true, {relative = 'editor', border = 'single',
    row = 1, col = 1, width = math.max(1, vim.o.columns - 4), height = math.max(1, vim.o.lines - 5)})
  local function close() vim.api.nvim_win_close(win, true) end
  vim.keymap.set('n', 'q', close, {buffer = scratch})
  for i, p in ipairs(proposals) do
    vim.keymap.set('n', tostring(i), function()
      local prompt = i > #r.proposals and ('Open ' .. p.route .. ' in a new JSON buffer?') or
                     ('Apply ' .. p.route .. ' to the current buffer?')
      if vim.fn.confirm(prompt, '&Apply\n&Cancel', 2) ~= 1 then
        return
      end
      close()
      M.apply_repair(buf, result.offer, p.id, function(err)
        if err then vim.notify(err.message, vim.log.levels.WARN) return end
        if i <= #r.proposals then
          vim.notify('Review and save the edits, then verify with the same independent goal.')
        end
      end)
    end, {buffer = scratch})
  end
end

local function prompt(buf, command)
  if command == 'impact' then
    local args = {}
    for _, field in ipairs({{'expect', 'Independent roots (.json)'}, {'project', 'Adjacent project (.json)'},
                             {'previous', 'Earlier packet (.vproof)'}}) do
      args[field[1]] = vim.fn.input(field[2] .. ', absolute path: ', '', 'file')
      if args[field[1]] == '' then return end
    end
    local mode = vim.fn.confirm('Analyze saved project', '&Predict\nPredict and &replay\n&Cancel', 1)
    if mode ~= 1 and mode ~= 2 then return end
    args.replay = mode == 2
    M.review(buf, command, args, function(err, result)
      if err then vim.notify(err.message, vim.log.levels.WARN) return end
      compare(buf, result)
    end)
    return
  end
  local expect = vim.fn.input('Independent challenge or absolute goal path: ')
  if expect == '' then return end
  local args = { expect = expect }
  local image = vim.fn.input('Local Wasm path (optional): ', '', 'file')
  if image ~= '' then args.artifact = image end
  if command == 'repair' then
    local c = assert(client(buf), 'Entalith is not running')
    local compare_ok = not args.artifact and expect:sub(1, 1) == '/' and
      vim.tbl_get(c.server_capabilities, 'experimental', 'entalith', 'changes') == 1
    local choices = '&Reviewed rules only\n&Include affine generation'
    if compare_ok then choices = choices .. '\n&Compare observations\nCompare and &carry evidence' end
    local refresh_ok = compare_ok and vim.tbl_get(c.server_capabilities, 'experimental', 'entalith', 'refresh') == 1
    if refresh_ok then choices = choices .. '\n&Update observations on this earlier proof' end
    local mode = vim.fn.confirm('Preview proof repairs', choices .. '\n&Cancel', 1)
    if mode < 1 or mode > (refresh_ok and 5 or compare_ok and 4 or 2) then return end
    if mode == 5 then args.refresh = true end
    if mode == 3 or mode == 4 then
      args.previous = vim.fn.input('Earlier contract (.ent), absolute path: ', '', 'file')
      if args.previous == '' then return end
    end
    if mode > 2 then
      args.previousExpect = vim.fn.input('Earlier independent goal (.json), absolute path: ', '', 'file')
      if args.previousExpect == '' then return end
    end
    args.generate = mode == 2 or mode == 4 or mode == 5
    M.preview(buf, args, function(err, result)
      if err then vim.notify(err.message, vim.log.levels.WARN) return end
      compare(buf, result)
    end)
    return
  end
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
    for _, name in ipairs({ 'Check', 'Verify', 'Audit', 'Repair', 'Impact' }) do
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
