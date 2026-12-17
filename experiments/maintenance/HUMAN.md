# Can outside maintainers finish sooner?

**Proposed human study. No recruitment or human results.** The [AI protocol](PROTOCOL.md) and the scripted editor comparison cannot answer this question. The design below gives a sample and an explicit way to find out whether that sample is large enough. Finalize it in a separate public registration before recruitment. Keep the task bodies sealed until each disclosure.

## Participants and tasks

Recruit an author and a separate recipient per pair from outside both projects. Require familiarity with reading Lean proofs and maintaining ordinary programs. Record prior use of the tools, professional experience, editor preference, hardware and orientation time. Exclude tool developers, case designers and anyone who has seen a reserved task. Keep roles fixed. Do not share participants across phases. Arrange consent, a way to withdraw and a plan for releasing only deidentified timings, synthetic sources and aggregate experience before enrolling anyone.

Use new programs linked to real calls in **each** domain. Make two fresh forms A and B per domain per cohort. Also reserve separate material for practice and feasibility. Each form has a baseline, a repair and a loss, both starting from its baseline. Freeze source, collection recipes, versioned interpretation, questions, stale controls, input sets, first affected premises, permitted assistance and answer keys by hash. Confirm the scopes and difficulty match in a separate dry run. Use the same evidence obligations, constructive kernel policy, library facts and explicit counterexample checker on both routes. A new program cannot select the question. The author and recipient must each reproduce the measurement link.

Before disclosing any version, publish separate commitments to the task set and to the exact study tools, instructions and dependencies. Give a separate coordinator the inventory and a way to check the installed versions before each block. Log and disclose differences without replacing a participant's earlier work.

Screen for shortcuts between forms. In the [AI pilot](PILOT.md#what-changed), row number alone separated all four join outcomes. Vary the mechanism of loss across forms. Within each domain include a repair and a loss sharing the first changed row, input count and edit size. Use neutral file and fork names. Check the order of actual outcomes against the assignment, including within each pair. Merely switching the fork names left the [pilot order predictable](PILOT.md#was-the-order-of-outcomes-balanced). Have the feasibility team try these shortcuts on different tasks before registration. Retain a separate record of excluded task designs and the reason for each exclusion.

## Separate assistance from language

| Arm | Tools available |
| --- | --- |
| LC | Direct Lean CLI and the common text editor without semantic assistance |
| LE | Direct Lean with ordinary Lean language service, diagnostics and navigation |
| EC | Entalith CLI, explicit evidence and the same plain editor |
| EE | Entalith with navigation and diagnostics, explicit evidence |
| EG | Same as EE with optional comparison, generation and repair |

**Feasibility.** Use 20 independent pairs, ten per domain. Each pair tries five different forms once. Randomly assign the ten [feasibility orders](human.py) within each domain. The first visits LC, LE, EE, EG and EC. The remaining orders rotate arm labels and include the reversals. Cross the five forms with the arms. Each arm visits each position twice and sees each form twice. At its two appearances, each arm and form combination has opposite first outcomes. Each position starts with a repair for five pairs and a loss for the other five. Each ordered pair of distinct arms occurs twice in consecutive blocks. The same holds for forms. Report paired LE vs LC, EE vs EC, EC vs LC, and EG vs EE. Capture unfamiliarity, timing spread by pair and form, failed tasks and fatigue. Use these data to check recruitment feasibility and sample sensitivity. Do not pool them with the main results.

**Primary comparison.** Compare EG with LE. Use the eight [orders](human.py) four times each for 32 new pairs. Randomly assign pairs to the schedule within experience strata. Every pair works in both domains and sees A and B exactly once per domain. Reverse the order of tools in the second domain. For each order use all four sequences of first outcomes once. With R for repair first and L for loss first, these are `RRLL`, `RLRL`, `LRLR` and `LLRR`. Provide rest between blocks. Schedule a separate replication with 32 further pairs, different cases, a separate coordinator and the same analysis.

**Check the assignment before disclosure.** The tools occur in order `LE EG EG LE` or `EG LE LE EG`. The earlier proposal used `RLLR` and `LRRL`, which tied the first outcome to the tool within every pair. With the revised orders each pair gets both first outcomes under each tool. At every position each domain, tool and form combination occurs twice with each first outcome. Within each domain 16 pairs see the same order on both tools and 16 see opposite orders. Report these groups separately alongside the full comparison.

Balance does not make later outcomes unpredictable. Knowing the first edit and that each block contains one of each kind would reveal the second. Even across domains, the second use of each tool reverses its first order. Withhold the assignment and answer key from participants. Record predictions before checks. Use separate single-edit tasks for the [diagnosis control](#what-counts-as-a-diagnosis), with no complementary edit in the same session. Report any use of the schedule as a cue.

## What counts as a diagnosis?

The [two pilot literal losses](DIAGNOSIS.md) first changed the same row but broke different dependencies. For each new form, separately record the first changed input fact, a premise used in the earlier proof and the effect on the selected conclusion. Accept a different valid proof or separating pair when it meets the same obligations. A changed row can be irrelevant. A surviving witness can coexist with a loss. Supply the scoring rubric to judges before disclosure. Have two judges score deidentified explanations independently, with tool labels withheld where possible. Resolve disagreements against the frozen models. Preserve both original scores.

To test reliance on advice, reserve a **separate** set of unseen cases. Give a recipient a correct candidate proof or pair with either a correct explanation or a plausible misattribution to a different earlier row. For example, select a row that changed first but cannot distinguish those inputs. Confirm that the pair still checks. Counterbalance the reports on different forms and allow the recipient to decline an unsupported diagnosis. Record both acceptance of a wrong explanation and rejection of a correct one, with time through a justified correction. Register this control separately before use. Keep its cases and times out of the five-arm comparison and both primary cohorts.

## Timing and stopping

- Use disclosure through the first correct, scoped recipient decision and explanation of the affected premise. Include retries and waiting. Keep delivery, inspection, compilation, collection, replay and overlapping intervals. Require the earlier proof to fail for the right reason. Require one issuer verification and a clean recipient replay, or the same checked conflicting inputs for a loss.
- Charge setup, orientation, first proof, model, tooling and library work separately and cumulatively after each edit. Report when the initial investment was actually recovered, including subsequent reversals. Collect touched declarations and accepted and discarded proposals. Keep generated, hand-edited and untouched evidence distinct.
- Cap each base at 120 minutes and each edit at 60. Retain capped times, wrong answers, unsupported cases, abstentions and assistance. Do not replace failed tasks. Record missingness and withdrawals without retaining withdrawn personal data. A missing, assisted or incomparable pair cannot score a win. Never count a quick refusal without a diagnosis.
- Stop the affected route on a false approval and report it. Close each cohort after its planned assignments. If recruitment fails or the protocol must change, report the incomplete result and register a new study before additional tasks. No stopping for a favorable interim result.

## What would count as a gain?

For this design a pair wins a domain when **both** changed decisions are correct and unassisted on each route, each is faster through EG and their sum falls by at least 10% from LE. A win requires comparable successful bases. Ties count against the proposed gain. Ten percent is a proposed practical difference for repeated edits. Ask maintainers about that choice before the final registration. It is independent of the [release criteria](../../docs/ROADMAP.md#10--demonstrate-reuse-and-maintenance).

Require at least 22 wins out of 32 in each domain in **both** cohorts, no false approvals, and lower median paired elapsed time for each change kind in each domain. Publish all individual elapsed differences, capped and uncapped outcomes, win counts, exact binomial intervals, setup totals, order effects and sensitivity to omitted forms and missing data. The unit is one pair. Analyze cohort and domain separately. A favorable result describes the registered tasks and recruited population.

Run `python3 -ISB experiments/maintenance/human.py` for the assignments and exact tail sums. Under a model of independent pairs with common win probability `p`, the chance of at least 22 wins is 0.025051 at `p = 0.5`, 0.644018 at 0.7 and 0.958912 at 0.8. At 0.8 in all four cells, subtracting the sum of the four failure probabilities from one gives a lower bound of 0.8356 for meeting the **count** criteria. It does not require independence between domains. It excludes the other criteria. Clustering, fatigue, unequal forms or withdrawal can invalidate that model. A study of this size can miss smaller effects. If feasibility suggests 0.7 is the effect worth detecting, 72 pairs per cohort would give about 0.9595 per cell at a cutoff of 44. Reassess the cost and power before freezing the main study. Report infeasibility openly.
