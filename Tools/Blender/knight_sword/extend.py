import sys; sys.path.insert(0, sys.argv[-2])
import numpy as np, unitymesh
m = unitymesh.load(sys.argv[-1]); p = m["pos"]; n = m["n"]; sel = np.load(sys.argv[-2] + "/../sel.npy")
ax = np.load(sys.argv[-2] + "/../axis.npy"); tip = ax[:3]; a, w, nn = np.load(sys.argv[-2] + "/../frame.npy")
d = p - tip; t = d @ a; r = np.linalg.norm(d - np.outer(t, a), axis=1)
W, BI = m["w"], m["bi"]; dom = BI[np.arange(n), W.argmax(1)]
body = np.isin(BI, [4, 5, 10, 17, 3, 2, 15]); wbody = np.where(body, W, 0).sum(1)
q = np.round(p / 1e-5).astype(np.int64); _, weld = np.unique(q, axis=0, return_inverse=True); weld = weld.ravel()
T = m["tri"].astype(np.int64); E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
ok = (t < 1.36) & (r < 0.32) & (dom == 20)
add_isl = np.load(sys.argv[-2] + "/../add.npy") & (t < 1.36)
cur = sel | add_isl; base = cur.sum()
for _ in range(200):
    ws = np.zeros(weld.max() + 1, bool); ws[weld[cur]] = True; s2 = ws[weld]
    e = E[s2[E[:, 0]] | s2[E[:, 1]]]; s2[e.ravel()] = True
    new = s2 & ok & ~cur
    if not new.any(): break
    cur |= new
print("added", cur.sum() - sel.sum(), "of which islands", add_isl.sum())
# remaining: unselected verts sharing a triangle with selected and carrying body weight
ws = np.zeros(weld.max() + 1, bool); ws[weld[cur]] = True; s2 = ws[weld]
tri_mixed = s2[T].any(1) & ~s2[T].all(1)
vm = np.unique(T[tri_mixed].ravel()); vm = vm[~s2[vm]]
print("border verts", len(vm), "with body weight>0.05:", int((wbody[vm] > 0.05).sum()), "t of those", np.round(np.percentile(t[vm][wbody[vm] > 0.05], [0, 50, 100]), 2) if (wbody[vm] > 0.05).any() else "-")
np.save(sys.argv[-2] + "/../sel.npy", cur)
