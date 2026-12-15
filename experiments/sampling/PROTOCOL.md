# Interrupted decisions from a pair of samples

## Question

Can a reviewer use the actual return of [one small program](pair_mean.rs) to check a claim about a partially explored space of explanations? Hold the program, observed band, alternatives, payloads and independent goal fixed across proof routes. Count lost confirmations separately from false confirmations. Include the cost of exact replay. A finite experiment alone cannot establish safety.

## Units and oracle

Build the standalone Rust crate with 1.100.0 for `wasm32-unknown-unknown` in release mode. Check every pair of bytes in an independent Wasm engine. Compare against twice the arithmetic mean rounded to a whole code, with half ties rounded up. The return is in half codes. The fixed study file has SHA-256 `fb9f933088207455fd2eb06945b7c2d2bc11434b248f1cf35e4399a71831666c`.

A candidate has two input codes, two ideal readings in quarters of a code and a public byte. Each input must be within one quarter of its ideal, with both in the closed range from 0 to 255 codes. Test the upper endpoint, a sharp rounding case, a one-unit tighter error claim, an invalid input and invalid calibration. Reject out-of-domain data even if a different candidate suffices for the witness.

A world is feasible if its actual return lies in the closed observed band. Obtain ground truth by filtering the supplied list with the independent engine. A unique result needs exactly one distinct public byte, a conflict needs at least two and inconsistency needs none. Keep the cost of supplying the alternatives outside the experiment. The table is a hypothesis about the application.

## Matched inputs

1. Fix exposure 17 and the singleton band [20, 20] in half codes. Branch A has inputs (10, 10), ideals (40, 40) and byte `00`. Branch B contains a second explanation with inputs (9, 10), ideals (37, 40) and byte `00`, followed by a possible rival with byte `11`. Bytes are hexadecimal.
2. Vary both inputs of the rival independently over the integers 8 through 12. For each, take each ideal independently as four times that input plus −1, 0 or 1. Include all 225 combinations once. For the precision comparison always request the same unique byte `00`.
3. Compare full exploration, direct witness and rival exclusion, and early stopping after observing A and narrowing B. For the early route retain every candidate whose ideal mean enlarged by 6 eighths of a code intersects the observed band. Leave survivors unresolved. As a control, keep exactly the same lower evidence and replace the summary with exact membership. Calculate this control independently. Do not promote a surviving rival to a conflict.
4. Report counts of true confirmations, false confirmations, refusals, open goals and unsupported inputs per route. Use all true unique cases as the denominator for lost confirmations. Distinguish approximation loss from missing witnesses. Report source size, search charges and replay time separately. A batch may share compilation and process startup. Identify shared costs and distinguish those measurements from a clean CLI run.

## Challenge controls

Use rival inputs (12, 12) and ideals (48, 48) for a paused prefix, a complete search and an early success with work pending. Reopen the question at exposure 18 with band [20, 24] and require two witnessed outputs. Include an impossible band, a genuinely inconclusive interval and a stale event. Change a returned value, the owner, the ticket, the remaining budget, the retained set and the program. Require a refusal or an open premise where appropriate. Check both clients and offline packet reconstruction. Report any divergence and rerun affected controls after corrections.

Use separate proofs for quantitative composition, transition simulation and coverage. Check the same scheduler source that processes the jobs. Do not extrapolate these measurements to camera coverage, host concurrency, elapsed-time bounds, compiler correctness or independent human effort.
