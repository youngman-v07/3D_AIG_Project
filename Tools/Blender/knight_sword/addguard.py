import sys; sys.path.insert(0, sys.argv[-2])
import numpy as np, unitymesh
m = unitymesh.load(sys.argv[-1]); p = m["pos"]; n = m["n"]; sel = np.load(sys.argv[-2] + "/../sel.npy")
ax = np.load(sys.argv[-2] + "/../axis.npy"); tip = ax[:3]; a = np.load(sys.argv[-2] + "/../frame.npy")[0]
t = (p - tip) @ a
heads = np.array([np.linalg.inv(b)[:3, 3] for b in m["bind"]]); dw = np.linalg.norm(p - heads[20], axis=1)
dom = m["bi"][np.arange(n), m["w"].argmax(1)]; hf = np.isin(dom, [20, 21, 22, 23, 24, 25, 26])
add = ~sel & hf & ((t < 1.36) | ((dw > 0.16) & (t < 1.5)))
print("add", add.sum()); np.save(sys.argv[-2] + "/../sel.npy", sel | add)
