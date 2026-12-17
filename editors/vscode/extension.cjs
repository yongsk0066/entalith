const vscode = require('vscode')
const path = require('node:path')
const { createHash } = require('node:crypto')

let client
const { statSync } = require('node:fs')
const active = new Map()
const offers = new WeakMap()
const fences = new WeakMap()

function retireTabs(event) {
  // A closed tab can leave a live TextDocument in VS Code's undo cache.
  // End that review lifetime even if the cached text never gets disposed.
  for (const tab of event.closed) {
    const uri = tab.input?.uri?.toString()
    if (!uri || vscode.window.tabGroups.all.some(g => g.tabs.some(t => t.input?.uri?.toString() === uri)))
      continue
    const doc = vscode.workspace.textDocuments.find(d => d.uri.toString() === uri && d.languageId === 'entalith')
    if (!doc || !client?.isRunning()) continue
    cancel(doc)
    const current = client
    const close = current.getFeature('textDocument/didClose').getProvider(doc)
    const open = current.getFeature('textDocument/didOpen').getProvider(doc)
    const reset = async () => {
      if (!doc.isClosed && current.isRunning()) await close?.send(doc)
      if (!doc.isClosed && current.isRunning()) await open?.send(doc)
    }
    const fence = (fences.get(doc) || Promise.resolve()).then(reset)
    fences.set(doc, fence)
    fence.catch(err => console.error('Entalith synchronization failed', err))
  }
}

function cancel(doc) {
  offers.delete(doc)
  const request = active.get(doc)
  if (request) {
    active.delete(doc)
    request.cancel()
  }
}

async function review(doc, command, selection, token) {
  await fences.get(doc)
  if (!client || !client.isRunning() || !vscode.workspace.isTrusted)
    throw new Error('Start Entalith in a trusted window first.')
  if (!doc || doc.isClosed || doc.isDirty || doc.languageId !== 'entalith' || doc.uri.scheme !== 'file')
    throw new Error('Save an Entalith contract before requesting a review.')
  const current = client
  const caps = current.initializeResult?.capabilities
  const api = caps?.experimental?.entalith
  if (api?.review !== 1 || !caps.executeCommandProvider?.commands?.includes('entalith.' + command))
    throw new Error('Review protocol unavailable. Use the matching CLI or restart with a compatible server.')
  if (command === 'impact' && api.impact !== 1)
    throw new Error('Project analysis unavailable. Use entalith-repair --project.')
  if (command === 'repair' && selection.refresh && api.refresh !== 1)
    throw new Error('Refreshing observations requires a matching server. Use entalith-repair --refresh.')
  if (command === 'resolveRepair' && selection.attachment && api.attachment !== 1)
    throw new Error('Use entalith-repair to export evidence with this server.')
  if (command === 'repair' && (selection.previous || selection.previousExpect) && api.changes !== 1)
    throw new Error('Change analysis unavailable. Use a matching CLI or request an ordinary repair.')
  const version = doc.version
  const uri = doc.uri.toString()
  cancel(doc)
  const controller = new vscode.CancellationTokenSource()
  active.set(doc, controller)
  const listener = token?.onCancellationRequested(() => controller.cancel())
  try {
    if (token?.isCancellationRequested) throw new vscode.CancellationError()
    const reply = await current.sendRequest('workspace/executeCommand', {
      command: 'entalith.' + command, arguments: [{ ...selection, uri, version }]
    }, controller.token)
    if (controller.token.isCancellationRequested || active.get(doc) !== controller ||
        client !== current || !current.isRunning() || doc.isClosed || doc.version !== version ||
        doc.isDirty || reply.uri !== uri || reply.version !== version || reply.command !== command)
      throw new vscode.CancellationError()
    if ((reply.report.approved || reply.report.source_sha256 !== undefined) &&
        reply.report.source_sha256 !== createHash('sha256').update(doc.getText()).digest('hex'))
      throw new Error('Review returned different text.')
    if (command === 'impact' && (reply.report.approved !== false || !reply.report.forecast ||
        selection.replay !== Boolean(reply.report.comparison)))
      throw new Error('Unexpected impact response.')
    return reply
  } finally {
    listener?.dispose()
    if (active.get(doc) === controller) active.delete(doc)
    controller.dispose()
  }
}

// A preview has no edit authority. Resolve only its selected ID after confirmation.
function stamps(files) {
  return files.map(file => {
    const s = statSync(file, { bigint: true })
    return [s.dev, s.ino, s.size, s.mtimeNs, s.ctimeNs].join('/')
  }).join('|')
}

async function preview(editor, selection, token) {
  const doc = editor.document
  const inputs = { ...selection }
  const files = [doc.uri.fsPath, inputs.artifact, inputs.previous, inputs.previousExpect,
    path.isAbsolute(inputs.expect) && inputs.expect].filter(Boolean)
  const before = stamps(files)
  const reply = await review(doc, 'repair', inputs, token)
  if (vscode.window.activeTextEditor !== editor || before !== stamps(files) ||
      reply.report.approved !== false || reply.report.format !== 'entalith.repair/1')
    throw new Error('Repair preview expired.')
  // Include the review, compiler and imports through the final delivery interval.
  offers.set(doc, { reply, before: stamps(reply.watched), editor })
  return reply
}

async function applyRepair(editor, offer, id, token) {
  const doc = editor.document
  const saved = offers.get(doc)
  if (!saved || offer !== saved.reply.offer || saved.editor !== editor ||
      editor !== vscode.window.activeTextEditor || saved.reply.version !== doc.version)
    throw new Error('Repair expired. Request a fresh preview.')
  const separate = saved.reply.report.attachments?.find(p => p.id === id)
  const chosen = separate || saved.reply.report.proposals.find(p => p.id === id)
  if (!chosen) throw new Error('Select a proposal from this preview.')
  offers.delete(doc)
  const args = separate ? { offer, attachment: id } : { offer, proposal: id }
  const result = await review(doc, 'resolveRepair', args, token)
  const r = result.report
  if (saved.before !== stamps(saved.reply.watched) || doc.version !== saved.reply.version ||
      editor !== vscode.window.activeTextEditor || result.opened !== saved.reply.opened ||
      result.inputs !== saved.reply.inputs || r.goal_sha256 !== saved.reply.report.goal_sha256 ||
      Boolean(r.attachment) !== Boolean(separate) ||
      r.approved !== false || r.proposal !== id || r.proposed_sha256 !== chosen.proposed_sha256 ||
      createHash('sha256').update(r.text).digest('hex') !== chosen.proposed_sha256)
    throw new Error('Repair inputs or proposed bytes changed.')
  if (separate) {
    const copy = await vscode.workspace.openTextDocument({ language: 'json', content: r.text })
    if (copy.getText() !== r.text) throw new Error('Inspect the new JSON document. Its bytes changed.')
    await vscode.window.showTextDocument(copy, { preview: false })
    return r.proposed_sha256
  }
  const range = new vscode.Range(doc.positionAt(0), doc.positionAt(doc.getText().length))
  const changed = await editor.edit(edit => edit.replace(range, r.text))
  if (!changed || doc.getText() !== r.text) throw new Error('Inspect the buffer. Repair did not apply exactly.')
  return r.proposed_sha256
}

async function repairPrompt(editor, selection, output) {
  const modes = [
    { label: 'Reviewed rules only', generate: false },
    { label: 'Also try affine certificate generation', generate: true }
  ]
  if (!selection.artifact && path.isAbsolute(selection.expect) &&
      client?.initializeResult?.capabilities.experimental?.entalith?.changes === 1) {
    modes.push({ label: 'Compare with an earlier observation', compare: true, generate: false },
      { label: 'Compare and try carrying evidence', compare: true, generate: true })
    if (client.initializeResult.capabilities.experimental.entalith.refresh === 1)
      modes.push({ label: 'Refresh observations on this earlier proof', compare: true, generate: true, refresh: true })
  }
  const mode = await vscode.window.showQuickPick(modes, { title: 'Preview proof repairs' })
  if (!mode || vscode.window.activeTextEditor !== editor) return
  if (mode.compare) {
    for (const [field, title] of [['previous', 'Earlier contract (.ent)'],
      ['previousExpect', 'Earlier independent goal (.json)']]) {
      if (mode.refresh && field === 'previous') {
        selection.refresh = true
        continue
      }
      const value = await vscode.window.showInputBox({ title, prompt: 'Absolute path to the saved file' })
      if (!value || vscode.window.activeTextEditor !== editor) return
      selection[field] = value
    }
  }
  const reply = await vscode.window.withProgress({
    location: vscode.ProgressLocation.Notification, title: 'Entalith preview', cancellable: true
  }, (_, token) => preview(editor, { ...selection, generate: mode.generate }, token))
  const r = reply.report
  output.clear()
  output.appendLine('Advisory only · ' + (r.goal || selection.expect) + '\n' + r.goal_sha256)
  for (const note of r.notes) output.appendLine(note)
  const options = [...r.proposals, ...(r.attachments || [])]
  for (const p of options) output.appendLine('\n' + p.route + '\n' + p.detail + '\n' + p.diff)
  output.show(true)
  if (!options.length) {
    void vscode.window.showInformationMessage('No complete edit. ' + r.notes.join(' '))
    return
  }
  const item = await vscode.window.showQuickPick(
    options.map(p => ({ label: p.route, description: p.detail.split('\n')[0], proposal: p })),
    { title: 'Compare the full changes in Entalith Repairs', placeHolder: 'Choose a change to inspect',
      ignoreFocusOut: true })
  if (!item) return
  // Reading the diff can move focus to Output without changing the active file tab.
  // Never reopen, redirect to or change the selection of a different document.
  const doc = editor.document
  if (vscode.window.activeTextEditor?.document.uri.scheme === 'output' &&
      vscode.window.tabGroups.activeTabGroup.activeTab?.input?.uri?.toString() === reply.uri &&
      vscode.window.visibleTextEditors.includes(editor) && offers.get(doc)?.reply === reply &&
      !doc.isDirty && doc.version === reply.version) {
    await vscode.window.showTextDocument(doc, { viewColumn: editor.viewColumn, preserveFocus: false })
  }
  if (vscode.window.activeTextEditor !== editor || offers.get(doc)?.reply !== reply ||
      doc.isDirty || doc.version !== reply.version)
    throw new Error('Repair expired. Request a fresh preview.')
  const p = item.proposal
  const separate = r.attachments?.includes(p)
  const action = separate ? 'Open new JSON' : 'Apply to buffer'
  const confirm = await vscode.window.showWarningMessage(
    separate ? 'Open ' + p.route + ' in a new document?' : 'Apply ' + p.route + ' to the current buffer?',
    { modal: true, detail: [r.goal, r.goal_sha256, p.detail, p.diff].join('\n') }, action)
  if (confirm !== action) return
  await applyRepair(editor, reply.offer, p.id)
  void vscode.window.showInformationMessage(separate
    ? 'Review and save as a new .json, then verify with --claim ' + p.route + ' and the current goal.'
    : 'Review and save the edits, then verify with the same independent goal.')
}

async function impactPrompt(editor, output) {
  const selection = {}
  for (const [field, title] of [['expect', 'Independent root selection (.json)'],
    ['project', 'Project manifest beside this module (.json)'], ['previous', 'Earlier project packet (.vproof)']]) {
    const value = await vscode.window.showInputBox({ title, prompt: 'Absolute path to the saved file' })
    if (!value || vscode.window.activeTextEditor !== editor) return
    selection[field] = value
  }
  const mode = await vscode.window.showQuickPick([
    { label: 'Predict impact on saved modules', replay: false },
    { label: 'Predict and compare with fresh project replay', replay: true }
  ], { title: 'Analyze project changes' })
  if (!mode || vscode.window.activeTextEditor !== editor) return
  const reply = await vscode.window.withProgress({
    location: vscode.ProgressLocation.Notification, title: 'Entalith project impact', cancellable: true
  }, (_, token) => review(editor.document, 'impact', { ...selection, replay: mode.replay }, token))
  output.clear()
  output.appendLine('Advisory snapshot v' + reply.version + ' · ' + reply.report.forecast.project_sha256)
  for (const note of reply.report.notes) output.appendLine(note)
  output.show(true)
}

async function prompt(command, output) {
  const editor = vscode.window.activeTextEditor
  const doc = editor?.document
  if (!doc || doc.isDirty) throw new Error('Save an Entalith contract first.')
  if (command === 'impact') return impactPrompt(editor, output)
  const expect = await vscode.window.showInputBox({
    title: 'Independent goal', prompt: 'Challenge name or absolute path of a .json file'
  })
  if (!expect) return
  const selection = { expect }
  const artifact = await vscode.window.showInputBox({
    title: 'Local program', prompt: 'Absolute path of a Wasm file. Leave empty to omit.'
  })
  if (artifact === undefined) return
  if (artifact) selection.artifact = artifact
  if (command === 'repair') return repairPrompt(editor, selection, output)
  if (command !== 'check') {
    const audit = command === 'audit'
    const bundle = await vscode.window.showInputBox({
      title: audit ? 'Bundle to audit' : 'Optional bundle output',
      prompt: audit ? 'Absolute path of the .vproof file' : 'New absolute .vproof path or leave empty'
    })
    if (bundle === undefined || (audit && !bundle)) return
    if (bundle) selection.bundle = bundle
  }
  const reply = await vscode.window.withProgress({
    location: vscode.ProgressLocation.Notification, title: 'Entalith ' + command, cancellable: true
  }, (_, token) => review(doc, command, selection, token))
  const r = reply.report
  const origin = r.artifact_sha256
    ? (r.artifact_origin === 'embedded' ? ' · embedded only' : ' · local image supplied') : ''
  // Notifications can outlive their document. Never pin an approval badge.
  const label = 'Historical snapshot v' + reply.version + ' · ' + command + ' · ' + r.status + origin
  void vscode.window.showInformationMessage(label + (r.reason ? ' · ' + r.reason : ''))
}

async function stop() {
  for (const doc of active.keys()) cancel(doc)
  const old = client
  client = undefined
  if (old) await old.stop()
}

async function activate(context) {
  const config = vscode.workspace.getConfiguration('entalith')
  if (!config.get('enableServer', true) || !vscode.workspace.isTrusted) return
  const { LanguageClient } = require('vscode-languageclient/node')
  const configured = config.inspect('serverRoot')?.globalValue
  if (configured && !path.isAbsolute(configured)) throw new Error('Use an absolute Entalith installation path.')
  if (!configured && context.extensionMode === vscode.ExtensionMode.Production) {
    void vscode.window.showInformationMessage('Set entalith.serverRoot to the trusted Entalith directory and reload to enable analysis.')
    return
  }
  const root = configured || path.resolve(context.extensionPath, '../..')
  const args = ['serve']
  for (const [key, option] of [['prepared', '--prepared'], ['imports', '--imports'], ['leanPrefix', '--lean-prefix']]) {
    // Read only machine/user choices. Workspace settings cannot select tools.
    const value = config.inspect(key)?.globalValue
    if (value) {
      if (!path.isAbsolute(value)) throw new Error('Entalith requires absolute installation paths.')
      args.push(option, value)
    }
  }
  const server = { command: path.join(root, 'bin', 'entalith-lsp'), args, options: { cwd: root } }
  client = new LanguageClient('entalith', 'Entalith', server, {
    documentSelector: [{ language: 'entalith', scheme: 'file' }, { language: 'entalith', scheme: 'untitled' }],
    middleware: {
      // Review commands require an explicit selection through the UI below.
      executeCommand: () => undefined,
      async provideHover(doc, pos, token, next) {
        const version = doc.version
        const fence = fences.get(doc)
        await fence
        const hover = await next(doc, pos, token)
        if (!doc.isClosed && version === doc.version && fence === fences.get(doc) && !token.isCancellationRequested)
          return hover
      },
      handleDiagnostics(uri, items, next) {
        const doc = vscode.workspace.textDocuments.find(d => d.uri.toString() === uri.toString())
        if (doc && items.some(item => item.data?.version !== undefined && item.data.version !== doc.version))
          return
        next(uri, doc ? items : [])
      }
    }
  })
  const output = vscode.window.createOutputChannel('Entalith Repairs', 'diff')
  context.subscriptions.push(
    output,
    vscode.window.tabGroups.onDidChangeTabs(retireTabs),
    vscode.workspace.onDidCloseTextDocument(cancel),
    vscode.workspace.onDidChangeTextDocument(e => { if (e.contentChanges.length) cancel(e.document) }),
    vscode.commands.registerCommand('entalith.cancel', () => cancel(vscode.window.activeTextEditor?.document))
  )
  for (const name of ['Check', 'Verify', 'Audit', 'Repair', 'Impact']) {
    context.subscriptions.push(vscode.commands.registerCommand('entalith.run' + name, async () => {
      try {
        await prompt(name.toLowerCase(), output)
      } catch (err) {
        if (!(err instanceof vscode.CancellationError) && err.code !== -32800 &&
            (name === 'Repair' || name === 'Impact' || err.code !== -32801))
          void vscode.window.showErrorMessage('Entalith · ' + err.message)
      }
    }))
  }
  await client.start()
  return { review, preview, applyRepair, cancel, stop }
}

module.exports = { activate, deactivate: stop }
