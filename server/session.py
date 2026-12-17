"""LSP session. One background analysis channel and a separate, cancellable CLI."""
from __future__ import annotations

import asyncio
import secrets
import sys
import tomllib

from repair.service import preview
from replay import ReviewError, digest
from server.documents import Documents
from server.impact import Impact, Request
from server.lifetime import Context
from server.protocol import RpcError, failure
from server.submission import Selection

COMMANDS = {f"entalith.{name}": name for name in ("check", "verify", "audit", "repair", "resolveRepair", "impact")}
SYNC = {"textDocument/" + name for name in ("didOpen", "didChange", "didSave", "didClose")}
QUERIES = {"textDocument/" + name for name in ("hover", "definition", "documentSymbol", "completion")}
CAPABILITIES = {
    "experimental": {"entalith": {"review": 1, "changes": 1, "impact": 1, "refresh": 1, "attachment": 1}},
    "positionEncoding": "utf-16",
    "textDocumentSync": {"openClose": True, "change": 1, "save": {"includeText": True}},
    "hoverProvider": True, "definitionProvider": True, "documentSymbolProvider": True,
    "completionProvider": {"triggerCharacters": [" ", "(", ","]},
    "executeCommandProvider": {"commands": list(COMMANDS)},
}


class Session:
    def __init__(self, analyzer, runner, send):
        self.runner, self.send = runner, send
        self.docs = Documents(analyzer, send, self.invalidate)
        self.slot = asyncio.Lock()
        self.preview_slot = asyncio.Lock()
        self.pending = {}
        self.tasks = set()
        self.initialized = self.shutdown = False

    def dismiss(self, request, code, reason):
        task = self.pending.pop(request, None)
        if task is not None:
            self.send(failure(request, code, reason))
            if task is not asyncio.current_task():
                task.cancel()

    def invalidate(self, doc):
        ticket = doc.ledger.ticket
        if ticket and doc.ledger.report is None and doc.offer is None:
            self.dismiss(ticket.context.request, -32801, "verification superseded")
        doc.ledger.invalidate()
        doc.inputs = doc.offer = doc.offer_request = None

    def cancel(self, request, code, reason):
        if type(request) not in (int, str):
            return
        self.dismiss(request, code, reason)
        for doc in self.docs.opened.values():
            ticket = doc.ledger.ticket
            active = (ticket and ticket.context.request == request
                      and doc.ledger.report is None and doc.offer is None)
            if active or doc.offer_request == request:
                self.invalidate(doc)
                doc.publish(self.send)

    def fresh(self, doc, *, full=False):
        data = doc.inputs
        if data is None:
            return False
        if not full:
            valid = data.unchanged()
        elif isinstance(data, Impact):
            valid = data.matches(self.runner, self.docs.opened)
        else:
            valid = self.runner.matches(data, doc.text)
        if valid:
            return True
        self.invalidate(doc)
        doc.publish(self.send)
        return False

    async def monitor(self):
        while True:
            await asyncio.sleep(0.2)
            self.docs.health()
            for doc in self.docs.opened.values():
                self.fresh(doc)

    def notify(self, method, params):
        if method == "$/cancelRequest":
            self.cancel(params["id"], -32800, "request cancelled")
        elif method in SYNC:
            self.docs.notify(method, params)
        elif method in ("workspace/didChangeWatchedFiles", "workspace/didChangeConfiguration"):
            # Being conservative here can lose a result, never restore one.
            for doc in self.docs.opened.values():
                self.invalidate(doc)
                doc.publish(self.send)

    def resolve(self, doc, arg):
        """Consume an opaque offer synchronously. Never accept text, paths or a new goal."""
        attachment = "attachment" in arg
        key = "attachment" if attachment else "proposal"
        if set(arg) != {"uri", "version", "offer", key}:
            raise RpcError(-32602, "choose a proposal from a saved preview")
        if (not self.docs.health() or not self.fresh(doc, full=True)
                or not doc.offer or doc.offer[0] != arg["offer"]):
            raise RpcError(-32801, "repair expired, request a fresh preview")
        _, result = doc.offer
        proposal = result.resolve(arg[key], doc.inputs.identity, attachment=attachment)
        identity = doc.inputs.identity
        self.invalidate(doc)
        return dict(uri=doc.uri, version=doc.version, opened=doc.opened, command="resolveRepair",
                    inputs=identity, report=dict(approved=False, proposal=proposal.key, attachment=attachment,
                    source_sha256=digest(doc.text.encode()), proposed_sha256=digest(proposal.text.encode()),
                    goal_sha256=result.goal.identity, text=proposal.text))

    async def execute(self, request, params):
        args = params.get("arguments")
        name = COMMANDS.get(params["command"])
        if not name or not isinstance(args, list) or len(args) != 1 or type(args[0]) is not dict:
            raise RpcError(-32602, "expected a supported command and one input selection")
        arg = args[0]
        doc = self.docs.get(arg["uri"])
        version = arg["version"]
        if type(version) is not int or version != doc.version:
            raise RpcError(-32801, "requested version is no longer open")
        if name == "resolveRepair":
            return self.resolve(doc, arg)
        self.invalidate(doc)
        doc.publish(self.send)
        arg = arg.copy()
        generate = arg.pop("generate", False) if name == "repair" else False
        transport = arg.pop("transport", False) if name == "repair" else False
        selection = (Request.parse(arg) if name == "impact"
                     else Selection.parse(self.runner.review, name, arg))
        # Undo can restore the saved bytes without a didSave notification.
        # Runner.capture always compares the exact text with the disk file.
        if not selection.source.is_file():
            raise RpcError(-32602, "save the document before verification")
        reservation = doc.ledger.serial
        await self.docs.ready(doc, version)
        if not self.docs.health() or doc.ledger.serial != reservation:
            raise RpcError(-32801, "request superseded during analysis")
        data = (Impact.capture(self.runner, selection, self.docs.opened)
                if name == "impact" else self.runner.capture(selection, doc.text))
        doc.inputs = data

        def observed():
            return Context(doc.uri, doc.opened, doc.version, self.docs.epoch, request, name, data.identity)

        ticket = doc.ledger.begin(observed())
        try:
            if name in ("impact", "repair"):
                async with self.preview_slot:
                    if not self.fresh(doc):
                        raise RpcError(-32801, "inputs changed before preview")
                    if name == "impact":
                        forecast = await data.predict(self.runner, self.docs.queue)
                    else:
                        offer = await preview(self.docs.queue, self.runner, data,
                                              generate=generate, transport=transport)
            comparison = None
            if name != "repair" and (name != "impact" or selection.replay):
                async with self.slot:
                    if not self.fresh(doc):
                        raise RpcError(-32801, "inputs changed before replay")
                    if name == "impact":
                        comparison = await data.compare(self.runner, forecast)
                    else:
                        result = await self.runner.run(data)
            # No await from the last read through commit and response.
            if (not self.docs.current(doc, version) or not self.docs.health()
                    or self.pending.get(request) is not asyncio.current_task()
                    or not self.fresh(doc, full=True)
                    or not doc.ledger.current(ticket, observed())):
                raise RpcError(-32801, "inputs or request changed during review")
            if name == "impact":
                # No lasting badge, edit offer or packet. End this ticket now.
                doc.ledger.invalidate()
                doc.inputs = None
                notes = forecast["notes"] + (comparison["notes"] if comparison else [])
                return dict(uri=doc.uri, version=version, opened=doc.opened, command=name,
                            inputs=data.identity, report=dict(approved=False, notes=notes,
                            source_sha256=digest(doc.text.encode()), forecast=forecast, comparison=comparison))
            if name == "repair":
                key = secrets.token_hex(24)
                doc.offer = key, offer
                doc.offer_request = request
                return dict(uri=doc.uri, version=version, opened=doc.opened, command=name,
                            inputs=data.identity, offer=key, watched=[str(f) for f in data.files],
                            report=offer.describe())
            if not doc.ledger.deliver(ticket, observed(), result.report):
                raise RpcError(-32801, "unexpected verification result")
            result.write(selection)
            doc.publish(self.send)
            return {"uri": doc.uri, "version": version, "opened": doc.opened, "serial": ticket.serial,
                    "request": request, "command": name, "inputs": data.identity, "report": result.report}
        except BaseException:
            if doc.ledger.ticket == ticket:
                doc.ledger.invalidate()
                doc.inputs = doc.offer = doc.offer_request = None
                doc.publish(self.send)
            raise

    async def request(self, request, method, params):
        if not self.initialized:
            if method != "initialize":
                raise RpcError(-32002, "initialize first")
            self.initialized = True
            package = tomllib.loads(self.runner.review.sources["lakefile.toml"].decode())
            return {"capabilities": CAPABILITIES,
                    "serverInfo": {"name": package["name"], "version": package["version"]}}
        if self.shutdown:
            raise RpcError(-32600, "server is shutting down")
        if method == "shutdown":
            self.shutdown = True
            for doc in self.docs.opened.values():
                self.invalidate(doc)
            return None
        if method == "workspace/executeCommand":
            return await self.execute(request, params)
        if method not in QUERIES:
            raise RpcError(-32601, "method not found")
        doc = self.docs.get(params["textDocument"]["uri"])
        self.docs.health()
        view = await self.docs.ready(doc, doc.version)
        if method == "textDocument/documentSymbol":
            return view.symbols()
        pos = params["position"]
        if method == "textDocument/definition":
            return view.definition(pos, doc.uri)
        if method == "textDocument/completion":
            return view.completions(pos)
        self.fresh(doc, full=True)
        return view.hover(pos, doc.ledger.report)

    async def respond(self, request, method, params):
        try:
            result = await self.request(request, method, params)
            response = {"id": request, "result": result}
        except RpcError as exc:
            response = failure(request, exc.code, str(exc))
        except (ReviewError, ValueError, KeyError, TypeError, OSError) as exc:
            response = failure(request, -32602, str(exc))
        except Exception as exc:
            response = failure(request, -32603, f"worker failure. {exc}")
        if self.pending.get(request) is asyncio.current_task():
            del self.pending[request]
            self.send(response)

    async def serve(self, messages):
        monitor = asyncio.create_task(self.monitor())
        try:
            async for message in messages:
                method, params = message["method"], message.get("params") or {}
                if method == "exit":
                    return 0 if self.shutdown else 1
                if "id" in message:
                    request = message["id"]
                    if request in self.pending:
                        self.cancel(request, -32600, "duplicate active request id")
                        continue
                    # A delivered offer can still be withdrawn, but a client
                    # can legally recycle its JSON-RPC id for unrelated work.
                    for doc in self.docs.opened.values():
                        if doc.offer_request == request:
                            doc.offer_request = None
                    if len(self.tasks) >= 64:
                        self.send(failure(request, -32600, "too many simultaneous requests"))
                        continue
                    task = asyncio.create_task(self.respond(request, method, params))
                    self.pending[request] = task
                    self.tasks.add(task)
                    task.add_done_callback(self.tasks.discard)
                    # Reserve the document and version before later notifications.
                    await asyncio.sleep(0)
                elif self.initialized and not self.shutdown:
                    try:
                        self.notify(method, params)
                    except (KeyError, TypeError, ValueError, RpcError) as exc:
                        print(f"Ignored invalid {method}. {exc}", file=sys.stderr)
            return 0 if self.shutdown else 1
        finally:
            monitor.cancel()
            for task in self.pending.values():
                task.cancel()
            self.pending.clear()
            await asyncio.gather(monitor, *self.tasks, return_exceptions=True)
            await self.docs.stop()
