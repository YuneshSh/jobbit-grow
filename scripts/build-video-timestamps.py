#!/usr/bin/env python3
"""Suggest where each interview question is explained in its lesson video.

The site reads topics/timestamps.json (reviewed by hand):
    { "playwright": { "02-1": 24, ... }, ... }    seconds into the lesson's video
A question with no entry shows no timestamp.

This script is the first pass for new videos. It reads the subtitles in
media/srt/<topic>/<lesson id>.srt and the questions in topics/<topic>.json,
scores each stretch of narration against the question and its model answer, and
writes topics/timestamps-suggested.json. It is good at finding the spot but not
at judging whether the video really explains the question, so always review:

    python3 scripts/build-video-timestamps.py --report    # shows the matched words
    then copy the good ones into topics/timestamps.json

Adding a new track: put its .srt files in media/srt/<topic>/ named by lesson id,
run the script, review, and add a "<topic>" block to topics/timestamps.json.
"""
import json, math, re, sys, pathlib
from collections import Counter

ROOT = pathlib.Path(__file__).resolve().parent.parent
THRESHOLD = 0.25   # minimum similarity to accept a match
KEY_SHARE = 0.5    # share of the question's own key words that must be said in that stretch
WINDOW = 4         # subtitle cues per window (about 8-12 seconds of narration)

STOP = set("""a an the and or but if then else of to in on at by for with from as is are was were be been being it its
this that these those you your we our they their he she i me my do does did done can could should would will shall may
might must not no yes so than too very just only also into out up down over under about after before again all any both
each few more most other some such own same what which who whom why how when where there here one two three use used
using via vs versus get gets got make makes made like let lets say says said way ways thing things""".split())
# Words that appear in many questions but say nothing about the topic of one.
GENERIC = set("""test tests testing tester playwright selenium sql database db query queries difference different explain
write handle example mean meaning good best important common work works happen happens instead better need needs give
kind type types real time run runs check checks find right wrong problem""".split())

def words(s):
    s = re.sub(r"`([^`]*)`", r" \1 ", s)
    s = re.sub(r"([a-z])([A-Z])", r"\1 \2", s)  # getByRole -> get By Role
    toks = re.findall(r"[a-z0-9]+", s.lower())
    out = []
    for t in toks:
        if t in STOP or len(t) < 2: continue
        if len(t) > 4 and t.endswith("s") and not t.endswith("ss"): t = t[:-1]  # crude plural fold
        out.append(t)
    return out

def parse_srt(path):
    cues = []
    for block in re.split(r"\n\s*\n", path.read_text(encoding="utf-8").strip()):
        lines = block.strip().splitlines()
        m = next((re.match(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->", l) for l in lines if "-->" in l), None)
        if not m: continue
        start = int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3]) + int(m[4]) / 1000
        text = " ".join(l for l in lines if "-->" not in l and not l.strip().isdigit())
        cues.append((start, text))
    return cues

def vec(tokens, idf):
    c = Counter(tokens)
    return {t: (1 + math.log(n)) * idf.get(t, 0) for t, n in c.items()}

def cos(a, b):
    num = sum(w * b.get(t, 0) for t, w in a.items())
    den = math.sqrt(sum(w * w for w in a.values())) * math.sqrt(sum(w * w for w in b.values()))
    return num / den if den else 0.0

def main():
    report = "--report" in sys.argv
    out = {}
    for srt_dir in sorted((ROOT / "media/srt").iterdir()):
        topic = srt_dir.name
        tj = ROOT / f"topics/{topic}.json"
        if not tj.exists(): continue
        items = {i["id"]: i for i in json.loads(tj.read_text())["items"]}
        found = {}
        for srt in sorted(srt_dir.glob("*.srt")):
            lesson = items.get(srt.stem)
            if not lesson or not lesson["qa"]: continue
            cues = parse_srt(srt)
            # skip the series intro (first ~12 s) so a passing mention there never wins
            wins = [(cues[i][0], " ".join(t for _, t in cues[i:i + WINDOW])) for i in range(len(cues)) if cues[i][0] >= 12]
            docs = [words(t) for _, t in wins]
            df = Counter(t for d in docs for t in set(d))
            idf = {t: math.log((1 + len(docs)) / (1 + n)) + 1 for t, n in df.items()}
            wv = [vec(d, idf) for d in docs]
            for q in lesson["qa"]:
                a = q["a"] if isinstance(q["a"], list) else [q["a"]]
                qv = vec(words(q["q"]) * 2 + words(" ".join(a)), idf)  # the question itself counts double
                keys = {t for t in words(q["q"]) if t not in GENERIC}
                def keyshare(i):  # key words said in this stretch or the next one
                    said = set(docs[i]) | set(docs[i + WINDOW] if i + WINDOW < len(docs) else [])
                    return len(keys & said) / len(keys) if keys else 0
                scores = [cos(qv, w) for w in wv]
                if not scores: continue
                comb = [scores[i] * (0.5 + keyshare(i)) for i in range(len(scores))]
                top = max(comb)
                # The recap near the end repeats every point; prefer the first place it is explained.
                best = next(i for i in range(len(comb)) if comb[i] >= 0.85 * top)
                ok = scores[best] >= THRESHOLD and keyshare(best) >= KEY_SHARE
                if report:
                    print(f"{'OK ' if ok else '-- '}{topic}/{q['id']} {scores[best]:.2f} k{keyshare(best):.1f} @{int(wins[best][0])}s  Q: {q['q'][:70]}\n      » {wins[best][1][:150]}")
                if ok: found[q["id"]] = int(wins[best][0])
        out[topic] = dict(sorted(found.items(), key=lambda kv: [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", kv[0])]))
    lines = ["{"] + [f'  {json.dumps(t)}: {json.dumps(v)}{"," if k < len(out) - 1 else ""}' for k, (t, v) in enumerate(out.items())] + ["}", ""]
    (ROOT / "topics/timestamps-suggested.json").write_text("\n".join(lines))
    print({t: len(v) for t, v in out.items()})

if __name__ == "__main__":
    main()
