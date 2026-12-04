# L2 확정 후 4단계: 색·장식. P0 지금 / P1 황동·진홍 / P2 은·월광 / P3 흑철·핏빛
# 일식검은 늑대와 함께 쓰는 검이라 색을 바꾸지 않는다.
# 실행: blender --background --factory-startup --python p_stage.py -- P0|P1|P2|P3
lsrc = open(r"D:/BossRaid_Arena/.superpowers/knight_new/l_stage.py", encoding="utf-8").read()
base2_ = lsrc[:lsrc.rindex("tail = vsrc[")].replace("KEY = LKEY\n", 'PKEY = LKEY; KEY = "L2"\n', 1)
exec(base2_)
KEY = PKEY

def paint(name, color, metal=None, rough=None, glow=None):
    nt = bpy.data.materials[name].node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    for n in nt.nodes:
        if n.type == "MIX_RGB":
            n.inputs["Color1"].default_value = (*[v * .62 for v in color], 1); n.inputs["Color2"].default_value = (*[v * 1.38 for v in color], 1)
    if metal is not None:
        b.inputs["Metallic"].default_value = metal
    if rough is not None:
        for l in b.inputs["Roughness"].links:
            l.from_node.inputs["To Min"].default_value = max(rough - .10, .05); l.from_node.inputs["To Max"].default_value = min(rough + .14, 1)
        b.inputs["Roughness"].default_value = rough
    if glow is not None:
        b.inputs["Emission Color"].default_value = (*color, 1); b.inputs["Emission Strength"].default_value = glow

# 장식 테두리가 은색과 구리색으로 섞여 있어 안마다 한 가지 금속으로 통일하고, 이빨만 따로 뼈 빛으로 둔다
PAL = {
    "P1": dict(trim=(.52, .31, .075), iron=(.030, .028, .032), edge=(.150, .140, .135), cloth=(.230, .004, .012), coat=(.022, .014, .016), glow=(1.0, .090, .002), tooth=(.55, .50, .38)),
    "P2": dict(trim=(.55, .58, .66), iron=(.028, .033, .048), edge=(.200, .220, .270), cloth=(.012, .030, .125), coat=(.010, .013, .028), glow=(.030, .420, 1.0), tooth=(.62, .65, .72)),
    "P3": dict(trim=(.115, .110, .120), iron=(.012, .011, .013), edge=(.060, .058, .064), cloth=(.105, .002, .006), coat=(.008, .006, .008), glow=(1.0, .004, .001), tooth=(.34, .31, .27)),
}
if KEY != "P0":
    c = PAL[KEY]
    tooth = mat("C_Tooth", c["tooth"], .35, .42)
    for o in sc.objects:
        if o.name.startswith("Fang"):
            o.data.materials[0] = tooth
    for n in ("C_Copper", "C_Silver"):
        paint(n, c["trim"], 1.0, .30)
    paint("C_Iron", c["iron"]); paint("C_Edge", c["edge"]); paint("C_Scarf", c["cloth"]); paint("C_Coat", c["coat"])
    # 발광이 세면 AgX 에서 분홍·흰색으로 바래서 세기를 낮춘다
    paint("C_Glow", c["glow"], glow=1.35 if KEY == "P2" else .80)
    bpy.data.materials["C_Glow"].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0, 0, 0, 1)

tail = vsrc[vsrc.index("rest = src[cut:]"):]
tail = tail.replace('{"C2": V((0, -.2, 2.75))}.get(KEY, V((0, -.05, 3.36)))', 'V((0, -.24, 3.05))').replace('if KEY == "C2" else 1.35', 'if False else 1.6')
tail = tail.replace('(("head", (.45, -1, .06)), ("headside", (1, -.12, .04)))', '(("head", (.55, -1, .08)), ("headfront", (0, -1, .05)))')
exec(tail)
