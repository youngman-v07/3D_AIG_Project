import sys; sys.path.insert(0, sys.argv[-2])
import numpy as np, unitymesh
m = unitymesh.load(sys.argv[-1]); p = m["pos"]; n = m["n"]; sel = np.load(sys.argv[-2] + "/../sel.npy")
isl = np.load(sys.argv[-2] + "/../isl.npy")
dom = m["bi"][np.arange(n), m["w"].argmax(1)]
h = 0.006
key = lambda X: (np.floor(X / h).astype(np.int64) * np.array([1, 100003, 10000000019])).sum(1)
vs = np.floor(p[sel] / h).astype(np.int64); S = set()
for dx in (-1, 0, 1):
    for dy in (-1, 0, 1):
        for dz in (-1, 0, 1):
            S.update(((vs + [dx, dy, dz]) * np.array([1, 100003, 10000000019])).sum(1).tolist())
k = key(p); near = np.array([x in S for x in k.tolist()]) & ~sel
print("near unselected", near.sum())
ui, inv, cnt = np.unique(isl, return_inverse=True, return_counts=True)
nf = np.bincount(inv, weights=near, minlength=len(ui)) / cnt
sf = np.bincount(inv, weights=sel, minlength=len(ui)) / cnt
cand = np.where((nf + sf > 0.6) & (nf > 0))[0]
tot = 0; add = np.zeros(n, bool)
for c in cand:
    s = (inv == c) & ~sel
    tot += s.sum(); add |= s
print("islands mostly in/near sword but unselected:", len(cand), "verts", tot, "dom bones", np.bincount(dom[add], minlength=34).nonzero()[0], np.bincount(dom[add], minlength=34)[np.bincount(dom[add], minlength=34) > 0])
np.save(sys.argv[-2] + "/../add.npy", add)
