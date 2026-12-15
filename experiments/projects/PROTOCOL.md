# What has to be proved again?

A board reports two internal flags. One consumer needs the alarm and another needs the maintenance indicator. A second device supplies a separate heartbeat. Edit the alarm and ask exactly which proof still works. This is the prospective protocol for the [project study](../../docs/REUSE.md#recheck-a-project).

## Predictions

Use the ordered modules Board, Alarm, Service and Pulse, abbreviated B, A, S and P. The first exports a proof about its projection. A and S use that judgment through different views. P is independent. Make each change separately from the same initial handoff. All decisions, source locations, file membership and edge resolutions are fresh. The table predicts which modules need new proof construction or lose their derivation. A change in proof evidence counts even at an identical proposition. An altered source location by itself does not. Log a conservative extra invalidation separately from a miss.

| Edit | Expected affected modules | Required observation |
| --- | --- | --- |
| Repeat, relocate, reformat or add a comment | None | Retain the same proof with fresh locations and file identities where changed |
| Edit the alarm view and its question | A | Both uses of the board proof still type-check |
| Change a view only on paper | A | First divergent row, with no packet |
| Change the heartbeat and its question | P | Board and both consumers remain valid |
| Change Board's local view and question | B | The exported projection remains identical |
| Replace the board proof with a valid explicit witness | B A S | Recheck the new proof at the same statement |
| Submit an invalid witness | B A S | Locate the failed evidence and both dependent imports |
| Delete or rename the exported premise | B A S | Both consumers lose a named edge |
| Shadow a local declaration in Alarm | A | Duplicate name |
| Rename an import to an absent provider or export | A | Named lookup fails |
| Redirect to a different branch with the same displayed value | A | Structural type mismatch |
| Change Board's epoch and question only | B A S | Both old edges fail |
| Change a projection under the same names | B A S | Reject stale evidence or an inconsistent goal |
| Change all affected epochs together | B A S | Rebuild with new evidence |
| Add a branch in one consumer and update its goal | A | Preserve root coverage and premise order |
| Reverse the proof slots in that consumer | A | First mismatched slot |
| Create a cycle, duplicate module or export, missing file, escape or unsupported schema | Project | Reject before issuance |

Also compare separately approved reviews. An unused profile edit or addition should change global approval and spare the selected proof work. A change to a shared definition under the same names must invalidate its users. An indirect unapproved axiom behind the same theorem signature must fail policy. Exercise a tightened policy, toolchain skew and an absent dependency. Refuse earlier packets under a new review, including valid replacement proofs. Change fields in a proposed recipe without changing an input. A proposal must never decide a result or determine the independent goal.

Keep the [other matrix rows](../../docs/ARCHITECTURE.md#what-can-change-independently) in their real profiles. Exercise changes to image, ABI, memory, screen, credit, exposure and review conditions. These are cold controls. Count no cross-profile reuse for them.

## Comparisons

1. Replay each case with a proposed previous recipe and from the current sources alone, including unaffected roots. Compare reports, first failing premise, statement and dependency lists, assumptions, ordered evidence, locations and successful packet bytes. Replay successful handoffs with the reviewer files alone, and with independently supplied source. Test an old packet after each binding change. Require zero missed invalidations, false approvals or unexplained differences. Publish first failures and excess work.
2. Compare a strictly decoded observation goal against the four-profile path and separately written Lean propositions. Include duplicate keys, defaults, types, widths, bit order, invalid bytes, trailing data and bounds. Record the exact staged, loaded and linked module sets. Compare isolated and aggregate builds after unrelated and shared edits.
3. Time five paired rounds. Rotate order and use the same machine, review, installed toolchain and inputs. For a recipient include a fresh process and source build. Measure a known batch separately. For successive edits start with the original, then reformat Board, change Alarm, break a binding, replace the proof, change the epoch together and restore the original. Each edit starts from the declared base. Supply the initial packet where permitted. Charge capture, validation, compilation, transfer, lookup, proof construction, kernel work, storage and issuance. Report cumulative time after each request, median, nearest-rank p95, preparation, peak memory with its scope and any failures. Report savings from shared terms separately from proposed recipes and compiler products. Require lower paired median and faster total time in at least four of five pairs before recommending a faster path. Never skip auditing a dependency to meet a timing target.

Do not infer [S21](../../docs/ROADMAP.md#10--demonstrate-reuse-and-maintenance) from a counter of cache hits. Record a failed comparison even when checking succeeds.
