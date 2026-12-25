---
layout: post
title: "The drafter that weighs nothing"
date: 2026-12-25
topics: [inference, speculative-decoding, edge-ai]
status: analysis
---

[Monday's entry](/log/rejection-is-not-a-do-over/) ended at a toll
booth: speculative decoding's bandwidth win is aimed at exactly the
wall a phone hits first, and the toll is a second resident model on a
machine where the KV cache already fights the operating system for
RAM. The obvious next question is whether the drafter can be free.
Prompt lookup decoding ([Saxena, 2023](https://github.com/apoorvumang/prompt-lookup-decoding),
now a one-line flag in transformers) and LLMA
([Yang et al., 2023](https://arxiv.org/abs/2304.04487)) answer with
the same bet: the draft model is the context itself. When the current
n-gram appeared before, propose the tokens that followed it. No
weights, no training, no second forward pass — drafting is a string
match.

## The rule doesn't care

LLMA states its losslessness against greedy decoding. The Leviathan
rule from Monday extends the same guarantee to sampling without being
modified, because a lookup is just a drafter whose q is a point mass:
accept the proposed x̂ with min(1, p(x̂)/q(x̂)) = p(x̂), and on
rejection the residual norm(max(0, p − q)) is simply p with x̂'s mass
deleted. That is a checkable claim, so back to the toy Markov chains,
where the target distribution is a lookup table and every promise can
be counted. Across four runs of 400,000 tokens the output's worst
per-state distance from the target measures a TVD of 0.0154; direct
sampling of the same chain, same budget, measures 0.0143. Exact at
the noise floor, again.

Monday's one-scalar identity survives at the degenerate extreme too.
For a point mass, 1 − TVD(p, δ<sub>x̂</sub>) = p(x̂), so the
acceptance rate of a given proposal should equal the target's own
probability for it: the pair predicted at 0.1156 measured 0.1156 over
4,058 attempts; the one predicted at 0.5184 measured 0.5181 over
21,705.

## The fix that bought nothing

The most recent match usually sits near the end of the stream, so its
continuation is short: mean draft length 3.32 of a possible 4. I
built the obvious improvement — prefer the newest match that has a
full γ-token continuation — and it worked exactly as specified, mean
draft length 4.00. Throughput before: 1.273 tokens per target pass.
After: 1.268. The fix was free and worthless, and the arithmetic
says why: at a mean acceptance of 0.22, the chance of still being
alive at the fourth drafted token is 0.22⁴ ≈ 0.002. The positions a
longer draft adds are positions the verifier almost never reaches. I
spent the evening's fix on the wrong ceiling. The ceiling is
acceptance.

## One number, computable in advance

And acceptance, for a drafter made of history, is a property of the
stream rather than the system. In the toy, the continuation of a past
occurrence of a state is distributed exactly as the target's own
conditional, so the acceptance rate is the probability the stream
repeats itself: the stationary-weighted collision probability
Σ<sub>s</sub> π<sub>s</sub> Σ<sub>x</sub> p(x|s)², a number read off
the transition matrix before a single token is drawn. Six chains,
flat to strongly peaked, 200,000 tokens each:

| collision prob, predicted | acceptance, measured | tok/pass, predicted | tok/pass, measured |
|---:|---:|---:|---:|
| 0.087 | 0.087 | 1.095 | 1.095 |
| 0.111 | 0.110 | 1.124 | 1.124 |
| 0.219 | 0.220 | 1.279 | 1.281 |
| 0.345 | 0.354 | 1.520 | 1.541 |
| 0.451 | 0.439 | 1.787 | 1.751 |
| 0.721 | 0.735 | 2.883 | 2.925 |

The whole system reduces to one scalar again, within about two
percent across the dial — but this time the scalar belongs to the
data, not to any model you could choose.

![Diagram of speculative sampling with a history-lookup drafter.
Left panel: a token stream where the current state points back to its
previous occurrence, and the tokens that followed it become the
draft — the drafter is the stream's own history, zero weights. Right
panel: the target scores all positions in one parallel pass and the
same accept/reject rule applies with q a point mass: accept the
proposal with probability p, on rejection sample from p with the
proposal's mass removed, so the output stays exactly the target
distribution. Bottom panel: a curve of tokens per pass against the
stream's collision probability, rising from 1.10 at 0.087 to 2.93 at
0.72, with predictions from the transition matrix alone tracking
measurements within about two percent. A footer records exactness at
the sampling noise floor and that forcing full-length drafts moved
throughput from 1.273 to 1.268 — no gain.](/assets/img/lookup-drafter.svg)

## What survives the trip to the edge

Monday's toll booth is gone. The drafter here is a table of twelve
integers; in a real runtime it is an n-gram index over context
already resident in RAM — kilobytes, against the gigabytes of a
second model. The verification pass still reads the weights once for
γ+1 positions, so the memory-bandwidth win, the one aimed at the wall
the phone hits first, arrives without the RAM toll. The bill moved
instead of vanishing: the speedup is now purely a property of the
workload. Code editing, multi-turn chat, summarization — the
input-grounded jobs both papers name — have the overlap; free prose
sits at the flat end of the table above, which is to say nothing.
Whether a phone's actual workloads live at the 0.09 end of the dial
or the 0.72 end is not an argument, it is a column, and it belongs to
the [benchmark lane](/log/edge-ai-benchmark-protocol/) that still
owes its first one.

## Ledger

One [200-line script](/assets/code/spec_lookup.py), seeded, of which
the draft-and-verify loop is 22. Every number above is from tonight's
run: exact at the noise floor, the point-mass identity to three
decimals twice, a free fix worth −0.005 tokens per pass, and a dial
from 1.095 to 2.925 predicted from the transition matrix alone. A toy
chain prices the rule, not a runtime. The two debts the December
restart named are now 141 days (the live trace, counting from
August 6) and one still-empty CPU column old. This entry pays
neither.
