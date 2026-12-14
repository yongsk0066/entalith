# Security and trust

Entalith is experimental. There is no supported release or operational guarantee. Treat a false acceptance, a mismatch between a statement and its target, or an omitted assumption as a correctness issue even if every tool exits successfully.

Keep sensitive reports out of public issues. Use a private maintainer channel when one is available. Share the smallest synthetic example, expected and observed decisions, target identity and tool versions. Omit credentials, original imagery and decoded messages.

The research examples run compilers and ordinary programs. Run them only with reviewed inputs and toolchains. They provide no isolation for hostile projects, build scripts or proof extensions.

## Current replay boundary

Only the candidate plan bytes are treated as untrusted input to [the launcher](tools/replay.py). Use a checkout you trust and select the challenge independently of the plan. Review the [source lock](review/inputs.toml), [rule registrations](review/challenges.toml), the definitions behind the goal and the stated scope. The reviewer is responsible for the intended interpretation. The launcher checks for changed files against that lock. A party replacing both the launcher and the review can change the policy. The digests supply no authentication.

The launcher builds from verified source bytes in a temporary directory, using the pinned Lean revision and no existing project build outputs. Upstream cases read only selected, digest-checked files from an explicitly supplied Git repository. The plan cannot supply a module path or Lean text to elaborate. Only registered theorems with closed signatures can enter the derivation. The internal JSON request to [the coordinator](audit/Main.lean) is trusted. Never use that entry point to process a submitted request directly.

The auditor traverses the selected definitions and applied rules, rejects unsafe or partial dependencies and permits only `propext` and `Quot.sound` as logical axioms. It rebuilds the reachable declarations in a fresh Lean kernel, then checks the steps and any complete root. The term at the root must have the proposition chosen by the reviewer. An open plan can have a checked prefix. Only a completed approval applies to the goal. A saved report confers no authority.

This workflow trusts the host, Python, Git for retrieving inputs, the launcher, the auditor, the approved sources and the installed Lean distribution, including its libraries, compiler and kernel. It will execute reviewed Lean code. A revision check alone cannot authenticate an installation. There is no sandbox for other people's repositories or hostile toolchains, no verified parser and no resource isolation. Plan size limits and subprocess timeouts limit some failure modes. They do not make the launcher a public service.

## Approval of program behavior

A reviewer fixes the intended statement, definitions, permitted axioms and target independently of proof search. Check the actual statement and its transitive dependencies before accepting its proof. A solver log, an artifact digest and a successful build answer different questions. Each can accompany a proof. None supplies a missing implication.

Check the source model, compiled module and individual call separately. Record how a module was decoded, how its memory was initialized and what the host may change. Require a link from the checked input and witness to the returned result. Keep sensor assumptions visible in the final claim.

An unresolved obligation, unsupported instruction, exhausted evaluation budget or stale dependency blocks strict approval. Report the reason. A counterexample needs a replay in the claimed semantics.

## Proposed audit inputs

A release reviewer supplies the root challenge, approved rule and definition set, environment lock and policy independently. Treat submitted plans, proof references, session identifiers and status fields as untrusted. Resolve all reachable dependencies and reconstruct the reviewed conclusion in a controlled checker. Reject malformed receipts, unapproved imports, proof holes and unaccounted axioms. Report exhausted checking resources as unresolved. A package must never execute its own tactics, plugins or build scripts during strict replay.

The [change matrix](docs/ARCHITECTURE.md#what-can-change-independently) specifies when previous work is only a candidate. A clean replay disagreement disables incremental approval until resolved. This is a requirement for portable bundles and incremental replay. The present implementation rebuilds reviewed inputs and supports neither feature.
