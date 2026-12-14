# Entalith

Entalith is a proposed language for checking how guarantees about a program fit together. It starts with a question from QR recovery. If a decoder returns one answer before its budget runs out, what evidence would establish that no other answer was possible?

A proof about a fixed graph can certify a minimum. A second proof can show that one system of equations has a unique output. A decoder still needs a reason to rule out other graphs, connect the equations to this input and identify the bytes it returned.

**Research stage.** The language, file format and command line are under design. There is no released verifier.

Read [how we document claims](CONTRIBUTING.md) and the [trust boundaries](SECURITY.md).

## First studies

- [Which Qristal statements can be reused?](docs/QRISTAL.md)
- [What passed, what changed under a control, and what remains open?](docs/MEASUREMENTS.md)
- [How to reproduce the studies](experiments/README.md)

Try the finite experiments with Python 3.11 or later.

```sh
python3 experiments/finite.py
```
