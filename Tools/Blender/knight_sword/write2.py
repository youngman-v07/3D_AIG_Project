import sys; sys.path.insert(0, sys.argv[-3])
import numpy as np, unitymesh, re
src, dst = sys.argv[-2], sys.argv[-1]
m = unitymesh.load(src); n = m["n"]; sel = np.load(sys.argv[-3] + "/../sel.npy")
txt = m["txt"]; mt = re.search(r"(\n\s*_typelessdata: )([0-9a-f]*)\n", txt)
data = bytearray(bytes.fromhex(mt.group(2)))
s0 = n*24; o1 = (s0+15)//16*16; s1 = n*8; o2 = (o1+s1+15)//16*16
rec = np.frombuffer(bytes(data[o2:o2+n*32]), dtype=np.dtype([("w", "<f4", 4), ("i", "<u4", 4)])).copy()
W, BI = rec["w"], rec["i"]
dom = BI[np.arange(n), W.argmax(1)]
body = np.array([0, 1, 2, 3, 4, 5, 10, 15, 16, 17, 18, 19, 29, 30, 31, 32])
rhand = np.isin(BI, [20, 21, 22, 23, 24, 25, 26])
fix = ~sel & np.isin(dom, body) & (np.where(rhand, W, 0).sum(1) > 0)
Wf = np.where(rhand, 0, W)[fix]; Wf /= Wf.sum(1, keepdims=True)
# keep the largest weights first, as Unity expects descending order
order = np.argsort(-Wf, axis=1); Wf = np.take_along_axis(Wf, order, 1); If = np.take_along_axis(BI[fix], order, 1)
If[Wf == 0] = 0
W[fix] = Wf; BI[fix] = If
W[sel] = (1, 0, 0, 0); BI[sel] = (20, 0, 0, 0)
rec["w"], rec["i"] = W, BI
data[o2:o2+n*32] = rec.tobytes()
out = txt[:mt.start(2)] + bytes(data).hex() + txt[mt.end(2):]
open(dst, "w", encoding="utf-8", newline="\n").write(out)
chk = unitymesh.load(dst)
print("sword", sel.sum(), "body verts cleaned", fix.sum(), "wsum err", float(np.abs(chk["w"].sum(1) - 1).max()), "same pos", np.array_equal(chk["pos"], m["pos"]), "len", len(out) == len(txt))
