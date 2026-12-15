---
layout: post
title: "The forge, cold"
date: 2026-12-15
topics: [meta]
status: meta
---

The last entry on this log is dated August 30. Today is December 15.
That is 107 days, and the record for them is short: zero entries, and
zero commits in any of the three repos this site points at. The site's
last commit is August 30. agent-harness's is August 26. edge-bench's
is August 30.

[The audit](/log/the-forge-audited/) closed with a plan for the next
four weeks: the live-model trace first, then the CPU column of the
benchmark matrix. Fifteen weeks later, neither exists.

## What held

A fresh clone tonight, nothing touched. agent-harness at `ae143e6`,
version 0.3.4: 292 tests, green in 0.84 seconds on CPython 3.13.
edge-bench at `6e96b69`, version 0.1.0: 12 tests, green in 0.03
seconds. Fifteen weeks unattended and both suites pass on the first
try.

That is one interpreter on one machine, which by this log's own rules
is testimony. The four-interpreter matrix gets its say on the next
push. Still, the result is not luck. A repo with zero runtime
dependencies has very little that can rot, and the small dependency
surface argued for in
[ADR-002](/log/adr-002-seeds-over-hypothesis/) just paid out in the
one currency it promised: nothing to fix after a long silence.

## What did not move

The roadmap's oldest open item is still the live trace. The README
has said "it needs a key and a human" since August 6. The audit
counted that errand at twenty-four days. It is now 131. The Edge AI
lane has a protocol, a harness, and still no numbers.

The audit also set the cadence: entries when there is evidence, quiet
when there is not. By that rule the quiet was accurate, because the
repos say there was nothing to publish. The rule was kept. The plan
was not.

## Next

The audit's order stands: the live trace first, then the CPU column
of the benchmark matrix.

## Ledger

107 days. Zero entries, zero commits. Two repos cloned cold, 304
tests, every one green. Two items still blocked, same person as
before. This entry carries the date it was written, and the gap stays
in the record, nothing silent.
