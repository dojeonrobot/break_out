"""2026-12-09 (사용자: 다시 찾은 후보 8곳도 싸그리 수정): 직원 기숙사 뒷벽, 대강당 뒤·옆, 츄러스 하우스, 푸드코트 매점, 관리동·정비동·작업실,
항구 건물, 범퍼 아레나 지붕, 팬텀 하우스 뒤에 창·문·받침·지붕 장식을 더한다.  python -I -X utf8 ch5_patch_building_detail2_20261209.py (한 번만)"""
import io, pathlib, sys
P = pathlib.Path(__file__).resolve().parents[2] / 'chapter05/index.html'
s = io.open(P, encoding='utf-8', newline='').read()
if 'detail pass 2 2026-12-09' in s: sys.exit('already applied')
NL = '\r\n' if '\r\n' in s else '\n'

BUMP_OLD = "  add(bumper, BOX(16, 4.4, 0.6), mat(0xe2574c), 0, 16, 15);"
BUMP = """
  { /* detail pass 2 2026-12-09: the roof was one white slab; a low red tent top, a finial and bulbs along the eaves */
    const top = add(bumper, CONE(1, 1, 4).rotateY(Math.PI/4), mat(0xe2574c), 0, 16.2, 0); top.scale.set(27, 3.6, 20);
    add(bumper, CYL(0.25, 0.25, 2.4, 6), mat(0xffffff), 0, 19.6, 0); add(bumper, SPH(0.8, 8, 6), mat(C.gold), 0, 22.4, 0, false);
    for(let x=-18;x<=18;x+=4) [-15.4, 15.4].forEach(z=> add(bumper, SPH(0.4, 6, 5), glowMat(0xfff0b8), x, 13.3, z, false));
    for(let z=-12;z<=12;z+=4) [-20.4, 20.4].forEach(x=> add(bumper, SPH(0.4, 6, 5), glowMat(0xfff0b8), x, 13.3, z, false));
    [[-17,-12],[17,-12],[-17,12],[17,12],[0,-12],[0,12]].forEach(([x,z])=> add(bumper, CYL(1, 1, 0.8, 8), mat(0x1d2f55), x, 0.8, z));
  }"""
FOOD_OLD = "place(food, 330, -50, -0.6);"
FOOD = """{ /* detail pass 2 2026-12-09: the kiosk was a box with a slab on it; a serving window and counter, an awning, side windows, a back door, roof plant */
  const GL = 0xbfe6ff, TR = 0xf39a3b;
  add(food, BOX(22.6, 0.6, 10.6), mat(0xcfc6b4), 0, -0.05, -12);
  add(food, BOX(16.6, 4, 0.3), mat(0xffffff), 0, 2.4, -6.95); add(food, BOX(15.6, 3.2, 0.3), mat(0x3a2a20), 0, 2.8, -6.88, false); add(food, BOX(17.4, 0.5, 1.8), mat(0xf4efe4), 0, 2.4, -6.1);
  add(food, BOX(20, 0.3, 3.2), new THREE.MeshLambertMaterial({map:stripeTexI('#f39a3b', '#ffffff', 10)}), 0, 6.1, -5.6).rotation.x = 0.22;
  [-6, -2, 2, 6].forEach((x,i)=>{ add(food, CYL(0.45, 0.35, 1, 8), mat([0xe2574c, 0xffd400, 0x58b368, 0x5aa0e6][i]), x, 2.9, -6); });
  [-1, 1].forEach(s=>{ add(food, BOX(0.3, 3.6, 4.6), mat(0xffffff), s*11.05, 3.6, -12); add(food, BOX(0.3, 3, 4), mat(GL), s*11.12, 3.9, -12, false); });
  add(food, BOX(4, 7, 0.3), mat(0xffffff), 5, 0, -17.05); add(food, BOX(3.2, 6.4, 0.3), mat(0x8a5a36), 5, 0, -17.12, false); add(food, BOX(3, 2.4, 2.4), mat(0xc9a36a), -5, 0, -18.4); add(food, CYL(1, 1, 2.8, 10), mat(0x58b368), -1, 0, -18.2);
  add(food, BOX(4, 1.8, 3), mat(0xd9dde3), -6, 11.4, -13); add(food, CYL(0.5, 0.5, 3, 8), mat(0x8a93a3), 7, 11.4, -14); add(food, CYL(0.75, 0.75, 0.4, 8), mat(0x4a5360), 7, 14.4, -14);
}
"""
CHU_OLD = "  pickable(g, {abs:true, n:'츄러스 하우스'"
CHU = """  { /* detail pass 2 2026-12-09: bare walls; a serving window with a counter, side windows, a back door, a base and an eave band */
    const GL = 0xbfe6ff, TR = 0xb8562a;
    add(g, BOX(16.8, 0.5, 12.8), mat(0xcfc6b4), 0, -0.1, 0); add(g, BOX(16.6, 0.5, 12.6), mat(TR), 0, 8.6, 0);
    add(g, BOX(10.6, 3.4, 0.3), mat(0xffffff), 0, 1.8, 6.05); add(g, BOX(9.8, 2.6, 0.3), mat(0x3a2a20), 0, 2.2, 6.12, false); add(g, BOX(11.4, 0.5, 1.6), mat(0xf4efe4), 0, 1.8, 6.8);
    [-3, 0, 3].forEach((x,i)=>{ const c = add(g, new THREE.CylinderGeometry(0.22, 0.22, 2.2, 6), mat(0xc98a4b), x, 3.5, 6.9); c.rotation.z = (i - 1)*0.25; add(g, CYL(0.5, 0.35, 0.9, 8), mat(0xffffff), x, 2.3, 6.9); });
    [-1, 1].forEach(s=>{ add(g, BOX(0.3, 3.6, 4.4), mat(0xffffff), s*8.05, 3, 0); add(g, BOX(0.3, 3, 3.8), mat(GL), s*8.12, 3.3, 0, false); add(g, BOX(0.3, 3, 0.3), mat(0xffffff), s*8.2, 3.3, 0, false); });
    add(g, BOX(4, 6.6, 0.3), mat(0xffffff), -3, 0, -6.05); add(g, BOX(3.2, 6, 0.3), mat(0x8a5a36), -3, 0, -6.12, false); add(g, SPH(0.22, 6, 5), mat(C.gold), -1.9, 3, -6.35, false);
    add(g, BOX(2.6, 2.2, 2.2), mat(0xc9a36a), 3.4, 0, -7.6); add(g, BOX(2.2, 1.8, 2), mat(0xb98f62), 3.2, 2.2, -7.6); add(g, BOX(4, 3, 0.3), mat(GL), 4, 3.6, -6.1, false);
  }
"""
HALL_OLD = "  pickable(g, {abs:true, n:'대강당'"
HALL = """  { /* detail pass 2 2026-12-09: the sides and the back were a grey box; tall windows between pilasters, a back door, a base and a cornice, front doors */
    const GL = 0x9fd3f5, WH = 0xffffff;
    add(g, BOX(37, 0.6, 25), mat(0xd9d4c8), 0, -0.05, 0); add(g, BOX(36.8, 0.8, 24.8), mat(WH), 0, 11.3, 0);
    [-1, 1].forEach(s=>{ for(let k=0;k<4;k++){ const z = -8.4 + k*5.6; add(g, BOX(0.3, 7, 3), mat(GL), s*18.05, 2.6, z, false); add(g, BOX(0.4, 0.5, 3.6), mat(WH), s*18.1, 9.6, z); add(g, BOX(0.5, 0.5, 3.6), mat(WH), s*18.15, 2.1, z); }
      for(let k=0;k<5;k++) add(g, BOX(0.6, 11.4, 0.9), mat(WH), s*18.1, 0, -11.2 + k*5.6); });
    for(let k=0;k<6;k++){ const x = -13.5 + k*5.4; if(k === 2 || k === 3) continue; add(g, BOX(3, 7, 0.3), mat(GL), x, 2.6, -12.05, false); add(g, BOX(3.6, 0.5, 0.4), mat(WH), x, 9.6, -12.1); add(g, BOX(3.6, 0.5, 0.5), mat(WH), x, 2.1, -12.15); }
    add(g, BOX(6.4, 7.4, 0.3), mat(WH), 0, 0, -12.05); add(g, BOX(5.6, 6.8, 0.3), mat(0x5a3e28), 0, 0, -12.12, false); add(g, BOX(0.15, 6.8, 0.3), mat(0x3a2a1c), 0, 0, -12.2, false); add(g, BOX(8, 0.5, 2.4), mat(0xd9d4c8), 0, 0, -13.2);
    add(g, BOX(6, 8, 0.3), mat(0x5a3e28), 0, 2, 12.05); add(g, BOX(0.15, 8, 0.3), mat(0x3a2a1c), 0, 2, 12.12, false); [-9, 9].forEach(x=> add(g, BOX(3.4, 5, 0.3), mat(GL), x, 4, 12.05, false));
  }
"""
YARD_OLD = "add(g, BOX(10, 5, 8), mat(0xb08a5a), 12, 0, 14);"
YARD = """ { /* detail pass 2 2026-12-09: the office and the workshop were bare boxes, the shed had no windows */
    const GL = 0xbfe6ff;
    add(g, BOX(14.6, 0.5, 12.6), mat(0xcfc6b4), 12, -0.1, -2); add(g, BOX(3, 5, 0.3), mat(0x5a3e28), 12, 0, 4.05); [8, 16].forEach(x=>{ add(g, BOX(2.8, 2.8, 0.2), mat(0xffffff), x, 2.2, 4.05); add(g, BOX(2.2, 2.2, 0.2), mat(GL), x, 2.5, 4.12, false); });
    add(g, BOX(0.2, 3.2, 4.2), mat(0xffffff), 19.05, 3, -2); add(g, BOX(0.2, 2.6, 3.6), mat(GL), 19.12, 3.3, -2, false); add(g, BOX(4.4, 2.8, 0.2), mat(0xffffff), 12, 3, -8.05); add(g, BOX(3.8, 2.2, 0.2), mat(GL), 12, 3.3, -8.12, false);
    add(g, BOX(14.6, 0.5, 12.6), mat(0x6e4a2f), 12, 7.6, -2); add(g, BOX(4, 0.4, 1.6), mat(0xd9d4c8), 12, 0, 4.9);
    add(g, BOX(11, 0.6, 9), mat(0x5a3e28), 12, 5, 14); add(g, BOX(3.4, 2.9, 0.3), mat(0x3a2a1c), 12, 0, 18.05); [8.6, 15.4].forEach(x=> add(g, BOX(1.8, 1.6, 0.2), mat(GL), x, 1.6, 18.06, false));
    [7.5, 9, 15, 16.5].forEach(x=> add(g, BOX(0.15, 5, 0.15), mat(0x8a6a44), x, 0, 18.03, false)); add(g, BOX(0.2, 2, 3), mat(GL), 17.06, 2, 14, false);
    [-9.6, -18.4].forEach(x=> add(g, BOX(0.7, 6.6, 0.3), mat(0xffd400), x, 0, 8.1)); add(g, BOX(9.6, 0.7, 0.3), mat(0xffd400), -14, 6.6, 8.1);
    [-5, 5].forEach(z=>{ add(g, BOX(0.25, 2.2, 4.4), mat(0x2b3a4a), -26.08, 6.4, z, false); }); for(let k=0;k<4;k++) add(g, BOX(4, 2.2, 0.25), mat(0x2b3a4a), -23 + k*6, 6.4, -8.08, false);
    [-21, -14, -7].forEach(x=>{ add(g, CYL(0.9, 0.9, 1.2, 10), mat(0x8a93a3), x, 11, -2); add(g, CYL(1.2, 1.2, 0.3, 10), mat(0x4a5058), x, 12.2, -2); });
  }"""
HARB_OLD = "  add(harbour, BOX(20,14,16), mat(0xc9d6e3), 32, -2.8, 0);"
HARB = """
  { /* detail pass 2 2026-12-09: the harbour building had no windows or doors */
    const GL = 0x2b4a6a, TR = 0x5a6b8a;
    add(harbour, BOX(20.6, 1.2, 16.6), mat(TR), 32, 0, 0); add(harbour, BOX(21, 0.7, 17), mat(TR), 32, 10.5, 0);
    [-1, 1].forEach(s=>{ [26, 32, 38].forEach(x=>{ add(harbour, BOX(3.4, 3, 0.3), mat(0xffffff), x, 6.4, s*8.02); add(harbour, BOX(2.8, 2.4, 0.3), mat(GL), x, 6.7, s*8.1, false); add(harbour, BOX(3.4, 3.2, 0.3), mat(0xffffff), x, 1.8, s*8.02); add(harbour, BOX(2.8, 2.6, 0.3), mat(GL), x, 2.1, s*8.1, false); }); });
    add(harbour, BOX(0.3, 6.6, 5), mat(0xffffff), 42.02, 1.2, 0); add(harbour, BOX(0.3, 6, 4.2), mat(0x3a4a5a), 42.1, 1.2, 0, false); add(harbour, BOX(0.3, 6, 0.15), mat(0xffffff), 42.18, 1.2, 0, false); add(harbour, BOX(3, 0.4, 6.4), mat(TR), 43.4, 7.9, 0);
    [-5.5, 5.5].forEach(z=>{ add(harbour, BOX(0.3, 3, 3.2), mat(0xffffff), 42.02, 6.4, z); add(harbour, BOX(0.3, 2.4, 2.6), mat(GL), 42.1, 6.7, z, false); add(harbour, BOX(0.3, 3, 3.2), mat(0xffffff), 21.98, 6.4, z); add(harbour, BOX(0.3, 2.4, 2.6), mat(GL), 21.9, 6.7, z, false); });
    add(harbour, CYL(0.12, 0.12, 5, 5), mat(0xffffff), 32, 17.6, 0); add(harbour, BOX(2.6, 1.6, 0.1), mat(0xe2574c), 33.4, 20.8, 0, false);
  }"""
DORM_OLD = "add(g, BOX(8, 7, 0.5), mat(0x5a3e28), 0, 0, 9.2);"
DORM = """ { /* detail pass 2 2026-12-09: the back wall of the dormitory was one blank slab */
        const GL = 0x2b3a5a;
        for(let f=0; f<2; f++){ for(let w=0; w<8; w++){ const x = -28 + w*8; if(!f && (w === 3 || w === 4)) continue; add(g, BOX(4, 4.8, 0.3), mat(0xffffff), x, 2.7 + f*11.6, -9.02); add(g, BOX(3.4, 4.2, 0.3), mat(GL), x, 3 + f*11.6, -9.1, false); if(w%3 === 1) add(g, BOX(2.4, 1.4, 1.2), mat(0xd9dde3), x, 1 + f*11.6, -9.7); }
          [-4, 4].forEach(z=> [-32.05, 32.05].forEach(x=>{ add(g, BOX(0.3, 4.2, 3.4), mat(GL), x, 3 + f*11.6, z, false); })); }
        add(g, BOX(9, 7.2, 0.3), mat(0xffffff), 0, 0, -9.02); add(g, BOX(8, 6.6, 0.3), mat(0x5a3e28), 0, 0, -9.1, false); add(g, BOX(0.15, 6.6, 0.3), mat(0x3a2a1c), 0, 0, -9.18, false); add(g, BOX(10, 0.4, 3), mat(0x1d2f55), 0, 7.4, -10.4); add(g, BOX(10, 0.5, 2.6), mat(0xd9d4c8), 0, 0, -10.4);
        [-30.5, 30.5].forEach(x=> add(g, CYL(0.25, 0.25, 22, 6), mat(0x8a93a3), x, 0, -9.3)); [-18, 16].forEach(x=>{ add(g, BOX(2.4, 6, 2.4), mat(0xb5654a), x, 26, -3); add(g, BOX(2.9, 0.6, 2.9), mat(0x6e4a3a), x, 32, -3); });
        add(g, BOX(64.8, 0.8, 18.8), mat(0xd9d4c8), 0, -0.1, 0); }"""
CAS_OLD = "  add(castle, BOX(28.6, 0.8, 18.6), mat(Wd), 0, 6.4, -6);"
CAS = """
  { /* detail pass 2 2026-12-09: the manor's back and side walls had no windows */
    const dim = new THREE.MeshBasicMaterial({color:0xc98a3a}), dark = mat(0x1d1a22);
    [[-10,8],[-5,8],[0,8],[5,8],[10,8],[-10,2.4],[10,2.4]].forEach(([x,y],i)=>{ add(castle, BOX(2.6, 3.4, 0.2), mat(Wd), x, y - 0.3, -15.02); add(castle, BOX(2, 2.8, 0.2), i%3 === 1 ? dark : dim, x, y, -15.1, false); add(castle, BOX(0.15, 2.8, 0.1), mat(Wd), x, y, -15.22, false);
      if(i%3 === 1){ const p = add(castle, BOX(2.8, 0.3, 0.1), mat(0x6e4a2f), x, y + 1.3, -15.26, false); p.rotation.z = 0.5; } });
    [-11, -2].forEach(z=> [8, 2.4].forEach((y,i)=>{ add(castle, BOX(0.2, 3.4, 2.6), mat(Wd), -14.02, y - 0.3, z); add(castle, BOX(0.2, 2.8, 2), (z < -5) === !!i ? dim : dark, -14.1, y, z, false); }));
    add(castle, BOX(4.6, 3.6, 0.3), mat(Wd), 0, 0, -15.05); add(castle, BOX(3.8, 3, 0.3), mat(0x3a1414), 0, 0, -15.15, false); add(castle, CYL(0.2, 0.2, 13, 6), mat(T), -13.2, 0, -15.3);
    add(castle, BOX(29.2, 1, 19.2), mat(T), 0, -0.1, -6);
  }"""
R = [(BUMP_OLD, BUMP_OLD + BUMP), (FOOD_OLD, FOOD + FOOD_OLD), (CHU_OLD, CHU + CHU_OLD), (HALL_OLD, HALL + HALL_OLD), (YARD_OLD, YARD_OLD + YARD),
     (HARB_OLD, HARB_OLD + HARB), (DORM_OLD, DORM_OLD + DORM), (CAS_OLD, CAS_OLD + CAS)]
for a, b in R:
    if s.count(a) != 1: sys.exit('not unique or missing (%d): %s' % (s.count(a), a[:70]))
    s = s.replace(a, b.replace('\n', NL))
io.open(P, 'w', encoding='utf-8', newline='').write(s)
print('applied', len(R))
