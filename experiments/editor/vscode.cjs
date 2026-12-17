// Runs in a disposable VS Code Extension Development Host.
const vs = require('vscode')
const fs = require('node:fs')
const path = require('node:path')
const here = name => path.join(__dirname, name)
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms))
const jobs = new Map()
const command = (name, ...args) => vs.commands.executeCommand(name, ...args)
const file = name => vs.Uri.file(here('cases/' + name + '.ent'))
const extension = () => vs.extensions.getExtension('yongsk0066.entalith')
let api, editor

async function perform(input) {
  const { op, name, id, selection, mode } = input
  if (op === 'version') return vs.version
  if (op === 'installation') {
    const ext = extension()
    return { path: fs.realpathSync(ext.extensionPath), version: ext.packageJSON.version, active: ext.isActive }
  }
  if (op === 'open') {
    const doc = await vs.workspace.openTextDocument(file(name))
    editor = await vs.window.showTextDocument(doc, { preview: false })
    if (doc.languageId !== 'entalith') throw new Error('wrong language')
    api = await extension().activate()
    return doc.version
  }
  if (op === 'stop' || op === 'disconnect') {
    if (api) await api.stop()
    return true
  }
  if (op === 'syntax') {
    const tokens = await command('_workbench.captureSyntaxTokens', file(name))
    return tokens.filter(t => ['call', 'impossible', 'observes', 'symmetric', 'take', 'narrow',
                              ...(input.tokens || [])].includes(t.c.trim()))
                 .map(t => [t.c.trim(), t.t])
  }
  const doc = editor.document
  const position = new vs.Position(input.line || 0, input.col || 0)
  switch (op) {
    case 'change': {
      const ok = await editor.edit(edit => edit.replace(
        new vs.Range(doc.positionAt(0), doc.positionAt(doc.getText().length)), input.text))
      if (!ok) throw new Error('edit failed')
      return doc.version
    }
    case 'undo': {
      if (vs.window.activeTextEditor?.document !== doc) throw new Error('wrong undo target')
      const before = doc.version
      let revision
      const listener = vs.workspace.onDidChangeTextDocument(event => {
        if (event.document === doc && event.reason === vs.TextDocumentChangeReason.Undo)
          revision = doc.version
      })
      try {
        await command('undo')
        for (let i = 0; i < 200 && !revision; ++i) await sleep(10)
        if (!(revision > before && revision === doc.version))
          throw new Error(`no matching undo event at v${before} (now v${doc.version}, focused=${vs.window.state.focused})`)
        return revision
      } finally {
        listener.dispose()
      }
    }
    case 'attachment': {
      const copy = vs.window.activeTextEditor.document
      if (copy === doc || copy.languageId !== 'json' || !copy.isUntitled) throw new Error('Expected new JSON')
      const text = copy.getText()
      await command('workbench.action.revertAndCloseActiveEditor')
      return text
    }
    case 'text': return doc.getText()
    case 'save': return doc.save()
    case 'close':
      await command('workbench.action.closeActiveEditor')
      for (let attempt = 0; attempt < 50; ++attempt) {
        const visible = vs.window.tabGroups.all.some(g => g.tabs.some(
          t => t.input?.uri?.toString() === doc.uri.toString()))
        if (!visible) return true
        await sleep(10)
      }
      return false
    case 'diagnostics':
      return vs.languages.getDiagnostics(doc.uri).map(d => ({
        line: d.range.start.line, col: d.range.start.character, endcol: d.range.end.character,
        text: d.message, phase: d.code
      }))
    case 'hover':
      return (await command('vscode.executeHoverProvider', doc.uri, position))
        .flatMap(h => h.contents.map(c => c.value || c)).join('\n')
    case 'definition':
      return (await command('vscode.executeDefinitionProvider', doc.uri, position))
        .map(d => (d.range || d.targetSelectionRange).start.line)
    case 'symbols':
      return (await command('vscode.executeDocumentSymbolProvider', doc.uri)).map(s => s.name)
    case 'completion':
      return (await command('vscode.executeCompletionItemProvider', doc.uri, position)).items
        .map(c => typeof c.label === 'string' ? c.label : c.label.label)
    case 'preview':
    case 'apply': {
      const action = op === 'preview' ? api.preview(editor, selection) :
        api.applyRepair(editor, input.offer, input.proposal)
      action.then(result => jobs.set(id, { result }),
        error => jobs.set(id, { error: error.message, code: error.code }))
      return true
    }
    case 'begin':
      jobs.delete(id)
      api.review(doc, mode, selection).then(
        result => jobs.set(id, { report: result.report }),
        error => jobs.set(id, { error: error.message, code: error.code }))
      return true
    case 'cancel':
      await command('entalith.cancel')
      return true
    case 'job': return jobs.get(id) || null
    default: throw new Error('unknown request')
  }
}

exports.run = async () => {
  const deadline = Date.now() + 1800000
  while (Date.now() < deadline) {
    if (!fs.existsSync(here('command'))) {
      await sleep(10)
      continue
    }
    const input = JSON.parse(fs.readFileSync(here('command')))
    fs.unlinkSync(here('command'))
    let result
    try {
      result = { value: await perform(input) }
    } catch (e) {
      result = { error: String(e.stack || e) }
    }
    fs.writeFileSync(here('writing'), JSON.stringify(result))
    fs.renameSync(here('writing'), here('answer'))
    if (input.op === 'stop') return
  }
  throw new Error('editor test timeout')
}
