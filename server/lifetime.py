"""Delivery is a one-shot operation. No result can authorize another request."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Context:
    uri: str
    opened: int
    version: int
    worker: int
    request: int | str
    command: str
    inputs: str


@dataclass(frozen=True, slots=True)
class Ticket:
    serial: int
    context: Context


def agrees(command: str, report: dict) -> bool:
    """Check the verdict vocabulary even when the process returned success."""
    if report.get("mode") != command or type(report.get("code")) is not int:
        return False
    code = report["code"]
    outcome = report.get("status")
    if code == 0:
        return ((command, outcome) in {("verify", "ACCEPTED"), ("audit", "AUDITED"),
                                       ("check", "TYPED")}
                and report.get("approved") is (command != "check"))
    return (report.get("approved") is False and
            {1: "REJECTED", 2: "OPEN", 3: "INVALID"}.get(code, "") == outcome and bool(outcome))


class Ledger:
    """One document lifetime. See experiments/editor/Delivery.lean."""

    def __init__(self):
        self.serial = 0
        self.ticket: Ticket | None = None
        self.report: dict | None = None

    def invalidate(self):
        self.serial += 1
        self.ticket = self.report = None

    def begin(self, context: Context) -> Ticket:
        self.invalidate()
        self.ticket = Ticket(self.serial, context)
        return self.ticket

    def current(self, ticket: Ticket, observed: Context) -> bool:
        return self.ticket == ticket and ticket.context == observed

    def deliver(self, ticket: Ticket, observed: Context, report: dict) -> bool:
        if (self.report is not None or not self.current(ticket, observed)
                or not agrees(ticket.context.command, report)):
            return False
        self.report = report
        return True
