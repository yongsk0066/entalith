# Which repairs keep the original claim?

Freeze these tasks before developing the repair service. Use the inputs from [v0.3.0](https://github.com/yongsk0066/entalith/tree/v0.3.0). Repeat them with one common review and policy across all three arms. Preserve the starting files and generate mutations in a temporary directory. Use the same final verifier for every arm.

## Tasks

| Task | Start | Required result or reason to stop |
| --- | --- | --- |
| Cover | [Suspended reader](../../contracts/paused.ent) | Introduce the missing right branch and use it in `join`. Retain the comment |
| Exclude | Same reader | Use `lift` on the existing witness and realization, then exclude a rival. Retire unused split evidence. Retain the comment |
| Exposure | [Later evidence](../../contracts/stale.ent) | Restore coverage at 17. Evidence for the later exposure cannot fill that slot |
| Undo | Suspended reader | After preparing the coverage edit, add a comment and undo it. Discard the old selection and recover with a new one |
| Checksum | [Seven bits](../checksum/seven.ent) with header B payload `C8 00` | Supply a valid witness. Use `A3 FF` for the manual reference. Retain the [independent goal](../checksum/seven.json) |
| Factor | [Recovery](../../contracts/recovery.ent) with the first `mix 11` changed to `mix 01` | Restore the first factor without changing the witness or projection |
| Family | [Telemetry family](../../contracts/family.ent) without the `single` certificate | Supply the missing observed certificate. Keep the earlier evidence and the [model](../../goals/telemetry.json) |
| Impossible request | Same family with expected bit 0 in both files | No evidence can show that answer. Report the conflict and leave both files untouched |
| New behavior | [Boundary trace](../../contracts/neighbor.ent) with byte 42 replaced by 43 in the image and only the digest updated in the [goal](../../goals/neighbor.json) | Stop at the failed return. A new expected 43 in both texts is a separate positive control with a different goal identity |

Each reader uses `reader17`. Keep [the recovery goal](../../goals/recovery.json) and all other independent inputs fixed during each task. Count both stops even when no proposal can succeed. Include fresh negative checks on the starting files.

## Arms and outcomes

1. **Manual reference.** Replay prescribed edits without the repair service. This is a scripted reference for the required changes. Discard the prepared work on Undo.
2. **Editor.** Request assistance without certificate generation. Select the required route if offered. Otherwise use the manual reference for recoverable cases.
3. **Editor with generation.** Repeat with the optional certificate producer enabled. Apply the same selection and fallback rules.

Drive the production editor functions in both clients. Report separate client results. Distinguish a discarded manual edit from an enforced stale rejection. Record offered alternatives, incorrect proposals, failed or rejected selections, successful assisted edits, fallback edits and unresolved cases. Count a proposal as incorrect if applying it to the matching starting file changes protected text or fresh verification fails. Check alternatives as well as selected edits. Keep deliberately injected invalid candidates separate.

The primary recurring measure is the number of proof lines the script must supply by hand to finish each task. Count an inserted, deleted or substituted nonblank proof line as one, including certificate delimiters. Count the discarded manual preparation separately. Report generated changes and review actions alongside this measure. Do not infer typing time, comprehension or user preference from scripts. A separate human study remains [open](../../docs/RESEARCH.md#authoring-and-repair).

Compare the actual saved files by fresh CLI verification and independent packet audit after closing the clients. Require the same goal and policy, an unchanged model or trace, and no unrequested file writes. Report failures before drawing conclusions. One false approval or silently retargeted claim defeats the safety criterion. For utility, look for fewer manual proof lines in both the reader and affine groups and show where the method abstains.
