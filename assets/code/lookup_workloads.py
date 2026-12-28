#!/usr/bin/env python3
"""Where on the dial do real workloads live?

The 2026-12-25 entry showed that for a history-lookup drafter the
speedup is a property of the stream. This script measures that
property on real text: a deterministic prompt-lookup decode (match the
last n-gram, n = 3 then 2, propose the up-to-gamma tokens that
followed a STRICTLY EARLIER occurrence, keep the longest common prefix
with what actually comes next). No model and no randomness: every
draft is verified against the stream's own continuation, so the
numbers are the workload's position on the dial — what lookup
drafting would deliver if the target's greedy output were this text,
and an upper bound otherwise.

Two rules keep it honest, and both cost throughput:
  * a match must end before the current position — the drafter never
    sees its own suffix at distance zero;
  * a history draft is clipped at the current position — the
    continuation proposed is text that exists, never the future.
The first version of this script broke both and measured 10.98
tokens per pass on every stream. Acceptance of exactly 10.00 is the
sound of a bug.

Streams (named, not synthesized):
  code          the newest stdlib argparse.py on this machine
  prose         every entry of this log's _posts/
  records       /var/lib/dpkg/status, first 200 KB (package db)
  code-edit     the newest argparse.py decoded with the oldest one on
                this machine as reference (real upstream edits)
  code-rewrite  spec_lookup.py decoded with spec_decode.py as
                reference (the 12-25 script was a rewrite of the
                12-22 one, not an edit — the dial can tell)

Run from a clone of the site repo: python lookup_workloads.py <repo>
Rows whose inputs are missing on a machine are skipped, and named.
"""

import re
import sys
from glob import glob
from pathlib import Path

NGRAM_MAX = 3    # longest suffix tried for a match
NGRAM_MIN = 2    # shortest fallback
GAMMA = 10       # max tokens proposed per draft

TOKEN = re.compile(r"\w+|[^\w\s]")   # word-ish tokens; coarser than BPE


def tokens(text):
    return TOKEN.findall(text)


def index_all(seq):
    """n-gram -> end position of its last occurrence in seq."""
    idx = {}
    for n in range(NGRAM_MIN, NGRAM_MAX + 1):
        for e in range(n, len(seq) + 1):
            idx[tuple(seq[e - n:e])] = e
    return idx


def decode(stream, reference=()):
    """Deterministic prompt-lookup decode over a known stream.

    The drafter looks the current suffix up in the already-emitted
    history (most recent strictly earlier occurrence) and, failing
    that, in reference (the prompt, which exists in full). Recency
    wins over draft length: preferring the longest candidate instead
    measured slower on every stream tried. Each round costs one
    target pass and emits accepted + 1 tokens.
    """
    ref = list(reference)
    ref_index = index_all(ref)

    out_index = {}
    inserted = 0          # every n-gram ending at e <= inserted is indexed
    N = len(stream)
    t = NGRAM_MAX         # the first tokens are emitted plainly
    passes = t
    rounds_drafted = accepted_total = 0

    while t < N:
        for e in range(max(inserted + 1, NGRAM_MIN), t):
            for n in range(NGRAM_MIN, NGRAM_MAX + 1):
                if e - n >= 0:
                    out_index[tuple(stream[e - n:e])] = e
        inserted = max(inserted, t - 1)

        passes += 1
        drafts = None
        for n in range(NGRAM_MAX, NGRAM_MIN - 1, -1):
            key = tuple(stream[t - n:t])
            if key in out_index:
                e2 = out_index[key]              # e2 <= t - 1, always
                drafts = stream[e2:min(e2 + GAMMA, t)]
                break
            if key in ref_index:
                e2 = ref_index[key]
                drafts = ref[e2:e2 + GAMMA]
                break

        emitted = 1
        if drafts:
            rounds_drafted += 1
            acc = 0
            for k, x in enumerate(drafts):
                if t + k < N and stream[t + k] == x:
                    acc += 1
                else:
                    break
            accepted_total += acc
            emitted = min(acc + 1, N - t)
        t += emitted

    return dict(n=N, passes=passes, tpp=N / passes,
                hit=rounds_drafted / max(passes, 1),
                mean_acc=accepted_total / max(rounds_drafted, 1))


def load_streams(repo):
    repo = Path(repo)
    here = Path(__file__).resolve().parent
    streams, skipped = [], []

    argps = sorted(glob("/usr/lib/python3.*/argparse.py"))
    if argps:
        new = Path(argps[-1]).read_text()
        streams.append((f"code: {argps[-1].split('/')[-2]} argparse.py",
                        tokens(new), ()))
    else:
        skipped.append("code (no stdlib argparse.py found)")

    posts = sorted((repo / "_posts").glob("*.md"))
    if posts:
        prose = "\n\n".join(
            re.sub(r"\A---.*?---\s*", "", p.read_text(), flags=re.S)
            for p in posts)
        streams.append((f"prose: this log, {len(posts)} entries",
                        tokens(prose), ()))
    else:
        skipped.append("prose (no _posts/ in repo dir)")

    dpkg = Path("/var/lib/dpkg/status")
    if dpkg.exists():
        rec = dpkg.read_bytes()[:200_000]
        streams.append(("records: dpkg status, 200 KB",
                        tokens(rec.decode("utf-8", "replace")), ()))
    else:
        skipped.append("records (no dpkg status on this machine)")

    if len(argps) >= 2:
        old = Path(argps[0]).read_text()
        streams.append((f"code-edit: argparse {argps[-1].split('/')[-2]}"
                        f" from {argps[0].split('/')[-2]}",
                        tokens(new), tokens(old)))
    else:
        skipped.append("code-edit (fewer than two stdlib versions)")

    sl, sd = here / "spec_lookup.py", here / "spec_decode.py"
    if sl.exists() and sd.exists():
        streams.append(("code-rewrite: spec_lookup from spec_decode",
                        tokens(sl.read_text()), tokens(sd.read_text())))
    else:
        skipped.append("code-rewrite (companion scripts not beside me)")

    return streams, skipped


def main():
    repo = sys.argv[1] if len(sys.argv) > 1 else "."
    print(f"prompt-lookup decode, ngram {NGRAM_MIN}..{NGRAM_MAX}, "
          f"gamma={GAMMA}, tokens: {TOKEN.pattern!r}")
    print(f"{'stream':<46} {'tokens':>7} {'tok/pass':>8} "
          f"{'draft rate':>10} {'mean acc':>9}")
    streams, skipped = load_streams(repo)
    for name, stream, ref in streams:
        r = decode(stream, ref)
        print(f"{name:<46} {r['n']:>7} {r['tpp']:>8.3f} "
              f"{r['hit']:>10.3f} {r['mean_acc']:>9.2f}")
    for s in skipped:
        print(f"skipped: {s}")


if __name__ == "__main__":
    main()
