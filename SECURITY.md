# Security and trust

Entalith is experimental. There is no supported release or operational guarantee. Treat a false acceptance, a mismatch between a statement and its target, or an omitted assumption as a correctness issue even if every tool exits successfully.

Keep sensitive reports out of public issues. Use a private maintainer channel when one is available. Share the smallest synthetic example, expected and observed decisions, target identity and tool versions. Omit credentials, original imagery and decoded messages.

The research examples run compilers and ordinary programs. Run them only with reviewed inputs and toolchains. They provide no isolation for hostile projects, build scripts or proof extensions.

## Proposed approval boundary

A reviewer fixes the intended statement, definitions, permitted axioms and target independently of proof search. Check the actual statement and its transitive dependencies before accepting its proof. A solver log, an artifact digest and a successful build answer different questions. Each can accompany a proof. None supplies a missing implication.

Check the source model, compiled module and individual call separately. Record how a module was decoded, how its memory was initialized and what the host may change. Require a link from the checked input and witness to the returned result. Keep sensor assumptions visible in the final claim.

An unresolved obligation, unsupported instruction, exhausted evaluation budget or stale dependency blocks strict approval. Report the reason. A counterexample needs a replay in the claimed semantics.

## Proposed audit inputs

A release reviewer supplies the root challenge, approved rule and definition set, environment lock and policy independently. Treat submitted plans, proof references, session identifiers and status fields as untrusted. Resolve all reachable dependencies and reconstruct the reviewed conclusion in a controlled checker. Reject malformed receipts, unapproved imports, proof holes and unaccounted axioms. Report exhausted checking resources as unresolved. A package must never execute its own tactics, plugins or build scripts during strict replay.

The [change matrix](docs/ARCHITECTURE.md#what-can-change-independently) specifies when previous work is only a candidate. A clean replay disagreement disables incremental approval until resolved. This is a requirement for the future auditor. Today's experiments run reviewed code directly.
