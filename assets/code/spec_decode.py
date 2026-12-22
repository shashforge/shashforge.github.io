"""Speculative sampling (Leviathan et al., arXiv:2211.17192) on toy Markov chains.

Two "models" over a five-symbol alphabet: a target chain P and a draft chain Q,
each a conditional distribution over the next symbol given the last one. The
speculative loop below is the paper's Algorithm 1 with the transformer swapped
for a lookup; everything that makes the method exact survives the swap.

Run: python3 spec_decode.py
"""
import random

V = list("abcde")
START = "^"


# ----- the core loop: everything between these rules is the whole method -----

def sample(dist, rng):
      r, c = rng.random(), 0.0
      for x in V:
                c += dist[x]
                if r <= c:
                              return x
                      return V[-1]


def residual(p, q):
      """norm(max(0, p - q)): the distribution to sample on rejection."""
      r = {x: max(0.0, p[x] - q[x]) for x in V}
      z = sum(r.values())
      return {x: v / z for x, v in r.items()} if z > 0 else dict(p)


def speculative_step(P, Q, last, gamma, rng, on_reject=residual):
      """Draft gamma tokens from Q, verify against P. Returns (tokens, accepted).

          Accept draft x ~ q with probability min(1, p(x)/q(x)); on the first
              rejection, sample the replacement from on_reject(p, q) and stop. If all
                  gamma drafts survive, the target hands over one bonus token for free.
                      """
      drafts, s = [], last
      for _ in range(gamma):
                x = sample(Q[s], rng)
                drafts.append((s, x))
                s = x
            out = []
    for s, x in drafts:
              p, q = P[s], Q[s]
              if rng.random() < min(1.0, p[x] / q[x]):
                            out.append(x)
else:
            out.append(sample(on_reject(p, q), rng))
              return out, len(out) - 1
    out.append(sample(P[drafts[-1][1]], rng))
    return out, gamma

# ------------------------------- end core loop -------------------------------


def make_chain(rng, sharp=2.0):
      chain = {}
    for s in V + [START]:
              w = [rng.random() ** sharp for _ in V]
              z = sum(w)
              chain[s] = {x: wi / z for x, wi in zip(V, w)}
          return chain


def tvd(p, q):
      return 0.5 * sum(abs(p[x] - q[x]) for x in V)


def generate(P, Q, n, gamma, rng, on_reject=residual):
      toks, iters, accepted = [START], 0, 0
    while len(toks) - 1 < n:
              out, acc = speculative_step(P, Q, toks[-1], gamma, rng, on_reject)
              toks.extend(out)
              iters += 1
              accepted += acc
          return toks[1:n + 1], iters, accepted


def transition_counts(toks):
      counts = {s: {x: 0 for x in V} for s in V + [START]}
    s = START
    for x in toks:
              counts[s][x] += 1
              s = x
          return counts


def conditional_tvd_vs(P, toks):
      """Max over states of TVD(empirical next-token dist, P[s])."""
    counts, worst = transition_counts(toks), 0.0
    for s, row in counts.items():
              n = sum(row.values())
              if n < 1000:
                            continue
                        emp = {x: c / n for x, c in row.items()}
        worst = max(worst, tvd(emp, P[s]))
    return worst


def main():
      rng = random.Random(20261220)
    P, Q = make_chain(rng), make_chain(rng)
    gamma, n = 4, 400_000

    # 1. Exactness: speculative output vs direct sampling from the target.
    spec, iters, accepted = generate(P, Q, n, gamma, random.Random(1))
    direct, s = [], START
    drng = random.Random(2)
    for _ in range(n):
              s = sample(P[s], drng)
        direct.append(s)
    print(f"max per-state TVD, speculative vs target chain : "
                    f"{conditional_tvd_vs(P, spec):.4f}")
    print(f"max per-state TVD, direct     vs target chain : "
                    f"{conditional_tvd_vs(P, direct):.4f}  (sampling-noise floor)")

    # 2. The identity: per-state acceptance rate equals 1 - TVD(P[s], Q[s]).
    arng = random.Random(3)
    print("\nstate   1-TVD(P,Q)   measured acceptance   (100k proposals each)")
    alphas = []
    for s in V:
              acc = 0
        for _ in range(100_000):
                      x = sample(Q[s], arng)
                      if arng.random() < min(1.0, P[s][x] / Q[s][x]):
                                        acc += 1
                                pred = 1 - tvd(P[s], Q[s])
        alphas.append(pred)
        print(f"  {s}      {pred:.4f}            {acc / 100_000:.4f}")

    # 3. Throughput: tokens per iteration vs the paper's (1-a^(g+1))/(1-a).
    a = sum(alphas) / len(alphas)
    print(f"\nmean alpha {a:.4f} -> paper's E[tokens/iter] "
                    f"{(1 - a ** (gamma + 1)) / (1 - a):.3f} (i.i.d. assumption)")
    print(f"measured tokens/iter over the {n}-token run       "
                    f"{(iters and (accepted + iters) / iters):.3f}")

    # 4. The wrong fix: resample from p itself on rejection. Still a sampler,
    #    no longer the target's. The bias does not shrink with more samples.
    wrong, _, _ = generate(P, Q, n, gamma, random.Random(4),
                                                      on_reject=lambda p, q: p)
    print(f"\nmax per-state TVD with plain-p resampling      : "
                    f"{conditional_tvd_vs(P, wrong):.4f}  (bias, not noise)")

    # 5. An adversarially bad draft: correctness holds, speed does not.
    Qbad = {s: {x: (0.96 if x == "a" else 0.01) for x in V} for s in V + [START]}
    bad, bit, bacc = generate(P, Qbad, n, gamma, random.Random(5))
    print(f"\nhostile draft: acceptance {bacc / (bit * gamma):.3f}, "
                    f"tokens/iter {(bacc + bit) / bit:.3f}, "
                    f"max per-state TVD {conditional_tvd_vs(P, bad):.4f}")


if __name__ == "__main__":
      main()
  
