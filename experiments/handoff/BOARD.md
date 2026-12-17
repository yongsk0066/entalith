# When to prepare the project verifier

On this seven-request workload, prepare locally if the same installation
will serve several requests. Keep source verification for a single
receipt. Offering the original packet to the prepared issuer helped
in three of six rounds in each recording. It cost 6.876 s in total
in the first and saved 2.075 s in the [repeat](#repeat-with-the-checked-launcher).
Keep that option for comparing changes.

The [design](PROJECT.md) was fixed [before measurement](https://github.com/yongsk0066/entalith/tree/f4828d49354d4fa4cec10c91a22fb5f82855689a).
The [record](project.jsonl) comes from a
[separate checkout](https://github.com/yongsk0066/entalith/tree/665251f5274cf278da242f07f0951c741949e600)
on macOS arm64, Python 3.15.3 and Lean 4.36.0. Existing tools were
installed. Each prepared role built its own 34 imports. Each issue
and receipt started a fresh verifier process. The six permutations
balance position on one shared machine. Other desktop activity,
filesystem caches and order effects remain possible.

## Choose a route

- **A** starts both roles from source for every request.
- **B** pays for preparation at each end and reuses only local imports.
- **C** adds `--reuse` at the issuer on the six requests after the original.
  Each lookup starts from the original packet.

The table gives elapsed seconds through the final receipt. Positive
differences mean the second route in the heading saved time. Each
difference uses the unrounded values.

| Round | Order | A | B | C | A − B | B − C | A − C |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | ABC | 146.166 | 73.746 | 77.883 | 72.420 | −4.136 | 68.284 |
| 2 | BCA | 144.515 | 77.254 | 88.318 | 67.262 | −11.064 | 56.197 |
| 3 | CAB | 146.031 | 77.857 | 69.791 | 68.174 | 8.067 | 76.240 |
| 4 | CBA | 145.888 | 70.456 | 80.532 | 75.431 | −10.076 | 65.355 |
| 5 | ACB | 151.261 | 74.138 | 69.107 | 77.123 | 5.031 | 82.154 |
| 6 | BAC | 151.073 | 80.358 | 75.055 | 70.715 | 5.303 | 76.018 |

**Preparation.** B saved a paired median of 71.568 s over A. The sum
was 431.125 s. After the original issue and audit, B was still
6.454–13.924 s behind. The next request, a layout change, brought B
ahead in all six rounds by 0.937–8.683 s. It stayed ahead through the
change to Alarm, refusal of stale bindings, replacement proof, epoch
change and final return to the original.

**Previous calculations.** The B − C median was +0.447 s. The aggregate
was negative and three rounds favored B. Both failures of the decision
rule matter. Differences even before the first lookup ranged from
−9.745 to +6.003 s. A small median alone is weak evidence here.

**Combined.** C saved a paired median of 72.151 s over A, 424.249 s
in aggregate. It moved ahead at the second request five times and
at the third once. The comparison with B gives no reason to attribute
the advantage to the earlier packet.

## Count the complete cost

Cells show median / maximum across six rounds. Times are seconds.
Medians of the components need not add up to the median total.
The single audit is the first recipient command. Its cold cost adds
only that recipient's preparation. Both rows are subsets of the series.

| Cost | A | B | C |
| --- | ---: | ---: | ---: |
| Author setup | 0.000 / 0.000 | 12.025 / 13.517 | 12.591 / 15.269 |
| Recipient setup | 0.000 / 0.000 | 11.752 / 14.263 | 12.194 / 15.119 |
| Issue | 76.908 / 78.726 | 25.478 / 26.123 | 25.493 / 28.623 |
| Delivery | 0.0046 / 0.0066 | 0.0052 / 0.0057 | 0.0054 / 0.0092 |
| Audit | 69.607 / 72.683 | 25.679 / 27.649 | 25.205 / 32.394 |
| Other | 0.0001 / 0.0001 | 0.0001 / 0.0001 | 0.0001 / 0.0001 |
| Series | 146.099 / 151.261 | 75.696 / 80.358 | 76.469 / 88.318 |
| One audit | 11.399 / 11.882 | 4.249 / 5.349 | 4.283 / 5.145 |
| One cold audit | 11.399 / 11.882 | 15.873 / 19.180 | 16.405 / 19.837 |
| Child CPU | 255.586 / 262.954 | 114.527 / 121.113 | 116.408 / 125.935 |
| Peak child MiB | 1209.6 / 1210.7 | 1208.8 / 1212.9 | 1209.5 / 1212.4 |

A cold audit on B took 3.657–7.404 s longer than A. The timer starts
after the reader and author have separately acquired the fixture files.
It includes both preparations, process startup, packet writing, local
copying and checks of the results. The [recorder](project_runs.py)
charges the gaps between steps to Other. CPU includes user and system
time of completed children and can exceed elapsed time on several
cores. Peak memory is `RUSAGE_CHILDREN.ru_maxrss`, bytes on this host
converted to MiB. This does not sum concurrent processes or measure the
whole machine. No editing or human effort was timed.

## What the checker actually reused

All 126 issue attempts matched the [earlier inline reference](../projects/performance.jsonl).
Eighteen stale submissions produced no packet. The other 108 packets
matched the expected bytes and passed independent inline reconstruction.
The [scorer](project_costs.py) checks the ordered work and normalized
report digests. There were 24 preparation commands. The 36 lookups on C
supplied 36 `Pulse.tick` and 18 `Board.reading` calculations. Even
with `Pulse.tick` available, every stale attempt still refused the
affected consumers.

Across all routes the issuer counted 252 references to checked proofs
within the same request. Every recipient reconstructed the evidence
without proposals. These are separate effects. See the
[original sharing comparison](../projects/README.md#count-what-actually-ran)
and the [export forecasts](../../docs/PROJECTS.md#predict-an-edit).
This trial skipped no proof on the strength of an earlier decision.

## Repeat with the checked launcher

The [second recording](checked-project.jsonl) used the
[measured revision](https://github.com/yongsk0066/entalith/tree/f597ca43f3615be996357f5084b49204ca31abaf)
with checks on the [launcher inventory](../../review/preparation.sha256).
The host was again macOS arm64 with Python 3.15.3 and Lean 4.36.0.
The same six orders ran serially. Desktop work and record checks
continued. Changes in load and caches prevent us from attributing
differences between recordings to the new checks alone.

The 126 issue records, 108 deliveries and 108 independent inline
audits matched the first run after excluding times. Each of the
18 stale submissions stopped without a packet. The two prepared
routes still paid for 24 separate installations. The tables report
seconds and paired differences, then median / maximum costs in
the units used above.

| Round | Order | A | B | C | A − B | B − C | A − C |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | ABC | 163.147 | 81.250 | 76.002 | 81.896 | 5.249 | 87.145 |
| 2 | BCA | 163.170 | 82.176 | 80.940 | 80.994 | 1.236 | 82.229 |
| 3 | CAB | 155.665 | 74.002 | 80.475 | 81.663 | −6.472 | 75.190 |
| 4 | CBA | 156.044 | 82.237 | 77.124 | 73.807 | 5.113 | 78.921 |
| 5 | ACB | 147.363 | 69.911 | 70.189 | 77.452 | −0.278 | 77.174 |
| 6 | BAC | 155.738 | 71.065 | 73.837 | 84.674 | −2.772 | 81.902 |

| Cost | A | B | C |
| --- | ---: | ---: | ---: |
| Author setup | 0.000 / 0.000 | 12.316 / 14.762 | 13.146 / 14.553 |
| Recipient setup | 0.000 / 0.000 | 12.327 / 13.250 | 12.450 / 13.608 |
| Issue | 81.271 / 86.637 | 25.337 / 28.135 | 24.890 / 27.162 |
| Delivery | 0.0051 / 0.0059 | 0.0057 / 0.0084 | 0.0052 / 0.0070 |
| Audit | 74.615 / 78.847 | 26.479 / 29.166 | 25.107 / 28.487 |
| Other | 0.0001 / 0.0001 | 0.0001 / 0.0001 | 0.0001 / 0.0002 |
| Series | 155.891 / 163.170 | 77.626 / 82.237 | 76.563 / 80.940 |
| One audit | 12.414 / 14.463 | 4.110 / 4.716 | 4.247 / 6.833 |
| One cold audit | 12.414 / 14.463 | 16.409 / 17.787 | 17.154 / 19.194 |
| Child CPU | 268.221 / 276.276 | 118.337 / 123.795 | 118.532 / 122.829 |
| Peak child MiB | 1209.2 / 1213.0 | 1208.8 / 1211.6 | 1209.7 / 1211.8 |

**Preparation.** A single cold audit cost 2.737–5.318 s more on B.
After issuing and auditing the original, B was 6.444–9.986 s behind A.
The layout change put B ahead by 5.832–8.738 s. It stayed ahead in
all six rounds. Over seven requests the paired median saving was
81.328 s and the sum was 480.486 s.

**Previous calculations.** Offering the earlier packet on C saved
a paired median of 0.479 s over B and 2.075 s in total. The largest
regression was 6.472 s. C was faster in only three of six rounds.
The [rule](PROJECT.md#measurements) requires at least five, a positive
median and a positive sum. The sum changed sign between recordings.
Neither recording supports recommending this option for speed.

**Combined.** C saved a paired median of 80.411 s over A, 482.561 s
in aggregate. It also recovered setup by the second request in all
six rounds. The separate A and B comparison isolates the benefit of
preparing for repeated use. The workload supplied the edits in advance
and gives no estimate of how long a maintainer would need to find them.

## Recheck or repeat

Use an approved revision and [installation](../../docs/PREPARATION.md).
The historical comparison selects the checksum of
`review/preparation.sha256` from the measured revision. Verify it
independently. The scorer defaults to the current inventory for new
records. Use `--check` to recompute the round and cost tables for a
published recording. For new timings use an unused file. The final command prints the
cumulative differences at every request.

```sh
study=experiments/handoff
shasum -a 256 -c review/preparation.sha256
python3 -ISB "$study/test_project_costs.py"
python3 -ISB "$study/project_costs.py" "$study/project.jsonl" --check \
  --inventory 44127ae99ff1b7a3c04eca41f5ec5096e3c6e8b5313e27fb5ee3e1d117967df2
python3 -ISB "$study/project_costs.py" "$study/checked-project.jsonl" --check
work=$(mktemp -d)
python3 -ISBu "$study/project_runs.py" --collect "$work/again.jsonl"
python3 -ISB "$study/project_costs.py" "$work/again.jsonl"
```
