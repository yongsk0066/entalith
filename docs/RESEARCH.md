# Research questions and comparisons

**Hypothesis.** A bounded search can certify a projected result without enumerating every hidden variable if its remaining regions carry checkable summaries. Entalith should make the cost of building, checking and maintaining these summaries visible.

## A test that could change the design

Use the same finite recovery model, branch identities, observation errors, parser and output equivalence for each method. Pause after one branch, change the exposure and repeat with a deliberately stale witness. Include conflicting singletons, an empty feasible set and a loose outer approximation. Test two different codewords that parse to the same bytes.

1. Write the complete composition directly in Lean with the same statements and axioms. Use the existing [upstream cover](QRISTAL.md) as the starting point.
2. For each proposed payload p, supply a feasible witness and independently refute the existence of a feasible output different from p. Account for the correctness of the constraint encoding.
3. Combine per-branch evidence and upper bounds in the proposed language. Allow search to stop early only if the summaries cover every unfinished branch relevant to the answer.

Keep the original component-only checks as a diagnostic control. A stronger specification can catch more errors regardless of the language. Compare methods 1–3 on equal claims and include every external assumption.

Report wrong confirmations, correct decisions, unknowns, unsupported inputs, proof search and replay cost, memory, witness size and rechecking after a changed branch. Count handwritten definitions and supporting proof code along with surface syntax. For device experiments, separate witness generation from checking and compare the same ordered inputs and build under matching budgets. A method that always abstains has no incorrect confirmations.

If the direct exclusion proof is smaller and equally reusable, support it as an alternative certificate. If the surface merely renames Lean declarations and leaves all integration work unchanged, the language design still needs work.

## Initial comparison

**0.0.1.** The [common-goal measurements](VALIDATION-001.md#same-result-through-different-proofs) favor direct Lean on one metric, the number of distinct declarations required for the proof. All five complete routes establish the same root with the same logical axiom set. A plan edit can replace the incomplete split with exclusion while retaining its witness. The tested exclusion lemma was supplied in advance. Its authoring cost belongs in any future comparison.

The [sharp bounds](SEMANTICS.md#what-the-bounds-determine) isolate one source of precision loss. When every intermediate feasible set is possible, no sound decision based solely on the two endpoints can improve the stated tests for uniqueness, conflict and emptiness. An operational search can supply more information, for example a constraint excluding a rival from the upper set. Measure how often that extra constraint restores a decision, the work to check it and the number of exposed assumptions.

The sensor example reuses the same projection law with a different data type and observation function. It is a mathematical control only. The [typed resolver](LANGUAGE.md#reviewed-specializations) handles registered specializations. New root definitions still require Lean. There is no user-time result, automatic proof reuse or independent crate comparison yet.

**0.1.0.** In the [paired study](../experiments/authoring/README.md), both routes established 12 of 20 submitted results. They refused or left open the other eight. Explicit Entalith required more line edits to add a branch. Expanding a proof over the branch list removed repeated linking steps. Renewing two witnesses still took two edits on both routes. The [public-observation theorem](SEMANTICS.md#public-observations) restored all four true answers missed by the raw-first strategy in the 128-case one-bit comparison. This is a precision gain from the library, available to both languages. A second [two-branch enumeration](VALIDATION.md#precision-of-the-proof-route) found 16 true goals that require accounting for an empty alternative. The [union proof](SEMANTICS.md#public-observations) now admits these cases and refutes uniqueness without a feasible sample.

The [checksum exercise](../experiments/checksum/README.md) applies the same rules to a partial checksum, with an observed program boundary checked by finite enumeration. It was selected after inspecting which bits were recoverable. It is outside the paired edit study and does not qualify as an independent crate.

**0.2.0.** A user can specify a [finite trace](LANGUAGE.md#write-an-execution-trace) on a previously unregistered module. Two compiled field exports also support a universal rule for repeated calls. The [join study](../experiments/execution/README.md#branch-joins) measures reconstruction cost and a precision loss. The [edit study](../experiments/execution/README.md#editing-a-trace) distinguishes exact state reuse, recomputation and stale evidence. A new source language, compiler or ABI still needs an interpretation and a checked link.

**0.3.0.** The [editor study](../experiments/editor/README.md) distinguishes navigation, assembly, type checking, a kernel-checked prefix and full approval. The same checksum reading supports another witness. The same required observations distinguish [two unregistered implementations](../experiments/editor/flag/README.md). A reviewer can reconstruct the evidence after both editors have exited. Repeated automated runs test behavior and latency under these edits. They cannot establish how quickly a person can identify or repair an unfamiliar defect.

**0.4.0.** The [matched repair study](../experiments/repair/README.md) holds the claim fixed across scripted edits. Two clients each offered 23 proposals including retries. Every distinct alternative verified on the matching source. Two changes required abstention in all three arms. The study measures prescribed proof lines and recovery operations. A separate [storage example](../experiments/repair/README.md#a-missing-byte-in-two-formats) uses a new model and three-bit observation outside the registered challenges. [Independent user trials](#authoring-and-repair) remain open. Retain the [application caller](ROADMAP.md#05--cross-the-application-boundary) as a separate test of the implementation link.

**0.5.0.** A [paused search](SAMPLING.md) can establish a byte before ruling on every world. The [matched experiment](../experiments/sampling/README.md) separates loss from an imprecise summary from loss due to missing lower evidence. The exact control keeps the same witness and recovers all 144 true unique cases. Preserving the direction of rounding recovers 35 of the 42 confirmations lost by the symmetric screen. This is a secondary comparison on the original grid. Early proofs use fewer reservations than the complete history. Direct exclusion needs less source and a smaller packet here. No speed advantage or reduction in human effort follows from a lower credit count.

**0.6.0.** [Repeated reviews](https://github.com/yongsk0066/entalith/blob/v0.6.0/experiments/session/README.md#successive-reviews) measure cumulative response time, including the initial build. [A five-layout decoder](../experiments/session/README.md#five-layouts-one-answer) admits a contract and an independently replayable counterexample to a stronger claim after one edit. The [first caller probes](https://github.com/yongsk0066/entalith/blob/v0.6.0/experiments/callers/README.md) narrow two statements about real functions. The inputs remain synthetic. Distinguish compiler work saved from proof reuse, an independently chosen goal from an independent human user, and a replayed return from uniqueness.

**0.7.0.** [Change a shared proof](../experiments/projects/README.md), compare fresh reconstruction against predicted effects and time variants that share different parts of the work. Include transfer in the edit totals and time a fresh audit separately. A [converse for separating views](../experiments/projects/README.md#when-do-the-answers-recover-the-shared-fact) explains when independent answers suffice for a shared claim. [Losing one checksum bit](../experiments/checksum/README.md#recover-two-fields) can leave just one field determined. [Two actual caller returns](../experiments/callers/README.md) now have mathematical checks tied to captured values. [The independent application procedure](../experiments/projects/AUTHORING.md) fixes the selection, allowed assistance, stopping rules and primary metric before the next study. No external-author result has been collected here.

**0.8.0.** The [first independent comparison](../experiments/application/EFFORT.md) measured the interval from change disclosure to a correct decision with the recipient. The held-out changes took longer at the median in both domains through Entalith. The same author used both routes and had seen one version of a task on the second route. A separate [extension](CODEBOOK.md) checks a stronger claim without changing Core. Keep these results distinct.

**0.9.0.** A [proof about a change](CHANGE.md) can reuse agreement without retaining a witness. [The 0.8 reconstruction](../experiments/maintenance/COSTS.md#what-was-already-possible) shows why a better witness alone cannot explain maintenance cost. On the project changes, [earlier-packet lookup](../experiments/projects/README.md#what-paid-for-itself) saved work but missed the timing threshold. [Forecast errors](../experiments/projects/README.md#predict-before-checking) expose the cost of tracking only module-level dependencies. Measure proof search, validation and independent receipt separately.

## Prior work and what to reuse

| Question | Reference | Consequence for this study |
| --- | --- | --- |
| Can multiple provers or verification modes share a frontend? | [Why3](https://why3.org/) and [Loom](https://github.com/verse-lab/loom) | Compare authoring and reuse on identical obligations |
| Can witnesses be connected to verified checkers? | [A Framework for the Verification of Certifying Computations](https://arxiv.org/abs/1301.7462) | Include implementation refinement in the baseline |
| How do we enclose uncertain inputs? | [Jaulin and Walter on set inversion](https://www.sciencedirect.com/science/article/abs/pii/0005109893901064) | Inner and outer sets have substantial precedent |
| How do we certify projected solutions? | [Projected enumeration in VeriPB](https://aoertel.de/publications/2026-certifying-enumeration-and-maybe-counting/) and [VeriPB](https://veripb.org/) | Compare certificates preserving just the variables that determine the requested result |
| Can a Rust translation serve as the subject? | [hax manual](https://pereq.dev/hax/manual/) and [Anneal trust model](https://github.com/google/anneal/blob/f0489d845663878455604fc70e83fcebf484de7a/docs/trust-model.md) | Record MIR capture settings, translation assumptions, library models and build differences |
| Can we reuse an execution semantics? | [WebAssembly execution](https://webassembly.github.io/spec/core/exec/modules.html), [Lean Wasm](https://github.com/plum-umd/lean-wasm) and [Lean vcgen](https://lean-lang.org/doc/reference/4.36.0/releases/v4.35.0/) | Evaluate the observed integer fragment first. The Lean Wasm project reports a 4.27.0 pin. Compatibility with 4.36.0 remains open |
| How do we check statement identity? | [Validating a Lean Proof](https://lean-lang.org/doc/reference/4.36.0/ValidatingProofs/) and [Anneal threat model](https://github.com/google/anneal/blob/f0489d845663878455604fc70e83fcebf484de7a/THREAT_MODEL.md) | Independently review the intended declaration, all definitions it depends on and any trust waivers |

The [reuse study](REUSE.md) tests three additional distinctions.

- **Building and proving.** [Build Systems à la Carte](https://www.microsoft.com/en-us/research/publication/build-systems-la-carte/) separates scheduling from rebuilding. [Fine-grained verification caching](https://www.microsoft.com/en-us/research/publication/fine-grained-caching-verification-results/) motivates measuring which verification work an edit avoids. Record these costs separately and still check the selected closure in a fresh environment, as in [LeanChecker](https://github.com/leanprover/lean4/blob/v4.36.0/src/LeanChecker.lean#L38-L40).
- **Finding and validating candidates.** Compare [ordered dependency reads in rustc](https://rustc-dev-guide.rust-lang.org/queries/incremental-compilation-in-detail.html) and [obsolete proof attempts in Why3](https://why3.org/doc/manpages.html). Keep detached evidence for repair. Challenge the dependency graph with a changed lookup order and an unchanged printed verdict. Only a checked derivation at the current goal can justify a new approval.
- **Serving and checking.** Compare [rust-analyzer snapshots](https://rust-analyzer.github.io/book/contributing/architecture.html) and the [Lean server's worker boundaries](https://github.com/leanprover/lean4/blob/v4.36.0/src/Lean/Server/README.md). Test [LSP cancellation](https://microsoft.github.io/language-server-protocol/specifications/lsp/3.17/specification/#cancelRequest) separately from worker loss, stale delivery and independent verification.

This is a targeted comparison. Novelty remains open. A useful first research result would characterize which summaries preserve projected outputs under interruption, how the actual checker enforces the conditions and when the resulting evidence is smaller than direct exclusion.

## Backend adoption

The [bounded update](COMPARISON.md#one-bounded-computation) fixes the inputs, deterministic computation, failure representation and both contracts across routes. Direct Lean supplies the reference. Why3 returns task and solver data. Loom provides a checked local equivalence in its own environment. Only the direct and composed local proofs meet the current admission policy. The numbers do not rank the tools.

| Route | Required comparison | Reason to stop adoption |
| --- | --- | --- |
| Why3 | Compare direct WP and a summarized join. Review translation, driver output, transformed tasks and how each leaf returns to the root | Only a prover status returns or the encoding silently drops failure |
| Loom | Derive a local WP for state and error, compare it with the operational relation, change the error predicate | No adequacy argument, or the required dependency closure exceeds the chosen policy |
| Entalith with Lean | Use direct proof and checked reconstruction on identical inputs. Count custom rules, their proof cost and reuse on the next edit | More recurring work with no diagnostic or checking benefit |

The [three Rust translation trials](SOURCE.md) also leave the artifact contract open on those routes. If a route fails strict admission, record it as external or advisory with its assumptions. A solver can propose a witness for an independently proved checker. Report generation and checking separately. Upgrading Lean to accommodate an adapter requires replay of all existing inputs.

### Matched effort

**Proposed for S23.** Compare routes within each task separately. Freeze the [source assertion](SOURCE.md#one-assertion-across-three-routes) and ABI for one task and the [eight inputs and two error policies](COMPARISON.md#one-bounded-computation) for the other. Record the host, toolchains, common lemmas and resource limits before starting. Count installation and translation work separately from proof work.

1. Run each route once with the same supplied specification and no extra proof hints. Record the first blocked stage, any generated obligations and the result on the false contract where applicable.
2. Give each route the same two hours of author time for a second pass. Supply the same mathematical facts, including the table range invariant and a decreasing loop measure for the source task. Charge the time to encode them, adapt libraries, write correspondence proofs and repair errors. Log assistance and prior familiarity.
3. Record unsupported input, timeout, open proof, checked proof and policy exclusion separately. If changing a conversion or ABI enables a tool, report a separate variant and require a transfer proof to claim the original goal. Report target hardware and emulation separately for machine timings.

Compare recurring effort only for equivalent conclusions and accepted assumptions. A single developer's run can expose integration work. Replicate with another author before attributing a difference to the tool.

## Authoring and repair

The [first study](../experiments/application/README.md) used the interrupted decoder and a registry crate selected before the author saw the changes. For repetitions, freeze the cases, oracle, intended propositions, edits and assumptions before authoring. Retain failures and unsupported binaries. The [original protocol](../experiments/projects/AUTHORING.md) fixes wall time through independent reproduction as the primary recurring metric.

The [0.9 protocol](../experiments/maintenance/PROTOCOL.md) reserved two new packs for the [four-pair AI pilot](../experiments/maintenance/PILOT.md) and used the older tasks for the [machine controls](../experiments/maintenance/COSTS.md). The generation arm had longer author times on every one of eight edits. Its two small wins through independent reproduction depended on delivery or review. Disclosing an interruption matters here. A secondary finding in favor of explicit Entalith on joins disappears when both clocks start at prediction.

**Follow-up.** A changed equation can precede the lost premise by several rows. Both literal losses first differed at row 0. The proof depended on row 6 or 5 for the lost bit. The [new preview](../experiments/maintenance/DIAGNOSIS.md) explains both after the trial. Its effect on author or recipient time remains unmeasured. [Trying additional premises](../experiments/maintenance/DIAGNOSIS.md#what-would-an-extra-premise-buy) identifies ten minimal choices across the four losses. Each changes the question and would require a new justification from the program.

**Next test.** Give the author the changed program and measured table. Compare drafting a model by hand with reviewing a model change, the affected old premises and exact replay instructions together. Keep the recipient's question independent. Include an incorrect proposed premise as a control. Record whether the reviewer catches it and how long a justified correction takes. Separate those effects from installation and warm analyzer costs.

For the [human study](../experiments/maintenance/HUMAN.md), keep every published change for development. Reserve fresh, matched tasks for the comparison and counterbalance route and change order across authors. A participant who has seen an edit cannot supply a second unseen attempt at it. Use independent recipients and report human and AI cohorts separately. Before disclosure, fix the sample size, stopping rule, task mix, primary comparison, timeout handling and replication criterion per domain. State whether a public API listed by rustdoc qualifies without prose on the method. The [0.8 selection](../experiments/application/registry/README.md) accepted that case.

Require one complete issuer check and independent recipient replay on both routes. Prespecify any additional issuer audit as a separate arm. Record which process prepares the environment and whether the recipient needs to compile trusted auxiliary proofs. Report the all-in interval first. The [0.8 subtraction](../experiments/application/EFFORT.md#sensitivity-to-the-issuer-audit) shows the duration of the extra command. Its effect on the rest of the work remains unmeasured.

1. Author the same result directly in Lean and through Entalith with the same library lemmas. Include both the partition proof and the rival-exclusion proof where applicable. Keep the two factors separate when attributing savings to the language.
2. Add a second branch, replace a parser with one equivalent on the active domain, then change its behavior on one valid input. Change an unrelated lemma, a proof tactic, the artifact and the observation epoch independently. Run the [full change matrix](ARCHITECTURE.md#what-can-change-independently).
3. For each edit record the expected affected claims before running. Record actual affected claims, stale acceptances, avoidable rechecks, missing premises diagnosed, elapsed author time, touched definitions and handwritten proof and integration code. Separate one-time library work, per-target work and recurring edits. Include custom generators. Record generated volume separately.
4. Repeat cold and warm audits with identical inputs, resource limits and approved tools. Compare actual root statements, assumptions, decisions and counterexamples. Publish raw per-case counts and median times across at least five machine runs when claiming a timing improvement. Count timeouts. Do not treat repeated machine timings as independent user trials.
5. Report the first-time workflow separately from maintainer edits. Have an independent user attempt the recovery repair using only the public material. Record all assistance. A single participant demonstrates feasibility only.

### Compare the work through handoff

Start the clock at disclosure. Stop when the independent recipient has reproduced the correct scoped decision and identified the affected premise. Retain the [original intervals](../experiments/application/EFFORT.md#where-the-time-went) for author, transfer and recipient. Include waits, stale attempts, failures and inspection of generated edits. Record command durations within each interval and mark overlaps. Time outside commands can include queueing. It cannot measure reasoning time by itself.

| Comparison | Hold fixed | What it can tell us |
| --- | --- | --- |
| Direct Lean and Entalith from the CLI | Goals, library facts, allowed assumptions, observations and negative controls | Cost of authoring and checking explicit evidence |
| Each CLI with its usual editor | Same proof tasks and permitted automation | Contribution of navigation, diagnostics and preview |
| Optional generation on and off | Same editor, obligations and independent replay | Cost of finding, inspecting and correcting candidates |
| Old witness, transformed evidence and fresh construction | Same changed inputs and required statement | Whether retaining earlier work pays for validation and fallback |

Include a practical Lean editor baseline when evaluating the assisted workflow. Keep tool assistance specified by each arm distinct from outside help. Preserve both a repair and a loss of information in each domain. Report them separately so an inexpensive refusal cannot hide an expensive repair.

**Decision rule for [S23](ROADMAP.md#10--demonstrate-reuse-and-maintenance).** Require a repeatable reduction in the prespecified paired wall times through independent diagnosis in each domain. Show the individual pairs, uncertainty and participant counts. Failed, timed-out or externally assisted attempts cannot establish a saving. Report false approvals, abstentions and coverage, including unsupported inputs. Reject weaker guarantees. Show cumulative cost after each edit including setup, the break-even point if any and regressions in code size or trust. Treat line counts, machine timings and results on the published tasks as explanatory measures only.

### What remains after preparation

[Four disclosed changes](../experiments/handoff/README.md) now have paired command traces, complete input bindings and a deliberate wrong diagnosis. The [repeated comparison](../experiments/handoff/RESULTS.md) charges each reviewer for their own setup. Both tools can benefit. Copying known solutions leaves editing effort unmeasured.

The [separate author and recipient](../experiments/handoff/WALKTHROUGH.md) could follow the updated workflow in both domains. The [outside study rehearsal](../experiments/handoff/REHEARSAL.md) tests a different question. Can the instrument preserve each attempted judgment and its reasons through balanced assignment, interruptions and retries? Synthetic timings can exercise that instrument. The human comparison still requires independent registration, consent, new tasks and actual results.

## First decisions to challenge

- Can an independent user close a missing branch using a reviewed summary without changing Lean? If not, identify the missing operation before generalizing the grammar.
- Does the same summary retain precision on inputs with different codewords but identical parsed bytes? If not, compare direct exclusion before adding more summary forms.
- Can another crate specialize the same laws without a Core change? If not, isolate the domain-specific assumption and repeat the specialization test.
