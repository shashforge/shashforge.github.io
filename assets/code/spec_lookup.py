#!/usr/bin/env python3
"""Speculative sampling with a drafter that weighs nothing.

The draft model is the stream's own history: a lookup proposes the
tokens that followed the last time the current state appeared
(prompt-lookup decoding / LLMA, reduced to its rule). Verification is
the Leviathan accept/reject rule with a point-mass proposal, so the
output is exactly the target distribution.

Target is a toy Markov chain, so every promise can be counted.
Companion to spec_decode.py (2026-12-22). Seeded; run as-is:

    python spec_lookup.py
"""

import random

V = 12           # vocabulary / number of states
GAMMA = 4        # max draft length
N = 400_000      # tokens per run
SEED = 20261225


def make_chain(rng, peak):
    """Row-stochastic transition matrix. peak > 1 sharpens rows
    (a repetitive stream); peak < 1 flattens them (nothing to look up)."""
    P = []
    for _ in range(V):
        w = [rng.random() ** peak for _ in range(V)]
        z = sum(w)
        P.append([x / z for x in w])
    return P


def sample(rng, probs):
    r, acc = rng.random(), 0.0
    for i, p in enumerate(probs):
        acc += p
        if r < acc:
            return i
    return len(probs) - 1


def run_direct(rng, P, n):
    """Plain autoregressive sampling: the noise floor."""
    seq = [0]
    while len(seq) < n:
        seq.append(sample(rng, P[seq[-1]]))
    return seq


def run_lookup(rng, P, n, deep=False, max_hops=32):
    """Speculative sampling where the drafter is a history lookup.

    deep=False: draft from the most recent previous occurrence of the
    current state, however short the continuation after it is.
    deep=True:  prefer the newest previous occurrence that has a full
    GAMMA-token continuation; fall back to the most recent one.
    """
    seq, pp, last = [], [], {}   # pp[t] = previous index of seq[t]'s symbol

    def push(s):
        pp.append(last.get(s))
        last[s] = len(seq)
        seq.append(s)

    push(0)
    passes = attempts = accepts = 0
    draft_len_sum = draft_rounds = 0
    pair = {}                    # (state, proposal) -> [attempts, accepts]

    while len(seq) < n:
        cur = seq[-1]
        j = pp[-1]               # last time we were here, before now
        passes += 1              # every round costs one target pass
        if j is None:
            push(sample(rng, P[cur]))
            continue
        if deep:
            k, hops = j, 0
            while k is not None and len(seq) - 1 - k < GAMMA and hops < max_hops:
                k, hops = pp[k], hops + 1
            if k is not None:
                j = k
        drafts = seq[j + 1 : j + 1 + GAMMA]
        draft_len_sum += len(drafts)
        draft_rounds += 1

        # --- the method: the same rule, with q a point mass ---------
        rejected = False
        for x in drafts:
            p = P[cur]
            attempts += 1
            st = pair.setdefault((cur, x), [0, 0])
            st[0] += 1
            if rng.random() < p[x]:          # min(1, p/q) with q(x) = 1
                st[1] += 1
                accepts += 1
                push(x)
                cur = x
            else:                            # residual norm(max(0, p - q)):
                res = list(p)                #   p with x's mass removed
                res[x] = 0.0
                z = sum(res)
                push(sample(rng, [v / z for v in res]))
                rejected = True
                break
        if not rejected:                     # all drafts in: the pass has
            push(sample(rng, P[seq[-1]]))    # scored one more position free
        # -------------------------------------------------------------

    return dict(seq=seq[:n], passes=passes, attempts=attempts,
                accepts=accepts, pair=pair,
                mean_draft=draft_len_sum / max(draft_rounds, 1))


def stationary(P, iters=500):
    pi = [1.0 / V] * V
    for _ in range(iters):
        nxt = [0.0] * V
        for s in range(V):
            ps = pi[s]
            row = P[s]
            for x in range(V):
                nxt[x] += ps * row[x]
        pi = nxt
    return pi


def collision(P, pi):
    """Stationary-weighted collision probability: the chance the next
    token repeats what followed this state last time. For a zero-weight
    drafter this IS the predicted acceptance rate."""
    return sum(pi[s] * sum(p * p for p in P[s]) for s in range(V))


def worst_tvd(seq, P):
    c = [[0] * V for _ in range(V)]
    for a, b in zip(seq, seq[1:]):
        c[a][b] += 1
    worst = 0.0
    for s in range(V):
        tot = sum(c[s])
        if tot < 1000:
            continue
        tvd = 0.5 * sum(abs(c[s][x] / tot - P[s][x]) for x in range(V))
        worst = max(worst, tvd)
    return worst


def report(name, r, P, floor):
    n = len(r["seq"])
    alpha = r["accepts"] / max(r["attempts"], 1)
    tput = n / r["passes"]
    pred = (1 - alpha ** (GAMMA + 1)) / (1 - alpha)
    print(f"--- {name}")
    print(f"  worst per-state TVD: {worst_tvd(r['seq'], P):.4f}"
          f"  (direct-sampling floor {floor:.4f})")
    print(f"  mean draft length:   {r['mean_draft']:.2f} of max {GAMMA}")
    print(f"  mean acceptance:     {alpha:.4f}")
    print(f"  tokens per pass:     {tput:.3f}"
          f"  (iid formula at this alpha, full gamma: {pred:.3f})")
    top = sorted(r["pair"].items(), key=lambda kv: -kv[1][0])[:3]
    for (s, x), (a, acc) in top:
        print(f"  identity s={s} x={x}: predicted p={P[s][x]:.4f}"
              f"  measured accept rate {acc / a:.4f}  ({a} attempts)")


def main():
    rng = random.Random(SEED)
    for label, peak in (("structured chain (peaked rows)", 6.0),
                        ("flat chain (nothing to look up)", 0.25)):
        P = make_chain(rng, peak)
        floor = worst_tvd(run_direct(random.Random(SEED + 1), P, N), P)
        print(f"\n=== {label}")
        report("most recent match",
               run_lookup(random.Random(SEED + 2), P, N, deep=False), P, floor)
        report("newest match with a full continuation",
               run_lookup(random.Random(SEED + 3), P, N, deep=True), P, floor)

    # The dial: speedup as a pure property of the stream. Predicted
    # acceptance is the chain's stationary collision probability,
    # computed from the matrix alone before any tokens are drawn.
    print("\n=== repetitiveness sweep (predicted from the chain alone"
          " vs measured, 200k tokens each)")
    print(f"{'peak':>6} {'alpha pred':>10} {'alpha meas':>10}"
          f" {'tok/pass pred':>13} {'tok/pass meas':>13}")
    for i, peak in enumerate((0.25, 1.0, 3.0, 6.0, 12.0, 24.0)):
        P = make_chain(random.Random(SEED + 100 + i), peak)
        a_pred = collision(P, stationary(P))
        t_pred = (1 - a_pred ** (GAMMA + 1)) / (1 - a_pred)
        r = run_lookup(random.Random(SEED + 200 + i), P, N // 2, deep=True)
        a_meas = r["accepts"] / max(r["attempts"], 1)
        t_meas = len(r["seq"]) / r["passes"]
        print(f"{peak:>6} {a_pred:>10.4f} {a_meas:>10.4f}"
              f" {t_pred:>13.3f} {t_meas:>13.3f}")


if __name__ == "__main__":
    main()
