# Which earlier fact did we lose?

**Follow-up after the [pilot](PILOT.md).** In both literal losses the first equation changed at row 0. Which previous equation did the proof need to tell the two readings apart? It used row 6 in the north and row 5 in the south. The current records no longer distinguish the inputs on those rows. This explains the loss of bit 0 even when the earlier witness still fits.

The [earlier implementation](https://github.com/yongsk0066/entalith/tree/88cbefcdba8c2b9b89bc4481776e109efc6b73ab) already displayed edits, retained combinations and conflicts. After the trial we added a trace between them in the [comparison](../../repair/change.py) and [preview service](../../repair/service.py). This study uses the submitted base proofs again. It supplies no new independent cases or participant times. See the [separate machine repetition](followup/README.md) for costs.

## Read the preview

Try the [case-folding example](../../docs/CHANGE.md#audit-a-loss). Supply both questions, the earlier source and the current model. Select generation. In the CLI and [editor clients](../../docs/EDITOR.md#compare-two-saved-observations) look for `bit 0 used prior rows [4]`. With `--json`, read `impact.branches[].lost_premises`. Each entry gives a public `bit` and the `previous_rows` used for that bit that split this pair. Positions start at zero.

The trace needs two feasible inputs on one branch, corresponding input columns, the same branch ID and reading width, and an explicit earlier observation certificate whose digits check locally. For each differing bit the linear part of the reader must still match. The affine offset can change. Every selected earlier row that distinguishes the pair is outside the span of the current left sides. An odd number of them must occur in the prior combination. See the [proof and even-parity counterexample](../../docs/SEMANTICS.md#which-prior-premise-did-a-conflict-lose).

The trace identifies a dependency for this pair and this proof. A different basis or pair might give another explanation. It does not find a minimal repair, infer the programmer's intent or prove that the two programs use the same coordinates. A missing trace leaves those questions open. The [conflict packet](../../docs/CHANGE.md#audit-a-loss) checks the current claim independently of this advice. It contains no diagnosis or prior approval.

## Compare both base proofs

For each edit supply the base from generation (**GE**) and from explicit Entalith (**EX**). In each task these two submissions use the same combinations. The two southern tasks have different witnesses. The [unit cases](../../tests/test_repair.py) also check repeated equations and three separating occurrences in a single combination. **First** is the earliest changed equation by position. **Prior input** shows the earlier witness as a decimal integer and its first failed current equation, if any. **Mapped** counts combinations that translate by matching equation occurrences and pass local checks. **Pairs** counts unordered feasible input pairs with distinct readings. The final column follows the pair chosen by the tool.

| Task | Edit | Base | First | Prior input | Mapped | Pairs | Bit → prior row |
| --- | --- | --- | ---: | --- | ---: | ---: | --- |
| north/join | x | GE | 0 | 65 fits | 1/4 | 0 | — |
| north/join | x | EX | 0 | 3729 fits | 1/4 | 0 | — |
| north/join | y | GE | 4 | 65 fits | 0/4 | 256 | 0 → 4, 1 → 5, 2 → 6, 3 → 7 |
| north/join | y | EX | 4 | 3729 fits | 0/4 | 256 | 0 → 4, 1 → 5, 2 → 6, 3 → 7 |
| north/literal | x | GE | 0 | 172 fits | 3/3 | 0 | — |
| north/literal | x | EX | 0 | 172 fits | 3/3 | 0 | — |
| north/literal | y | GE | 0 | 172 fits | 2/3 | 1 | 0 → 6 |
| north/literal | y | EX | 0 | 172 fits | 2/3 | 1 | 0 → 6 |
| south/join | x | GE | 4 | 226 fits | 0/4 | 256 | 0 → 4, 1 → 5, 2 → 6, 3 → 7 |
| south/join | x | EX | 4 | 3730 fits | 0/4 | 256 | 0 → 4, 1 → 5, 2 → 6, 3 → 7 |
| south/join | y | GE | 0 | 226 fails row 1 | 0/4 | 0 | — |
| south/join | y | EX | 0 | 3730 fits | 0/4 | 0 | — |
| south/literal | x | GE | 0 | 213 fails row 5 | 2/3 | 1 | 0 → 5 |
| south/literal | x | EX | 0 | 214 fits | 2/3 | 1 | 0 → 5 |
| south/literal | y | GE | 0 | 213 fails row 2 | 3/3 | 0 | — |
| south/literal | y | EX | 0 | 214 fits | 3/3 | 0 | — |

- On the south join repair, the generated witness failed and no combination mapped. A fresh proof succeeded. The explicit witness survived the same change.
- On the south literal repair the generated witness also failed, but all three combinations mapped. In the north literal loss the witness survived and two combinations mapped. The remaining bit had conflicting readings.
- On each join loss exactly 16 inputs of one reading can be paired with 16 inputs of the other. Four bits differ. Both base proofs use the same four distinguishing rows for these pairs.

The [independent enumeration](diagnosis.py) compares the reported digits with the eight base texts and checks parity on **every** feasible pair, including pairs that agree. It finds 514 conflicting pairs across the eight edits, counted once per edit, then checks both proof choices against the same inputs. The generated pairs matched the submitted GE pairs up to order. The submitted EX pairs also gave the reported dependencies. Across all 16 previews the CLI, Neovim and VS Code using the installed VSIX agreed on the analysis, goals, edits and candidate objections. For each client eight selected repairs and eight conflict candidates passed verification and a separate audit. These are repeated checks of the same evidence.

## What would an extra premise buy?

Suppose we **also** required some earlier equations, including their original right sides, at the same column positions. This changes the question. It does not show that a writer supplies those facts or justify adding them to the user's contract. Use the exercise to distinguish a lost dependency from the evidence required to recover the answer.

[Enumerate](premises.py) every subset of old row occurrences on every edited domain. A **rival** is a currently permitted input with the wrong reading. **Empty** counts subsets leaving no inputs. A **sufficient** choice leaves at least one input and excludes every rival. A **minimal** choice has no proper sufficient subset. `∅` means that the current equations alone suffice.

| Task | Edit | Inputs | Rivals | Subsets | Empty | Sufficient | Minimal choices |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| north/join | x | 8 | 0 | 256 | 0 | 256 | ∅ |
| north/join | y | 32 | 16 | 256 | 0 | 240 | {4} or {5} or {6} or {7} |
| north/literal | x | 2 | 0 | 128 | 0 | 128 | ∅ |
| north/literal | y | 2 | 1 | 128 | 0 | 64 | {6} |
| south/join | x | 32 | 16 | 256 | 0 | 240 | {4} or {5} or {6} or {7} |
| south/join | y | 16 | 0 | 256 | 0 | 256 | ∅ |
| south/literal | x | 2 | 1 | 128 | 0 | 64 | {5} |
| south/literal | y | 2 | 0 | 128 | 0 | 128 | ∅ |

In each join loss there are four lost bits. Adding **any one** of the earlier equations 4 through 7 rules out all 16 rivals, so no individual equation is required in every solution. Each literal loss has a single indispensable equation. Adding the first changed row by itself would leave the conflict intact there. In all four repairs the answer already follows. These are 1,536 subset decisions on the pilot models, including repeated mathematical conditions at different positions.

The [selection theorem](../../docs/SEMANTICS.md#when-could-extra-premises-restore-an-answer) applies to arbitrary tests. Separate controls cover 4,369 Boolean tables with three tests and zero to three inputs, checking all eight subsets of each. Other controls include incompatible surviving witnesses and solutions of different minimal sizes.

For the ten nonempty minimal choices, construct a new observation with the extra equation. Infer its projection with the ordinary [language rule](../../docs/LANGUAGE.md#contract-grammar), prove the selected reading and check the packet in another workspace. The original questions must refuse all ten sources and all ten packets. The original conflicts continue to apply to the original questions.

## Reproduce the checks

Use a checkout and the [editor prerequisites](../../docs/EDITOR.md). Run the CLI check first. The other two commands require the corresponding desktop tools. The VS Code run uses a fresh profile and a [locally built VSIX](../../docs/EDITOR.md#vs-code). To use the verified release instead, point `vsix` to the download and skip the build.

```sh
work=$(mktemp -d)
bin/entalith-lsp prepare --prepared "$work/frontend"
check=experiments/maintenance/diagnosis.py
python3 -ISBu "$check" --prepared "$work/frontend" --check
python3 -ISBu "$check" --prepared "$work/frontend" --check --editor neovim
vsix="$work/entalith-0.9.0.vsix"
python3 -ISB tools/vsix.py "$vsix"
python3 -ISBu "$check" --prepared "$work/frontend" --check --editor vscode --vsix "$vsix"
```

Each run should end with `8 repairs, 8 conflicts, 16 packets audited`. Run `python3 -ISBu experiments/maintenance/premises.py --check --replay` to recompute the subsets and check the ten stricter questions. For the commitments, raw observations, direct Lean comparison and original clock intervals use the [pilot reproduction](PILOT.md#reproduce-the-decisions).
