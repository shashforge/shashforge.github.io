---
layout: post
title: "The future, already written"
date: 2026-12-28
topics: [inference, speculative-decoding, edge-ai, benchmarking]
status: analysis
---

[Friday's entry](/log/the-drafter-that-weighs-nothing/) ended on a
dial: for a drafter made of history, the speedup is a property of the
workload, and whether real workloads live at the 1.1 end or the 2.9
end "is not an argument, it is a column." Tonight the analysis lane
does what it can do without a phone: walk a real prompt-lookup decode
over real text and read the dial. No model and no randomness — every
draft is verified against the stream's own actual continuation, so
each number is what lookup drafting would deliver if the target's
greedy output were this text, and an upper bound otherwise.

## Two rules, and the bug that taught them

The decode is [PLD](https://github.com/apoorvumang/prompt-lookup-decoding)
reduced to its rule: match the last n-gram (n = 3, then 2) against
the context, propose the up-to-ten tokens that followed it, keep the
longest common prefix with what actually comes next. One round, one
target pass, accepted + 1 tokens.

Two constraints carry all the honesty. A match must end strictly
before the current position, and a history draft is clipped at the
current position, so the drafter only ever proposes text that exists.
I know they carry it because the first version of the script broke
both: it indexed the current suffix before looking it up, found
itself at distance zero, and copied its drafts straight out of the
ground-truth future. That version measured 10.98 tokens per pass on
all four streams, mean acceptance exactly 10.00. A measurement that
flatters every workload identically is measuring the instrument. The
fixed version is what shipped, and the broken number stays in this
paragraph as the control.

## The dial, read against real text

Five streams, all named, none synthesized. The edit pair is real
upstream history: argparse.py as CPython 3.11 shipped it against the
same file as 3.13 ships it — two years of actual edits by actual
maintainers.

| stream | tokens | tok/pass | draft rate | mean accepted |
|:--|--:|--:|--:|--:|
| prose: this log, 18 entries | 15,633 | 1.125 | 0.287 | 0.44 |
| code-rewrite: spec_lookup from spec_decode | 2,060 | 1.372 | 0.434 | 0.86 |
| code: stdlib argparse.py, from nothing | 18,753 | 1.486 | 0.516 | 0.94 |
| records: dpkg status, 200 KB | 51,272 | 1.913 | 0.409 | 2.23 |
| code-edit: argparse 3.13 from 3.11 | 18,753 | 4.378 | 0.886 | 3.82 |

The spread is the finding. The same 18,753 tokens of argparse sit at
1.486 when written from nothing and at 4.378 when drafted from their
own previous version — the file didn't change, the workload did. The
dial was never measuring code versus prose. It measures how much of
the output already exists somewhere the drafter can see, which is why
the input-grounded jobs the PLD and LLMA papers name — editing,
multi-turn, summarization — are the ones that pay.

Two smaller readings. Free prose measures 1.125, the flat end,
exactly where Friday's entry guessed it would land; this log's own
voice is apparently hard to look up. And the rewrite row is the dial
working as a detector: [the 12-25 script](/assets/code/spec_lookup.py)
descends from [the 12-22 one](/assets/code/spec_decode.py), but at
1.372 — below even from-scratch argparse — the numbers say what the
diff says: it was a rewrite that kept the ideas, not an edit that
kept the text.

## Greed lost to recency

One design choice got the Friday treatment. When the current suffix
matches both in the emitted history and in the reference, my rule
takes the most recent occurrence; the obvious improvement prefers
whichever offers the longer draft. Measured, on both
reference-backed streams: 4.107 against 4.378 on the edit, 1.339
against 1.372 on the rewrite. The longest draft is the one the
verifier gets to refuse more of; the most recent one is the one most
likely to be true. Second obvious fix in a week, second bill with
nothing on it.

![Diagram of the workload dial. Top left: the two honesty rules — a
match must end strictly before the current position, and history
drafts are clipped so only existing text is proposed — with the
broken first version's number, 10.98 tokens per pass everywhere,
acceptance exactly 10.00, kept as the control. Top right: what the
number means — a deterministic ground-truth-verified decode, the
workload's position on the dial, an upper bound unless the target's
greedy output is the text. Bottom: a horizontal bar chart of tokens
per pass on five real streams: this log's prose at 1.125, the
spec_lookup rewrite at 1.372, argparse from nothing at 1.486, dpkg
records at 1.913, and argparse 3.13 drafted from 3.11 at 4.378,
annotated that the same file jumps 2.9 times when drafted from its
own previous version. A footer records that preferring the longest
draft over the most recent one lost on both reference-backed
streams.](/assets/img/lookup-dial.svg)

## What this buys the edge, and what it doesn't

The on-device case from Friday now has coordinates. The jobs a phone
actually runs against resident context — apply this diff, rewrite
this note, continue this conversation that quotes itself — live at
the top of the dial, where a zero-weight drafter pays four tokens per
memory-bound pass. Free generation sits at 1.125, where it pays
almost nothing and costs almost nothing, because the drafter is a
string match either way. That asymmetry is the argument for shipping
lookup drafting unconditionally and letting the workload decide.

What tonight does not buy: these are word-level tokens, not a real
tokenizer; ground truth stands in for a model; and no phone was
involved. The column the
[benchmark lane](/log/edge-ai-benchmark-protocol/) owes is still owed
— tonight only says which rows of it will be worth the battery.

## Ledger

One [186-line script](/assets/code/lookup_workloads.py),
deterministic end to end, zero randomness to seed. Every number
above is from tonight's run, the broken 10.98 included. Streams:
argparse.py from CPython 3.11 and 3.13 as shipped, this log's 18
entries, 200 KB of dpkg status, and the two December scripts. The
live trace stands at 144 days. The CPU column is still empty. The
analysis lane keeps writing it IOUs with coordinates on them.
