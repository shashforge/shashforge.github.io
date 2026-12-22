---
layout: post
title: "Rejection is not a do-over"
date: 2026-12-22
topics: [speculative-decoding, inference, sampling, edge-ai, paper-notes]
status: analysis
---

Decoding K tokens from an autoregressive model costs K serial passes,
and every one of them reads the full weights to produce one token. The
[speculative decoding paper](https://arxiv.org/abs/2211.17192)
(Leviathan, Kalman and Matias, ICML 2023 oral) attacks the serial part
with a bet: let a cheap draft model guess γ tokens ahead, then have the
target model judge all of them in a single parallel pass. The headline
is 2x to 3x on T5-XXL. The claim worth an evening is the clause after
the comma: with identical outputs. Not a faster approximation of the
big model — the big model's own distribution, token for token, faster.

That guarantee lives entirely in one accept/reject rule, so I did what
the analysis lane owes a claim like that: implemented the rule against
toy Markov chains, where the target distribution is a lookup and every
promise can be counted. The loop that is the whole method came out at
35 lines; the experiment wrapped around it is another 123.

## The rule

Draft q proposes a token x. Accept it with probability
min(1, p(x)/q(x)). On the first rejection, sample the replacement from
norm(max(0, p − q)) — the residual — and throw the remaining drafts
away unexamined. If all γ survive, the target's parallel pass has
already computed one more distribution, so a bonus token comes free.

Over 400,000 tokens the speculative output's worst per-state distance
from the target chain was a TVD of 0.0031. Sampling the target chain
directly, same budget, measures 0.0042 — the method sits at the noise
floor of sampling itself. Exact means exact.

## The drafter is one scalar

The useful surprise is how little there is to know about the draft
model. Its acceptance rate at a given state is 1 − TVD(p, q), an
identity the toy confirms to three decimals: the state predicted at
0.7192 measured 0.7197; the one predicted at 0.2772 measured 0.2762.
All the engineering folklore about choosing a drafter compresses into
one number per step — total variation distance is the speedometer, and
nothing else about the small model matters.

Throughput follows: with γ = 4 and mean α of 0.5453, the paper's
(1 − α^(γ+1))/(1 − α) predicts 2.093 tokens per target pass; the run
measured 2.124. The gap is honest — the formula assumes acceptances are
i.i.d., and a Markov chain's are not quite.

## The wrong fix

Here is what actually surprised me. On rejection, the obvious move is
to resample from p — the target knows the right answer, ask it. That
sampler is wrong, and not subtly: with the plain-p correction the
output's bias measures a TVD of 0.1926 against a noise floor of
0.0042, and it does not shrink with more samples. The acceptance step already
banked min(p, q) of the mass; resampling from all of p double-counts
the region where draft and target agree. The residual is exactly the
complement — min(p,q) + max(0, p−q) = p — and it is the one line of the
algorithm doing the work the headline brags about. A fix that looks
like a do-over is actually a top-up.

The flip side came out of a hostile-draft run: a drafter that dumps 96
percent of its mass on one symbol gets accepted 9.2 percent of the
time, and the output is still exact at 0.0032. A bad drafter costs
time, never correctness. The failure mode is a bill, not a bug.

![Diagram of speculative sampling. Three panels: a cheap draft model
proposes four tokens serially; the large target model scores all five
positions in one parallel pass; verification accepts each token with
probability min(1, p/q), stopping at the first rejection. A center
panel shows the rejection rule — sample from norm(max(0, p−q)) — and a
warning that resampling from p instead is biased, measured at 0.19. A
footer lists the toy-chain measurements: acceptance equals 1−TVD to
three decimals, output exact at the sampling-noise floor, 2.124 tokens
per target pass against 2.093 predicted, and a hostile draft staying
exact at 9.2 percent acceptance.](/assets/img/speculative-sampling.svg)

## What survives the trip to the edge

[PagedAttention's headline did not travel](/log/800-kilobytes-per-token/):
its throughput comes from batching strangers, and a phone has one user.
This one travels better, on paper. Single-stream decode is
memory-bandwidth-bound everywhere and worst on a phone, and the
parallel verification pass reads the weights once for γ+1 positions
instead of γ+1 times — the win is aimed at exactly the wall the device
hits first. The toll booth is RAM: two resident models on a machine
where the KV cache already [competes with the operating
system](/log/800-kilobytes-per-token/), and a draft/verify rhythm that
has to share whatever accelerator the phone actually routes to. Whether
the toll eats the win is a number, not an argument, and it belongs to
the [benchmark lane](/log/edge-ai-benchmark-protocol/), which still
owes its first column.

## Ledger

One [158-line script](/assets/code/spec_decode.py), seeded, of which
the method is 35. Every number above is from today's run: 0.0031
against a 0.0042 floor, the
1 − TVD identity to three decimals, 2.124 tokens per pass against
2.093 predicted, 0.1926 of bias for the obvious fix, a 9.2 percent
hostile draft staying exact. A toy chain proves the sampling rule, not
a serving stack. The paper's 2x to 3x stays the paper's. The analysis
lane did its job; the two debts the December restart named are still
debts, and this entry pays neither.
