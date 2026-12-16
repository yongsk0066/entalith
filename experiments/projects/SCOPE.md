# Who approves a helper split?

A board exports readings for two sensors. Move the clock into its own file. The alarm, service indicator and heartbeat should keep their original questions. The person sharing the source tree still needs to control which files the verifier can open.

## Comparison fixed before implementation

Use the [grouped board](../../contracts/group/project.json) and [three questions](../../goals/board/roots.json). Compare the existing ordered selection with a separate root list and a finite permission set of sibling module names. First model the gate on the old checker. For every allowed layout, supply the exact order to the existing reader and fully check the graph. Then repeat using a real reader for the candidate. Require the same checked judgments, assumptions, dependencies and evidence within each layout. Make no timing claim.

1. Start with identical permission to read Board, Alarm, Service and Pulse. Split the second proof from Board into Clock. Require an explicit grant before reading Clock under both policies.
2. Move Clock to just before Pulse, move the independent Pulse chain first, merge the helpers back, then split again. Retain the Clock grant in the set between edits. Count extra permitted names, actual source reads, file edits required of the reviewer and any changed questions. Count a changed ordered list as one edit even if many names move.
3. Rename Clock to Timer. Require a new grant in both policies. In the set replace Clock with Timer. Test an unapproved name, a missing root, duplicate or ambiguous names, an unused permitted file, a backward dependency changed to a forward reference, an unreachable file and a failed helper. No refusal may produce a packet. Unapproved names must fail before any sibling source is opened.
4. Reconstruct the graph from the embedded and independently supplied files. A changed grant must prevent old approval even when the resulting question and sources coincide. A new layout must fail an old packet's external source comparison. Reordering a set alone should leave its canonical identity intact.

Keep the exact mode. Offer a separate mode only if it reduces reviewer edits on this sequence, keeps the file set explicit and passes the refusal controls. A change to an unused permission still needs independent agreement. Measure how many additional files could have been requested under each policy.

## Results

| Layout | Sources read per run | List edits | Set edits | Permitted but unused |
| --- | ---: | ---: | ---: | --- |
| [Grouped](../../contracts/group/project.json) | 4 | 0 | 0 | None |
| [Split](../../contracts/split/project.json) | 5 | 1 | 1 | None |
| Clock just before Pulse | 5 | 1 | 0 | None |
| Independent chain first | 5 | 1 | 0 | None |
| Merge again | 4 | 1 | 0 | Clock |
| Split again | 5 | 1 | 0 | None |
| Rename | 5 | 1 | 1 | None |
| **Total** | **33** | **6** | **2** | **One layout** |

The [pilot](scope-pilot.json) used the 0.7 reader with a separate name check. It required seven fresh audits. The [implementation](scope.json) reran the exact mode and the new [scoped mode](../../docs/PROJECTS.md#allow-a-helper-to-move), including fourteen fresh audits. Each pair used identical sources, checked the same modules and produced the same individual proof reports. Each selection binds its own permissions. All three goal digests and the joint question digest stayed fixed.

The seven refusal cases passed. The first four made no sibling source reads. Reversing the grant order had no effect. Removing an unused permission invalidated an old handoff, and an unused file could be a symlink without being opened. The reduction is in edits on this sequence. The comparison did not time a human reviewer. Keeping a dormant grant can be a real cost, especially if two authors share a directory.

To check the result at this revision run `python3 -ISB experiments/projects/scope.py`. To reproduce the pre-implementation control, copy only [scope.py](scope.py) and [the pilot record](scope-pilot.json) into `experiments/projects/` in a separate trusted checkout of [v0.7.0](https://github.com/yongsk0066/entalith/tree/d1d3dd594c54c5cab27b43c8ef2a2e00cce81e01). Run the same command with `--pilot` there. Both invocations use temporary project trees. The [CLI tests](../../tests/test_projects.py) also check a real packet against a reordered grant, a narrowed grant and a different source layout.
