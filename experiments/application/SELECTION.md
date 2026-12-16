# Choosing the third application

If a popular library turns out to need an unsupported operation, keep that result. Selecting a different library after a proof attempt would change the question.

Apply the [0.7 authoring protocol](../projects/AUTHORING.md) unchanged. Its SHA-256 is `c52d89501108dc12870c58543f0b0be3214eb12f27481cc7a8b50be05af56d2b`. This page fixes remaining choices before inspecting the ranking.

## Rank the crates

1. The first complete UTC day after the protocol landed is 2026-12-16. Use the [registry dump](https://static.crates.io/db-dump.tar.gz) dated that day. Pin the compressed bytes. The URL rotates. A later dump cannot reproduce the same download counts.
2. Match the exact category slugs `encoding`, `compression` and `parser-implementations`, taking their union. Start with the nonempty public repository field in the [registry tables](https://github.com/rust-lang/crates.io/blob/main/crates/crates_io_database/src/schema.rs). Check actual public access at screening. Select the most recently published stable release strictly before 2026-12-16 00:00 UTC which is still unyanked in the snapshot. Build metadata is allowed. Break equal publication times by descending numeric version then ascending full version string.
3. Use the cumulative count in `crate_downloads` at the snapshot, zero for an absent row. Sort by descending count and then by registry name and full version in ascending byte order. Publish the ordered names, versions and counts. Keep the first 20 decisions in order, including the reason for each exclusion. Record candidates below the first qualifying entry as outside the stopping rule. No proof attempt enters the ranking.
4. Require public matching source for the packaged implementation, permission to share the study inputs, an offline locked build after installation and a documented deterministic transformation. A consumer may supply its own lock when a library omits one. Check the independence and prior-exposure exclusions in the protocol. The author repeats the selection from the same public inputs before seeing the proposed task. Record any disagreement.

## Resolve API order

Use the release's default features and the public item listings in Rust 1.100.0 rustdoc. Visit the crate root first, then modules in breadth-first listing order. At each level take documented free functions in displayed order, then inherent methods in type and method listing order. Follow public reexports. Break simultaneous entries by fully qualified name. Include a deprecated item if it still qualifies.

Take the first documented transformation that consumes a byte or byte sequence directly, including a generic public bound accepting a byte slice, and returns an observable result. If none exists, use the first that produces bytes. Exclude constructors that only configure a later operation, ambient I/O and nondeterministic results. Use documented defaults and a concrete documented type for generic parameters. Record earlier skipped items and the reason. Fix finite inputs, options, calling convention, build, actual observations, expected conclusion and exclusions before choosing how to prove it.

## Seal the changes

Use two new agent sessions with separate directories. One authors the contracts and the other receives them. Neither implements the verifier. Train only on the [status example](../status/README.md). Use opposite tool orders across the two domains and reverse the order of the two changes on the second route. Treat second encounters as repeated exposure. Retain failed attempts, the time to independent reproduction and any assistance. These are agent observations. Human maintenance time remains unmeasured.

Publish only the procedure and SHA-256 commitments on a separate branch before revealing the changes. Commit to the snapshot, ordered population, task inputs, negative control and both changes per domain. Hash exact files as bytes, including final line feeds. Reveal the files in the study record, with a reproduction procedure for large upstream inputs. Keep the first result under the existing language separate from any additional library or integration work.
