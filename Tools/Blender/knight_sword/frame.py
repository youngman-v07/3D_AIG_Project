import sys; sys.path.insert(0, sys.argv[-2])
import numpy as np, unitymesh
m = unitymesh.load(sys.argv[-1]); p = m["pos"]
ax = np.load(sys.argv[-2] + "/../axis.npy"); tip, a = ax[:3], ax[3:]
d = p - tip; t = d @ a; perp = d - np.outer(t, a); r = np.linalg.norm(perp, axis=1)
s = (t > 0.2) & (t < 0.9) & (r < 0.1)
u, sv, vt = np.linalg.svd(perp[s] - perp[s].mean(0))
w = vt[0]; nn = np.cross(a, w)
print("sv", sv[:3], "w", w, "n", nn)
pw = perp @ w; pn = perp @ nn
for t0 in np.arange(0.0, 1.45, 0.05):
    b = (t >= t0) & (t < t0 + 0.05) & (r < 0.35)
    if not b.any(): continue
    print(f"t {t0:.2f} | |n|<.03&|w|<.1: {np.sum(b&(abs(pn)<.03)&(abs(pw)<.1)):5d}  blade w-range [{np.percentile(pw[b&(abs(pn)<.03)&(abs(pw)<.12)],1):.3f},{np.percentile(pw[b&(abs(pn)<.03)&(abs(pw)<.12)],99):.3f}] n-range [{np.percentile(pn[b&(abs(pw)<.06)&(abs(pn)<.06)],1):.3f},{np.percentile(pn[b&(abs(pw)<.06)&(abs(pn)<.06)],99):.3f}]  slab .03 & .1<|w|<.3: {np.sum(b&(abs(pn)<.03)&(abs(pw)>.1)&(abs(pw)<.3)):5d}")
np.save(sys.argv[-2] + "/../frame.npy", np.stack([a, w, nn]))
