# Add a family of project questions

An [observation](PROJECTS.md) asks for a particular projected reading. A [codebook](CODEBOOK.md) provides a finite table and a guarantee for every entry. An [address](ADDRESS.md) needs a lower bound for all admissible integer placements or evidence that a vertex can move. These three profiles use one project verifier. Their mathematics, input decoders and permitted conclusions differ.

## Choose the statement first

Would an extra observation, branch or codebook filter express what the recipient needs? If so, first write a new goal and contract. A new interpretation has a higher cost. For example, checking three captured address arrays for equality leaves the universal lower bound entirely open. For this claim the recipient must choose the complete graph and query, and a provider must prove a theorem about that graph.

| Question | Observation | Codebook | Address |
| --- | --- | --- | --- |
| Provider establishes | Unique projection over feasible inputs | All rows encode as specified | Both axes, per-occurrence costs, directed bounds, returned mask and erasures |
| Reader supplies | Local branch and observation | Filter and requested field | Focus and requested status |
| Independent selection fixes | Branch model, reading and epoch | Table, field, filter and expected outcome | Run, build, ordered rows, target arrays, vertex and answer |
| Imported type must match | Projected function and its result | Exact table question | Complete graph request |
| Permitted proposal from a packet | Feasible input and factors, checked anew | None | None |

All three separate independent questions from proof data. For the address, a proposed alternative placement helps prove a vertex movable. It must never decide which vertex or answer the recipient meant.

### How much of an address is variable?

The [current adapter](../adapters/qristal/Address.lean) fixes the reviewed revision, 25 vertices, 27 row occurrences and three group labels per axis. The graph itself is data. The [star test](../tests/test_address.py) connects each leaf directly to the anchor. Only one edge serves vertex 3. With an excess budget of five per axis, changing its weight from five to six changes that vertex from movable to fixed. The two packets cannot substitute for each other or for the captured chart. Both synthetic requests use an all-zero build identifier. A mathematical certificate cannot authenticate a build.

Changing both the contract and question to name a different revision still fails. Changing the dimensions would require updates to both readers, the checked construction, the theorem and the approved profile. The [cut argument](../adapters/qristal/Reduction.lean) already works over general vertex and group types. Test a second shape against it before choosing bounds for a wider format. Keep revision and build in the independently selected request.

## Integrate a profile

1. Define the model, domain and quantifiers. Prove the checker implication in Lean with the [strict assumptions](../SECURITY.md). Include existence when ruling out ambiguity. State what an unmarked result means on interrupted or incomplete data. Keep application adapters and upstream proofs out of Core.
2. Add an explicitly named [profile](../review/profiles.toml). Select the library, goal constant, schema and applicable driver. Implement the host reader and register it in [the permitted table](../tools/project_files.py). Compare [host bounds](../tools/address.py) with the [Lean goal reader](../language/AddressGoal.lean). A project file can never choose a module to execute.
3. Extend [the grammar](../language/Syntax.lean), [index](../language/Index.lean) and [analyzer](../language/Analysis.lean). Distinguish names of local arguments from provider and export labels. In the absence of a project, diagnose malformed local records and leave cross-file links unresolved. Check completions and symbols in real editors.
4. Build closed [Lean terms](../language/AddressTerms.lean) from the independent selection. Give the author a separate [evidence reader](../language/AddressInput.lean). Check the actual ground expressions by independent readback. The [address study](../experiments/projects/AddressReadback.lean) recovers every field from both proposition types and proves exactly when the borrowed edge agrees. It does not prove the JSON, text parser or host reader correct.
5. Use [the common linker](../language/Linking.lean) for the borrowed judgment and [the shared driver](../language/ProjectDriver.lean) for assembly, kernel replay, publication and reporting. `singleClaim` and `localProof` fit the table and graph. The projection family can expose several claims, use different rules and propose explicit evidence. Keep those features in its own elaborator.
6. Review the transitive host and semantic inventories and update [the lock](../CONTRIBUTING.md). Test wrong questions, row edits, incomplete proofs, malformed imports, alternative witnesses, stale approvals, attempted changes of permissions and cold audit. Compare the verifier driver, semantic library and native link sets separately. Require agreement with a second calculation or direct proof on a named corpus. Include at least one case refuting a stronger claim.

A new profile needs a new approved distribution. Third-party plugins, scripts in a proof packet and arbitrary Lean declarations in a contract have no loading path. Revisit the registry interface if further profiles repeat the same typed input transformations and the new interface reduces total integration and audit cost.

## What the address cost

Counts below are physical lines in the tagged sources, including comments and blanks. Additions and deletions refer to the named files relative to 0.8.0. Shared-file counts include refactoring and other changes in the same files. Do not sum them as estimates of independent development time.

| Layer | Observed work |
| --- | --- |
| Model and selected theorem | 52 lines in `library/address/Model.lean` and 234 in `adapters/qristal/Address.lean` |
| Reused proof work | 163 lines of `Directed` moved unchanged. `Reduction` grew from 143 to 188 lines, including material factored out of `Seam`. That file changed by +3/−44 |
| Goal and authored data | 81 lines in `AddressGoal` and 121 in `AddressInput`. Shared `Syntax` changed by +7/−2 |
| Construction, linking and entry point | 87 in `AddressTerms`, 50 in `Address` and 7 in `AddressMain`. Shared `ProjectDriver` gained 27 lines |
| Host | 67 lines in `tools/address.py`. Three address-specific lines in `tools/goals.py`. Across `project_files`, `project_packet`, `projects` and `replay` the change was +42/−23 |
| Shared Lean readers | `GoalJSON`, `ObservationGoal`, `CodebookGoal` and `Codebook` changed by +20/−35. The dedicated codebook files fell from 411 lines to 389 |
| Analysis and editors | `Analysis` and `Index` changed by +15/−1 including two codebook lines. Each offline grammar changed by +3/−3. Neither client needs address-specific semantic logic |
| Independent checks | 244 lines of profile tests, 190 of proposition readback, 226 to extract and cross-check the captured data. Shared editor, impact and integration tests are additional |
| User material | [Address guide](ADDRESS.md), two modules and manifest (2,346 bytes), two selection files (1,577 bytes). The first movable packet occupies 189,493 bytes |

The eight dedicated model, theorem, reader, host, construction and driver files account for 699 lines before the moved `Directed` and `Reduction` proofs. There were no Core or kernel replay edits. [The driver census](../experiments/projects/extension.py) staged 27 local or pinned modules, loaded 19 imports for the address entry point and linked 20 modules including the entry point. The semantic closure comprises eight modules, including `GraphFace` loaded for the theorem. The native driver has no static link to `GraphFace`. Each of the [six issued answers](../experiments/address/results.json) reports its own kernel dependency count.

To repeat from the current checkout, provide the [pinned Qristal objects](../experiments/README.md#optional-qristal-studies) as `q`. The Git comparison requires the earlier release tag.

```sh
wc -l library/address/Model.lean adapters/qristal/Address.lean language/Address*.lean tools/address.py
wc -l tests/test_address.py experiments/projects/AddressReadback.lean experiments/address/*.py docs/ADDRESS.md
wc -c contracts/address/* goals/address/*
git diff --numstat v0.8.0 -- language tools editors adapters/qristal experiments/callers
python3 -ISB experiments/projects/extension.py --qristal "$q"
python3 -ISB tests/test_address.py --qristal "$q"
```
