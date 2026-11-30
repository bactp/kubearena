"""Out-of-sample checks of the projected modes (158 tasks).
(1) retry: projected p1+(1-p1)R0 (R0 from control trials on the trial-1 instance) vs observed P(t1 or tj), j=2,3 (fresh instances).
(2) split-half stability of the mode decision per agent-stratum over 1000 random task splits."""
import random, sys
sys.path.insert(0, "analysis")
from lib import attribution as T
C, ST = T.C, T.ST
EXC = set(C.defects())
mean = T.mean
def proj(ids, D, pp, pr):
    p = mean([D[s][1] for s in ids]); f = [s for s in ids if not D[s][1]]
    R0 = mean([pr[s] for s in f]) or 0; R = mean([pp[s] for s in f]) or 0
    return p, p + (1 - p) * R0, p + (1 - p) * R
print("model stratum | n | p1 | retry proj | retry obs (t1|t2, t1|t3) | diff [95%CI] | runbook proj")
allp, allo = [], []
stab = []
for m in T.MODELS:
    items = C.load_runs([m])[0]
    D = {}
    for i in items:
        if i["scenario_id"] in EXC: continue
        D.setdefault(i["scenario_id"], {})[i["trial"]] = int(i["outcome"] == "PASS")
    PL, RR = T.trials("dplan", m), T.trials("dreroll", m)
    ids0 = sorted(s for s in D if all(t in D[s] for t in (1, 2, 3)))
    pp = {s: mean(PL[s]) for s in ids0 if not D[s][1] and s in PL}
    pr = {s: mean(RR[s]) for s in ids0 if not D[s][1] and s in RR}
    ids0 = [s for s in ids0 if D[s][1] or (s in pp and s in pr)]
    for g in ("all", "platform", "workload"):
        ids = [s for s in ids0 if g == "all" or ST[s]["stratum"] == g]
        a, r, b = proj(ids, D, pp, pr)
        obs = lambda ss: mean([(max(D[s][1], D[s][2]) + max(D[s][1], D[s][3])) / 2 for s in ss])
        o = obs(ids)
        def dfn(ss):
            return obs(ss) - proj(ss, D, pp, pr)[1]
        lo, hi = T.boot(ids, dfn)
        print(f"{m} {g} | {len(ids)} | {a:.3f} | {r:.3f} | {o:.3f} | {o-r:+.3f} [{lo:+.3f},{hi:+.3f}] | {b:.3f}")
        if g != "all":
            allp.append(r); allo.append(o)
            rnd = random.Random(7); agree = 0
            for _ in range(1000):
                sh = ids[:]; rnd.shuffle(sh); h = len(sh) // 2
                agree += T.mode(*proj(sh[:h], D, pp, pr)) == T.mode(*proj(sh[h:], D, pp, pr))
            stab.append((m, g, T.mode(a, r, b), agree / 1000))
import statistics
print("MAE retry proj vs obs over 14 cells:", round(mean([abs(x - y) for x, y in zip(allp, allo)]), 4), "max", round(max(abs(x - y) for x, y in zip(allp, allo)), 4))
print("pearson", round(statistics.correlation(allp, allo), 4))
for row in stab: print("split-half", *row)
