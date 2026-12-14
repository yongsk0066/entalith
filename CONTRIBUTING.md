# Contributing to Entalith

## Where a change belongs

Write public documentation in English. Use a short example before introducing notation. Give each decision or result one home and link to it from summaries.

| Reader's question | Source of truth |
| --- | --- |
| What can I use today? | [README](README.md) and [changes](CHANGELOG.md) |
| What does an assertion mean? | [Semantics](docs/SEMANTICS.md) and [language](docs/LANGUAGE.md) |
| What did a run establish? | [Measurement record](docs/MEASUREMENTS.md) and [replay](experiments/README.md) |
| Which evidence crosses a component boundary? | [Architecture](docs/ARCHITECTURE.md) and its change matrix |
| What did the upstream comparison establish? | [Comparative studies](docs/COMPARISON.md) and [open experiments](docs/RESEARCH.md) |
| Why did a design choice change? | A [numbered decision](docs/DECISIONS.md), including alternatives and a condition for reopening it |
| What remains to be done? | The [roadmap](docs/ROADMAP.md), ordered by evidence dependencies |
| What must I trust? | [Security and trust](SECURITY.md) |

Keep external research examples optional. Use an explicit revision and an input directory supplied by the reader. A fresh clone must pass documentation checks without a neighboring checkout, private files, network access or generated outputs.

## How to describe a result

Use these words consistently in summaries and reviews.

- **Proposed** describes a design, interface or hypothesis. Label sketches and state what would falsify the proposal.
- **Proved** requires a checked statement, the exact domain and assumptions, the checker version, the permitted axioms and a way to replay it. Name the implementation relation separately.
- **Measured** requires the subject, configuration, method, denominator, failures and limits. Say when a number comes from another project.
- **Open** identifies a missing argument or experiment. Distinguish a tool that was unavailable from a tool that rejected the input.

For changes to a claim, compare old and new preconditions, outputs, failure modes and dependencies. Include a negative control that would catch the suspected error. Show that it failed for the expected reason. Keep earlier measurements available when changing inputs. Record changes in the unreleased section of the changelog. Reserve version headings for actual releases.

## Review the public tree

Keep drafts, transcripts, private datasets, raw logs, machine paths and original archives under the ignored `.personal_docs/` directory. Review small synthetic inputs and sanitized aggregate results separately. Never link the public documentation to private material. Ignore rules are a convenience. Check the actual staged files before each commit.

Run these checks from the repository root after staging the intended files.

```sh
git diff --cached --check
git diff --cached --stat
python3 .github/scripts/check_docs.py
```

The checker reads the Git index. Use Python 3.11 or later. It checks the documented inline link style, simple heading anchors, fenced blocks and selected publication hazards. It cannot approve a mathematical argument, detect all sensitive content or test remote links. Use relative inline links to tracked files and simple headings for anchors. Review rendered tables and formulas in the target viewer.

Report which checks you ran and list any skipped cases. Review changes to a verifier, a locked statement or its acceptance policy separately from a proposed proof.
