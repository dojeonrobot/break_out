"""2026-12-09 (사용자: 세밀 후보 8곳 다 수정): 민짜 상자이던 건물 8종에 창·문·받침·지붕 설비를 더한다.
스위트 스쿱, 나무 창고, 직원 숙소, 범죄수사과 본부, 작은 건물 hut(안내소·화장실·물품보관소), 클라우드 타워, 그랜드 스테이지 뒷면, 운전면허 시험장 건물.
python -I -X utf8 ch5_patch_building_detail_20261209.py (한 번만)"""
import io, pathlib, sys
P = pathlib.Path(__file__).resolve().parents[2] / 'chapter05/index.html'
s = io.open(P, encoding='utf-8', newline='').read()
if 'detail pass 2026-12-09' in s: sys.exit('already applied')
NL = '\r\n' if '\r\n' in s else '\n'

SHOP = """{ /* detail pass 2026-12-09: the cabin's sides and back were bare boxes */
  const W = 0xfff7d6, GL = 0xbfe6ff, DK = 0x5a3a22;
  add(shop, BOX(21.2, 0.6, 15.2), mat(0xcfc6b4), 0, -0.05, 0);
  [[-10,-7],[10,-7],[-10,7],[10,7]].forEach(([x,z])=> add(shop, BOX(1.1, 11.2, 1.1), mat(DK), x, 0, z));
  [-1, 1].forEach(s=>{ add(shop, BOX(0.3, 4, 6), mat(W), s*10.1, 4, 0); add(shop, BOX(0.3, 3.2, 5.2), mat(GL), s*10.2, 4.4, 0, false); add(shop, BOX(0.3, 3.2, 0.3), mat(W), s*10.3, 4.4, 0, false); add(shop, BOX(1.2, 0.8, 6.4), mat(DK), s*10.7, 3, 0); for(let k=0;k<5;k++) add(shop, SPH(0.55, 6, 5), mat([0xff9fcf, 0xffd400, 0xffffff][k%3]), s*10.8, 4.1, -2.4 + k*1.2, false); });
  add(shop, BOX(4.2, 7.4, 0.3), mat(W), 3, 0, -7.1); add(shop, BOX(3.4, 6.8, 0.3), mat(DK), 3, 0, -7.2); add(shop, SPH(0.25, 6, 5), mat(C.gold), 4.2, 3.4, -7.45, false);
  add(shop, BOX(3, 2.4, 3), mat(0xc9a36a), -5, 0, -9); add(shop, BOX(2.4, 2, 2.4), mat(0xb98f62), -5.2, 2.4, -9); add(shop, CYL(1.1, 1.1, 2.8, 10), mat(0x9fd3f5), -1.4, 0, -8.6);
  add(shop, BOX(12.6, 3.6, 0.3), mat(W), 0, 3.4, 7.05); add(shop, BOX(11.6, 2.8, 0.3), mat(0x3a2a20), 0, 3.8, 7.12, false); add(shop, BOX(13, 0.5, 2.2), mat(0xf4efe4), 0, 3.2, 8);
  [-4, -1.5, 1.5, 4].forEach((x,i)=>{ add(shop, CYL(0.5, 0.35, 0.9, 8), mat(0xffffff), x, 3.7, 8.2); add(shop, SPH(0.6, 8, 6), mat([0xffc4dc, 0xfff0a8, 0xbfe6c8, 0xd8bdec][i]), x, 4.9, 8.2, false); });
  add(shop, new THREE.CylinderGeometry(0.5, 0.5, 24.4, 8).rotateZ(Math.PI/2), mat(DK), 0, 15.8, 0);
}
"""
SHED = """{ /* detail pass 2026-12-09: plank lines, corner posts, side windows, moss, a log pile and a barrel */
  const DK = 0x5a3e28, PL = 0x6a4a30, MM = [0x6f9a4a, 0x86a569, 0x5c8a3e].map(flat);
  add(shed, BOX(23, 0.7, 17), mat(0x8f8a7c), 0, -0.05, 0);
  for(let x=-11;x<=11;x+=2.75) [-8.06, 8.06].forEach(z=> add(shed, BOX(0.22, 12, 0.2), mat(PL), x, 0, z, false));
  for(let z=-8;z<=8;z+=2.67) [-11.06, 11.06].forEach(x=> add(shed, BOX(0.2, 12, 0.22), mat(PL), x, 0, z, false));
  [[-11,-8],[11,-8],[-11,8],[11,8]].forEach(([x,z])=> add(shed, BOX(1.2, 12.2, 1.2), mat(DK), x, 0, z));
  [-1,1].forEach(s=>{ add(shed, BOX(0.3, 4.4, 5.4), mat(DK), s*11.1, 5, 0); add(shed, BOX(0.3, 3.6, 4.6), mat(0x9fb7c4), s*11.2, 5.4, 0, false); add(shed, BOX(0.3, 3.6, 0.3), mat(DK), s*11.3, 5.4, 0, false); add(shed, BOX(0.3, 0.3, 4.6), mat(DK), s*11.3, 7.05, 0, false); });
  add(shed, BOX(7.8, 0.5, 0.7), mat(DK), 0, 9, 8.2); add(shed, BOX(0.4, 9, 0.3), mat(0x3a2a1c), 0, 0, 8.4, false); add(shed, SPH(0.3, 6, 5), mat(0x2b2b2b), 0.9, 4.2, 8.5, false);
  add(shed, CYL(0.12, 0.12, 1.4, 5), mat(0x2b2b2b), 4.6, 6.6, 8.5); add(shed, BOX(0.9, 1.1, 0.9), glowMat(0xffe7a0), 4.6, 5.5, 8.6, false);
  for(let i=0;i<14;i++){ const onRoof = i < 8, x = onRoof ? -10 + (i*37 % 21) : [-11.4, 11.4, -9, 9, -11.6, 11.6][i-8], z = onRoof ? (i%2 ? 1 : -1)*(2 + (i*13 % 6)) : [7, -7, 8.6, -8.6, -3, 5][i-8], y = onRoof ? 17 - Math.abs(z)*0.55 : 0.3; add(shed, SPH(0.9 + (i%3)*0.35, 6, 5), MM[i%3], x, y, z).scale.y = 0.55; }
  for(let r=0;r<3;r++) for(let k=0;k<3-r;k++) add(shed, new THREE.CylinderGeometry(0.9, 0.9, 7, 8).rotateX(Math.PI/2), mat(r%2 ? 0x9a6b45 : 0x8a5a36), -17.5 + (k + r*0.5)*1.8, 0.9 + r*1.56, -2);
  add(shed, CYL(1.3, 1.3, 2.6, 10), mat(0x8a5a36), 13.6, 0, -4); add(shed, CYL(1.36, 1.36, 0.3, 10), mat(0x3a3a3a), 13.6, 0.5, -4); add(shed, CYL(1.36, 1.36, 0.3, 10), mat(0x3a3a3a), 13.6, 1.9, -4);
}
"""
DORM_OLD = "    for(let w=0; w<3; w++){ add(g, BOX(2.6, 3, 0.3), mat(0x2b3a5a), -5 + w*5, h*0.68, 6.1, false); add(g, BOX(2.6, 3, 0.3), mat(0x2b3a5a), -5 + w*5, 2, 6.1, false); }"
DORM = """
    { /* detail pass 2026-12-09: windows on the side and back walls, a chimney, a doorstep and awning, window boxes */
      const GL = 0x2b3a5a, TR = new THREE.Color(trim).getHex();
      [-1,1].forEach(s=> [-3, 3].forEach(z=>{ add(g, BOX(0.3, 3, 2.6), mat(GL), s*8.05, h*0.68, z, false); add(g, BOX(0.3, 3, 2.6), mat(GL), s*8.05, 2, z, false); }));
      for(let w=0;w<3;w++) add(g, BOX(2.6, 3, 0.3), mat(GL), -5 + w*5, h*0.68, -6.1, false); [-5, 5].forEach(x=> add(g, BOX(2.6, 3, 0.3), mat(GL), x, 2, -6.1, false));
      add(g, BOX(1.8, 5.5, 1.8), mat(0xb5654a), 4.6, h + 1.2, -2); add(g, BOX(2.2, 0.5, 2.2), mat(0x6e4a3a), 4.6, h + 6.7, -2);
      add(g, BOX(5.4, 0.5, 2.2), mat(0xd9d4c8), 0, 0, 7.1); add(g, BOX(4.8, 0.35, 1.8), mat(TR), 0, 5.5, 6.9); add(g, SPH(0.22, 6, 5), mat(C.gold), 1.1, 2.5, 6.4, false);
      [-5, 5].forEach(x=>{ add(g, BOX(3, 0.6, 0.7), mat(0x8a5a36), x, 1.4, 6.5); for(let k=0;k<3;k++) add(g, SPH(0.4, 6, 5), mat([0xff7fa8, 0xffd400, 0xffffff][(k + (x > 0 ? 1 : 0))%3]), x - 0.9 + k*0.9, 2.1, 6.55, false); });
      add(g, BOX(16.6, 0.5, 12.6), mat(0xcfc6b4), 0, -0.1, 0); }"""
HQ_OLD = " pickable(g, {abs:true, n:'범죄수사과 본부'"
HQ = """ { /* detail pass 2026-12-09: window rows between the light bands, an entrance canopy, roof plant */
   const GL = new THREE.MeshLambertMaterial({color:0xbfe6ff, emissive:0x2a5f86, emissiveIntensity:0.35});
   [5.3, 9.9].forEach(y=>{ for(let z=-7;z<=7;z+=3.5) [-15.15, 15.15].forEach(x=> add(g, BOX(0.3, 2, 2.4), GL, x, y, z, false)); for(let x=-12;x<=12;x+=4){ add(g, BOX(2.6, 2, 0.3), GL, x, y, -10.15, false); if(Math.abs(x) > 7) add(g, BOX(2.6, 2, 0.3), GL, x, y, 10.15, false); } });
   add(g, BOX(9, 0.4, 3.4), mat(0x1d2f55), 0, 5.6, 12); [-4, 4].forEach(x=>{ add(g, CYL(0.18, 0.18, 5.6, 6), mat(0xd9d4c8), x, 0, 13.4); add(g, SPH(0.4, 8, 6), glowMat(0xbfe6ff), x, 5.2, 13.4, false); });
   add(g, BOX(4.4, 2, 3), mat(0x8a93a3), -9, 17, -4); add(g, CYL(1, 1, 0.4, 10), mat(0x4a5360), -9, 19, -4); add(g, BOX(5, 3, 4), mat(0x35466a), 8, 17, -5); add(g, BOX(1.6, 2.4, 0.2), mat(0x16244a), 8, 17, -2.95, false);
   add(g, CYL(0.14, 0.14, 9, 6), mat(0xd9d4c8), 11, 17, 5); add(g, SPH(0.3, 6, 5), new THREE.MeshBasicMaterial({color:0xff3b30}), 11, 26.2, 5, false);
   const dish = add(g, new THREE.SphereGeometry(1.6, 12, 6, 0, Math.PI*2, 0, Math.PI/2.4), new THREE.MeshLambertMaterial({color:0xe9eef2, side:THREE.DoubleSide}), -3, 19.4, 5); dish.rotation.x = Math.PI*0.8; add(g, CYL(0.15, 0.15, 1.8, 6), mat(0x8a93a3), -3, 17, 5);
 }
"""
HUT_OLD = "h:84})}), 0, 6.4, 5.2, false); return g; }"
HUT = """h:84})}), 0, 6.4, 5.2, false);
  { /* detail pass 2026-12-09: a base, an eave band, windows on every wall, a door awning and step, planters */
    const GL = 0xbfe6ff;
    add(g, BOX(14.8, 0.5, 10.8), mat(0xcfc6b4), 0, -0.1, 0); add(g, BOX(14.8, 0.5, 10.8), mat(roof), 0, 7.6, 0);
    [-1,1].forEach(s=>{ add(g, BOX(0.2, 3.2, 4.2), mat(0xffffff), s*7.05, 3, 0); add(g, BOX(0.2, 2.6, 3.6), mat(GL), s*7.12, 3.3, 0, false); add(g, BOX(0.2, 2.6, 0.25), mat(0xffffff), s*7.18, 3.3, 0, false);
      add(g, BOX(2.8, 2.8, 0.2), mat(0xffffff), s*4.6, 2.2, 5.05); add(g, BOX(2.2, 2.2, 0.2), mat(GL), s*4.6, 2.5, 5.12, false); });
    add(g, BOX(4.4, 2.8, 0.2), mat(0xffffff), 0, 3, -5.05); add(g, BOX(3.8, 2.2, 0.2), mat(GL), 0, 3.3, -5.12, false);
    add(g, BOX(5, 0.3, 2.2), mat(roof), 0, 5.05, 6.1).rotation.x = 0.18; add(g, BOX(4.4, 0.4, 1.6), mat(0xd9d4c8), 0, 0, 5.9); add(g, SPH(0.2, 6, 5), mat(C.gold), 1.1, 2.4, 5.3, false);
    add(g, SPH(0.7, 8, 6), mat(C.gold), 0, 12.3, 0, false);
    [-6, 6].forEach(x=>{ add(g, CYL(0.7, 0.5, 1.1, 8), mat(0xb5654a), x, 0, 6.2); add(g, SPH(0.9, 6, 5), mat(0x58a05a), x, 1.7, 6.2, false); }); }
  return g; }"""
TOWER_OLD = "add(obsTower, CONE(4.6, 8, 16), mat(0x6a4bc4), 0, 95, 0);"
TOWER = """
{ /* detail pass 2026-12-09: a base rim, bands up the shaft, a boarding door with steps and a deck rail with lamps */
  add(obsTower, CYL(12.4, 12.4, 0.5, 24), mat(0x6a4bc4), 0, -0.05, 0);
  for(let y=18;y<92;y+=15) add(obsTower, CYL(3.75, 3.75, 0.9, 16), mat(0xd9c8ff), 0, y, 0);
  add(obsTower, BOX(4, 5.6, 1), mat(0x6a4bc4), 0, 3, 3.3); add(obsTower, BOX(3, 4.8, 1), mat(0x2b3a5a), 0, 3, 3.45, false);
  for(let i=0;i<3;i++) add(obsTower, BOX(6, 1, 1.6), mat(0xd9d4e6), 0, i, 13.6 - i*1.6);
  const rail = add(obsTower, new THREE.TorusGeometry(9.6, 0.12, 6, 40, Math.PI*1.7).rotateX(Math.PI/2), mat(0x6a4bc4), 0, 4.3, 0); rail.rotation.y = Math.PI*1.35;
  for(let i=0;i<20;i++){ const a = i/20*Math.PI*2; if(Math.abs(Math.atan2(Math.cos(a), Math.sin(a))) < 0.5) continue; add(obsTower, CYL(0.12, 0.12, 1.3, 5), mat(0x6a4bc4), Math.cos(a)*9.6, 3, Math.sin(a)*9.6); if(i%2) add(obsTower, SPH(0.28, 6, 5), glowMat(0xfff0b8), Math.cos(a)*9.6, 4.55, Math.sin(a)*9.6, false); }
}"""
STAGE_OLD = "  add(g, BOX(44, 22, 2), mat(0x1d2f55), 0, 3, -23.5);"
STAGE = """
  { /* detail pass 2026-12-09: the back of the LED wall was one flat slab */
    const TRS = 0x4a5360;
    add(g, BOX(44, 3, 1.5), mat(0x16244a), 0, 0, -23.75);
    for(let x=-20;x<=20;x+=8) add(g, BOX(0.6, 22, 0.6), mat(TRS), x, 3, -24.8); [8, 14, 20].forEach(y=> add(g, BOX(41, 0.5, 0.5), mat(TRS), 0, y, -24.85));
    for(let i=0;i<5;i++){ const d = add(g, new THREE.BoxGeometry(0.4, 10, 0.4), mat(TRS), -16 + i*8, 11.25, -24.85); d.rotation.z = (i%2 ? 1 : -1)*Math.atan2(8, 6); }
    add(g, BOX(4.6, 7, 0.4), mat(0x8a93a3), -12, 0, -24.6); add(g, BOX(3.8, 6.4, 0.4), mat(0x3a4250), -12, 0, -24.7, false); add(g, SPH(0.25, 6, 5), mat(C.gold), -10.8, 3.2, -24.95, false);
    const so = add(g, new THREE.PlaneGeometry(4.4, 1.1), new THREE.MeshBasicMaterial({map:signTex('STAFF ONLY', {bg:'#ffd400', fg:'#1a1a1a', size:54, w:384, h:96})}), -12, 8, -25.15, false); so.rotation.y = Math.PI;
    [[4, 0], [9, 0.3], [6.4, -0.2]].forEach(([x, r], i)=>{ const c = new THREE.Group(); c.position.set(x, i === 2 ? 2.7 : 0, -28 - (i === 1 ? 0.6 : 0)); c.rotation.y = r; g.add(c); add(c, BOX(4, 2.6, 2.6), mat(0x1d1d22)); add(c, BOX(4.1, 0.25, 2.7), mat(0xb8bcc4)); add(c, BOX(4.1, 0.25, 2.7), mat(0xb8bcc4), 0, 2.45, 0); });
    add(g, new THREE.CylinderGeometry(1.5, 1.5, 1.4, 14).rotateX(Math.PI/2), mat(0x9a6b45), 16, 1.5, -27); add(g, new THREE.CylinderGeometry(0.7, 0.7, 1.5, 10).rotateX(Math.PI/2), mat(0x23262e), 16, 1.5, -27);
  }"""
LIC_OLD = "      [-6, 6].forEach(x=> pill(g, x, 10, x < 0 ? 0xffd400 : 0xe2574c, 0.6, Math.PI));"
LIC = """      { /* detail pass 2026-12-09: windows on the back and side walls, roof plant and a skylight, a front step */
        const GL = 0x9fd3f5; for(let f=0; f<2; f++){ for(let w=0; w<6; w++) add(g, BOX(3.4, 2.8, 0.3), mat(GL), -12.5 + w*5, 0.9 + f*4.6, -7.1, false); [-3.5, 3.5].forEach(z=> [-15.1, 15.1].forEach(x=> add(g, BOX(0.3, 2.8, 3.4), mat(GL), x, 0.9 + f*4.6, z, false))); }
        add(g, BOX(29.4, 0.25, 13.4), mat(0x8a93a3), 0, 9.8, 0); [[-9, -3.5], [-3, -3.5]].forEach(([x, z])=>{ add(g, BOX(3.6, 1.8, 2.6), mat(0xd9dde3), x, 10, z); add(g, CYL(0.9, 0.9, 0.3, 10), mat(0x4a5360), x, 11.8, z); });
        add(g, BOX(6, 0.6, 3), mat(0xbfe6ff), 8, 10, -3.5); [11, 12.4].forEach(x=> add(g, CYL(0.3, 0.3, 2.2, 8), mat(0x8a93a3), x, 10, 4)); add(g, BOX(31.4, 0.5, 0.5), mat(0xffd400), 0, 9.4, 7.6);
        add(g, BOX(6, 0.5, 2.4), mat(0xd9d4c8), 0, 0, 8.4); }
"""
R = [("place(shop, 240, -175, 0.9);", SHOP + "place(shop, 240, -175, 0.9);"),
     ("place(shed, -292, 56, 1.2);", SHED + "place(shed, -292, 56, 1.2);"),
     (DORM_OLD, DORM_OLD + DORM), (HQ_OLD, HQ + HQ_OLD), (HUT_OLD, HUT),
     (TOWER_OLD, TOWER_OLD + TOWER), (STAGE_OLD, STAGE_OLD + STAGE), (LIC_OLD, LIC + LIC_OLD)]
for a, b in R:
    if s.count(a) != 1: sys.exit('not unique or missing (%d): %s' % (s.count(a), a[:70]))
    s = s.replace(a, b.replace('\n', NL))
io.open(P, 'w', encoding='utf-8', newline='').write(s)
print('applied', len(R))
