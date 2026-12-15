"""Full document synchronization. Keep advisory analysis independent of proof tasks."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass, field

from frontend import Analyzer
from repair.service import Preview
from replay import PLAN_LIMIT
from server.lifetime import Ledger
from server.navigation import View
from server.protocol import RpcError
from server.submission import Inputs


@dataclass
class Document:
    uri: str
    opened: int
    version: int
    text: str
    view: View | None = None
    analysis: asyncio.Task | None = None
    ledger: Ledger = field(default_factory=Ledger)
    inputs: Inputs | None = None
    offer: tuple[str, Preview] | None = None

    def publish(self, send):
        errors = self.view.diagnostics(self.ledger.report) if self.view else []
        for diagnostic in errors:
            diagnostic["data"]["version"] = self.version
        send({"method": "textDocument/publishDiagnostics",
              "params": {"uri": self.uri, "version": self.version, "diagnostics": errors}})


class Documents:
    def __init__(self, analyzer: Analyzer, send, invalidate):
        self.analyzer = analyzer
        self.send, self.invalidate = send, invalidate
        self.opened: dict[str, Document] = {}
        self.count = 0
        self.epoch = 0
        self.worker = None
        self.tasks = set()
        self.stopping = False

    def get(self, uri):
        if uri not in self.opened:
            raise RpcError(-32602, "document is not open")
        return self.opened[uri]

    def current(self, doc, version):
        return self.opened.get(doc.uri) is doc and doc.version == version

    def close(self, uri):
        if doc := self.opened.pop(uri, None):
            self.invalidate(doc)
            doc.view = None
            doc.publish(self.send)

    def notify(self, method, params):
        item = params["textDocument"]
        uri = item["uri"]
        if type(uri) is not str:
            raise ValueError("invalid document URI")
        if method == "textDocument/didClose":
            self.close(uri)
            return
        if method == "textDocument/didOpen":
            self.close(uri)
            if len(self.opened) >= 32:
                raise ValueError("at most 32 open documents")
            text, version = item["text"], item["version"]
            self.count += 1
            doc = Document(uri, self.count, version, text)
        else:
            doc = self.get(uri)
            if method == "textDocument/didSave":
                if "text" in params and params["text"] != doc.text:
                    self.close(uri)
                    raise ValueError("save differs from the synchronized buffer, reopen the file")
                return
            self.invalidate(doc)
            changes = params.get("contentChanges")
            version = item.get("version")
            if (type(version) is not int or version <= doc.version or not isinstance(changes, list)
                    or len(changes) != 1 or not isinstance(changes[0], dict) or "range" in changes[0]):
                self.close(uri)
                raise ValueError("expected an increasing version and one full replacement, reopen the file")
            text = changes[0].get("text")
        if type(text) is not str or type(version) is not int:
            self.close(uri)
            raise ValueError("invalid document")
        doc.text, doc.version, doc.view = text, version, None
        self.opened[uri] = doc
        doc.publish(self.send)
        self.schedule(doc)

    def schedule(self, doc):
        if doc.analysis is None or doc.analysis.done():
            doc.analysis = asyncio.create_task(self._refresh(doc))
            self.tasks.add(doc.analysis)
            doc.analysis.add_done_callback(self.tasks.discard)

    async def _refresh(self, doc):
        # Coalesce edits while another document owns the worker. A stale
        # response is discarded even when a later undo restores every byte.
        while self.opened.get(doc.uri) is doc and not self.stopping:
            version, text = doc.version, doc.text
            try:
                size = len(text.encode("utf-8"))
                source = text if size <= PLAN_LIMIT else "x" * (PLAN_LIMIT + 1)
                data = await self.analyzer.query(source)
            except (ValueError, RuntimeError, OSError, KeyError) as exc:
                self.health()
                if not self.current(doc, version):
                    continue
                self.send({"method": "window/logMessage",
                           "params": {"type": 1, "message": f"Analysis failed. {exc}"}})
                return
            if self.current(doc, version):
                self.health()
                doc.view = View(text if size <= PLAN_LIMIT else "", data)
                doc.publish(self.send)
                return

    async def ready(self, doc, version):
        if doc.view is None:
            self.schedule(doc)
            await asyncio.shield(doc.analysis)
        if not self.current(doc, version) or not doc.view:
            raise RpcError(-32801, "analysis was superseded")
        return doc.view

    def health(self):
        proc = self.analyzer.worker
        if self.worker is not None and (proc is not self.worker or proc.returncode is not None):
            self.epoch += 1
            for doc in self.opened.values():
                self.invalidate(doc)
                doc.view = None
                doc.publish(self.send)
            self.worker = None
        if proc and proc.returncode is None:
            self.worker = proc
        elif proc:
            self.analyzer.worker = None
        return self.worker is not None

    async def stop(self):
        self.stopping = True
        for task in self.tasks:
            task.cancel()
        await asyncio.gather(*self.tasks, return_exceptions=True)
        await self.analyzer.close()
