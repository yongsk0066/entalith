"""Full document synchronization. Keep advisory analysis independent of proof tasks."""
from __future__ import annotations

from dataclasses import dataclass, field

from frontend import Analyzer
from repair.service import Preview
from replay import PLAN_LIMIT
from server.impact import Impact
from server.lifetime import Ledger
from server.navigation import View
from server.protocol import RpcError
from server.scheduler import AnalysisQueue, Job
from server.submission import Inputs


@dataclass
class Document:
    uri: str
    opened: int
    version: int
    text: str
    view: View | None = None
    analysis: Job | None = None
    synchronized: bool = True
    ledger: Ledger = field(default_factory=Ledger)
    inputs: Inputs | Impact | None = None
    offer: tuple[str, Preview] | None = None
    offer_request: str | int | None = None

    def publish(self, send):
        errors = self.view.diagnostics(self.ledger.report) if self.view else []
        for diagnostic in errors:
            diagnostic["data"]["version"] = self.version
        send({"method": "textDocument/publishDiagnostics",
              "params": {"uri": self.uri, "version": self.version, "diagnostics": errors}})


class Documents:
    def __init__(self, analyzer: Analyzer, send, invalidate):
        self.analyzer = analyzer
        self.queue = AnalysisQueue(analyzer)
        self.send, self.invalidate = send, invalidate
        self.opened: dict[str, Document] = {}
        self.count = 0
        self.epoch = 0
        self.worker = None

    def get(self, uri):
        if uri not in self.opened:
            raise RpcError(-32602, "document is not open")
        return self.opened[uri]

    def current(self, doc, version):
        return self.opened.get(doc.uri) is doc and doc.version == version and doc.synchronized

    def close(self, uri):
        if doc := self.opened.pop(uri, None):
            self.queue.drop(doc.opened)
            # The scheduled action closes over this document and its text.
            doc.analysis = None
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
                    self.invalidate(doc)
                    self.queue.drop(doc.opened)
                    doc.analysis = None
                    doc.synchronized, doc.view = False, None
                    doc.publish(self.send)
                    raise ValueError("save differs from buffer, send a new full replacement or reopen")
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
        doc.synchronized = True
        self.opened[uri] = doc
        doc.publish(self.send)
        self.schedule(doc)

    def schedule(self, doc):
        version, text = doc.version, doc.text
        doc.analysis = self.queue.submit(doc.opened, lambda: self._refresh(doc, version, text))

    async def _refresh(self, doc, version, text):
        try:
            size = len(text.encode("utf-8"))
            source = text if size <= PLAN_LIMIT else "x" * (PLAN_LIMIT + 1)
            data = await self.analyzer.query(source, compact=True)
            if self.health() and self.current(doc, version):
                doc.view = View(text if size <= PLAN_LIMIT else "", data)
                doc.publish(self.send)
        except (ValueError, RuntimeError, OSError, KeyError, TypeError) as exc:
            self.health()
            if self.current(doc, version):
                self.send({"method": "window/logMessage",
                           "params": {"type": 1, "message": f"Analysis failed. {exc}"}})

    async def ready(self, doc, version):
        if not doc.synchronized:
            raise RpcError(-32801, "save differs from buffer, send a new full replacement or reopen")
        if doc.view is None:
            if doc.analysis is None or doc.analysis.reply.done():
                self.schedule(doc)
            await doc.analysis.foreground()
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
        await self.queue.close()
