import sys; sys.path.insert(0, sys.argv[-2])
import numpy as np, unitymesh
m = unitymesh.load(sys.argv[-1]); p = m["pos"]; n = m["n"]
ax = np.load(sys.argv[-2] + "/../axis.npy"); tip = ax[:3]
a, w, nn = np.load(sys.argv[-2] + "/../frame.npy")
d = p - tip; t = d @ a; perp = d - np.outer(t, a); r = np.linalg.norm(perp, axis=1)
T = m["tri"].astype(np.int64); E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]]])
par = np.arange(n)
for _ in range(500):
    rr = par[E]; lo = rr.min(1); np.minimum.at(par, rr[:, 0], lo); np.minimum.at(par, rr[:, 1], lo); par = par[par]
    if np.all(par[E[:, 0]] == par[E[:, 1]]): break
u, inv, cnt = np.unique(par, return_inverse=True, return_counts=True)
print("islands", len(u))
zone = (t > -0.02) & (t < 2.02) & (r < 0.25)
zf = np.bincount(inv, weights=zone, minlength=len(u)) / cnt
cand = np.where(zf > 0.0)[0]
for k in cand[np.argsort(-zf[cand])][:60]:
    s = inv == k
    print(f"isl {k:5d} n {cnt[k]:6d} inzone {zf[k]:.2f} t[{t[s].min():.2f},{t[s].max():.2f}] rmax {r[s].max():.2f} r50 {np.median(r[s]):.3f}")
np.save(sys.argv[-2] + "/../isl.npy", inv)
