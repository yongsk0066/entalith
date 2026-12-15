const vscode = require('vscode')
const path = require('node:path')
const { createHash } = require('node:crypto')

let client
const active = new Map()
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
    return reply
  } finally {
    listener?.dispose()
    if (active.get(doc) === controller) active.delete(doc)
    controller.dispose()
  }
}

async function prompt(command) {
  const doc = vscode.window.activeTextEditor?.document
  if (!doc || doc.isDirty) throw new Error('Save an Entalith contract first.')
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
  const root = path.resolve(context.extensionPath, '../..')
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
  context.subscriptions.push(
    vscode.window.tabGroups.onDidChangeTabs(retireTabs),
    vscode.workspace.onDidCloseTextDocument(cancel),
    vscode.workspace.onDidChangeTextDocument(e => { if (e.contentChanges.length) cancel(e.document) }),
    vscode.commands.registerCommand('entalith.cancel', () => cancel(vscode.window.activeTextEditor?.document))
  )
  for (const name of ['Check', 'Verify', 'Audit']) {
    context.subscriptions.push(vscode.commands.registerCommand('entalith.run' + name, async () => {
      try {
        await prompt(name.toLowerCase())
      } catch (err) {
        if (!(err instanceof vscode.CancellationError) && err.code !== -32800 && err.code !== -32801)
          void vscode.window.showErrorMessage('Entalith · ' + err.message)
      }
    }))
  }
  await client.start()
  return { review, cancel, stop }
}

module.exports = { activate, deactivate: stop }
