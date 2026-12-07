import numpy as np, re
def load(path):
    txt = open(path, encoding="utf-8").read()
    def hexfield(name):
        m = re.search(r"\n\s*" + name + r": ([0-9a-f]*)\n", txt); return bytes.fromhex(m.group(1))
    n = int(re.search(r"m_VertexCount: (\d+)", txt).group(1))
    data = hexfield("_typelessdata")
    s0 = n*24; o1 = (s0+15)//16*16; s1 = n*8; o2 = (o1+s1+15)//16*16
    a0 = np.frombuffer(data[:s0], np.float32).reshape(n, 6)
    uv = np.frombuffer(data[o1:o1+s1], np.float32).reshape(n, 2)
    a2 = data[o2:o2+n*32]
    rec = np.frombuffer(a2, dtype=np.dtype([("w", "<f4", 4), ("i", "<u4", 4)]))
    idx = np.frombuffer(hexfield("m_IndexBuffer"), np.uint32).reshape(-1, 3)
    bp_block = txt.split("m_BindPose:")[1].split("m_BoneNameHashes")[0]
    mats = []
    for blk in bp_block.split("- e00")[1:]:
        vals = dict(re.findall(r"e(\d\d): ([-0-9.eE]+)", "e00" + blk))
        mats.append(np.array([[float(vals[f"{r}{c}"]) for c in range(4)] for r in range(4)]))
    return dict(txt=txt, n=n, pos=a0[:, :3].copy(), nrm=a0[:, 3:].copy(), uv=uv.copy(), w=rec["w"].copy(), bi=rec["i"].copy(), tri=idx.copy(), bind=np.array(mats), datasize=len(data))
