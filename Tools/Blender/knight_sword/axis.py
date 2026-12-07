import sys; sys.path.insert(0, sys.argv[-2])
import numpy as np, unitymesh
m = unitymesh.load(sys.argv[-1]); p = m["pos"]
heads = np.array([np.linalg.inv(b)[:3, 3] for b in m["bind"]])
hand = heads[20]
tip = p[p[:, 2].argmax()]
print("tip", tip, "hand", hand)
# initial axis: tip -> hand, refine with points close to the line beyond the hand
a = (hand - tip); a /= np.linalg.norm(a)
for it in range(3):
    d = p - tip; t = d @ a; r = np.linalg.norm(d - np.outer(t, a), axis=1)
    sel = (t > 0.05) & (t < np.linalg.norm(hand - tip) - 0.2) & (r < 0.08)
    c = p[sel].mean(0); u, s, vt = np.linalg.svd(p[sel] - c); a = vt[0] * np.sign(vt[0] @ a)
    tip = tip  # keep
    print("iter", it, sel.sum(), a)
d = p - tip; t = d @ a; r = np.linalg.norm(d - np.outer(t, a), axis=1)
print("hand t", (hand - tip) @ a)
for t0 in np.arange(0, 1.45, 0.05):
    s = (t >= t0) & (t < t0 + 0.05)
    if s.sum() == 0: continue
    rs = np.sort(r[s]); dom = m["bi"][s, m["w"][s].argmax(1)]
    print(f"t {t0:.2f} n {s.sum():6d} r10 {np.percentile(rs,5):.3f} min {rs[0]:.3f} nearby<0.06 {np.sum(rs<0.06):5d} <0.1 {np.sum(rs<0.1):5d} <0.15 {np.sum(rs<0.15):5d}  bones<0.1 {np.unique(dom[r[s]<0.1])}")
np.save(sys.argv[-2] + "/../axis.npy", np.concatenate([tip, a]))
