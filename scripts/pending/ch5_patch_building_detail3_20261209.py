"""2026-12-09 (사용자: 3차 후보 8곳 다 해): 등대, 케이블카 승강장, 4D 시네마 돔, 놀이기구 옆 정비동·관리동, 갤럭시 스윙·플라잉 카펫 받침,
분수 광장 물방울, 스플래시 리버 바위, 미스터리 메이즈 입구에 세부를 더한다.  python -I -X utf8 ch5_patch_building_detail3_20261209.py (한 번만)"""
import io, pathlib, sys
P = pathlib.Path(__file__).resolve().parents[2] / 'chapter05/index.html'
s = io.open(P, encoding='utf-8', newline='').read()
if 'detail pass 3 2026-12-09' in s: sys.exit('already applied')
NL = '\r\n' if '\r\n' in s else '\n'
R = []

A = "  add(lighthouse, CONE(4.4,4,12), mat(C.red), 0, 51.8, 0);"
R.append((A, A + """
  { /* detail pass 3 2026-12-09: the lighthouse was a bare striped tower; a door, windows, a gallery with a rail, a finial, a keeper's hut */
    const GL = 0x2b3a5a, WD = 0x5a3e28;
    add(lighthouse, BOX(3.4, 5.4, 0.8), mat(0xffffff), 0, 4, 6.2); add(lighthouse, BOX(2.6, 4.8, 0.8), mat(WD), 0, 4, 6.35, false); add(lighthouse, BOX(5, 0.8, 3.4), flat(C.rock), 0, 3.6, 8.4);
    [[14, 5.9], [26, 5.0], [38, 4.1]].forEach(([y, r], i)=>{ const a = i*2.1 + 0.4; [a, a + Math.PI].forEach(q=>{ const w = add(lighthouse, BOX(1.5, 2.2, 0.5), mat(GL), Math.sin(q)*r, y, Math.cos(q)*r, false); w.rotation.y = q; const f = add(lighthouse, BOX(1.9, 0.3, 0.7), mat(0xffffff), Math.sin(q)*r, y - 0.3, Math.cos(q)*r); f.rotation.y = q; }); });
    add(lighthouse, CYL(6.8, 6.2, 0.6, 18), mat(C.dark), 0, 45.4, 0); add(lighthouse, new THREE.TorusGeometry(6.5, 0.14, 6, 28).rotateX(Math.PI/2), mat(0xffffff), 0, 48, 0, false);
    for(let i=0;i<14;i++){ const a = i/14*Math.PI*2; add(lighthouse, CYL(0.12, 0.12, 2, 5), mat(0xffffff), Math.cos(a)*6.5, 46, Math.sin(a)*6.5); }
    add(lighthouse, CYL(0.12, 0.12, 2.4, 5), mat(C.dark), 0, 55.6, 0); add(lighthouse, SPH(0.55, 8, 6), mat(C.gold), 0, 58, 0, false);
    add(lighthouse, BOX(6.4, 4.6, 5.4), mat(0xffffff), -9.6, 4, 0); add(lighthouse, CONE(5.2, 2.8, 4).rotateY(Math.PI/4), mat(C.red), -9.6, 8.6, 0);
    add(lighthouse, BOX(1.8, 3.2, 0.3), mat(WD), -9.6, 4, 2.75, false); add(lighthouse, BOX(1.6, 1.4, 0.3), mat(GL), -11.6, 5.8, 2.75, false); add(lighthouse, BOX(0.3, 1.4, 1.8), mat(GL), -12.85, 5.8, 0, false); add(lighthouse, BOX(0.8, 2, 0.8), mat(0x8a7a6a), -8.2, 9.4, -1);
  }"""))

A = "add(g, new THREE.CylinderGeometry(3, 3, 1, 12).rotateX(Math.PI/2), mat(0x555a66), 0, h - 3, 5.4); return g; };"
R.append((A, """add(g, new THREE.CylinderGeometry(3, 3, 1, 12).rotateX(Math.PI/2), mat(0x555a66), 0, h - 3, 5.4);
    /* detail pass 3 2026-12-09: the cable stations were white boxes; windows, a door with a canopy, a blue band, roof gear */
    for(let y = 2.2; y + 3 < h - 2; y += 4.6) [-1, 1].forEach(sx=>{ add(g, BOX(0.3, 2.8, 5.6), mat(0xffffff), sx*6.05, y, 0); add(g, BOX(0.3, 2.2, 5), mat(0x9fd3f5), sx*6.14, y + 0.3, 0, false); add(g, BOX(0.3, 2.2, 0.25), mat(0xffffff), sx*6.2, y + 0.3, 0, false); });
    add(g, BOX(3.8, 5.2, 0.3), mat(0xffffff), 0, 0, -5.05); add(g, BOX(3, 4.6, 0.3), mat(0x2f62b8), 0, 0, -5.14, false); add(g, BOX(5, 0.4, 2.4), mat(0x2f62b8), 0, 5.4, -6.1); add(g, BOX(6, 0.5, 2.6), mat(0xcfc6b4), 0, 0, -6.4);
    add(g, BOX(12.2, 0.7, 10.2), mat(0x2f62b8), 0, h - 1.4, 0); add(g, BOX(12.6, 0.5, 10.6), mat(0xcfc6b4), 0, -0.1, 0); add(g, BOX(3.4, 1.4, 2.6), mat(0xd9dde3), -3.4, h + 1.2, -2.6); add(g, CYL(0.12, 0.12, 4, 5), mat(0x8a93a3), 4.6, h + 1.2, -4);
    return g; };"""))

A = "{bg:'#1d2f55', fg:'#7fd7ff', size:70, w:384, h:100})}), 0, 6.6, 20.05, false);"
R.append((A, A + """
  { /* detail pass 3 2026-12-09: the dome had a sign and nothing else; doors, a ticket booth, a ring of windows, a back door, a finial, steps */
    const GL = 0x9fd3f5;
    [-1.5, 1.5].forEach(x=>{ add(g, BOX(2.6, 4.8, 0.2), mat(0x7fd7ff), x, 0, 20.06, false); add(g, BOX(0.2, 2, 0.2), mat(0xffffff), x - Math.sign(x)*0.9, 1.6, 20.2, false); }); add(g, BOX(13, 0.5, 3), mat(0xcfc6b4), 0, 0, 21.4); add(g, BOX(12.6, 0.6, 6.6), mat(0x7fd7ff), 0, 9, 17);
    add(g, BOX(4.4, 4.8, 4), mat(0xffffff), 12, 0, 19); add(g, BOX(5, 0.5, 4.8), mat(0x1d2f55), 12, 4.8, 19); add(g, BOX(3, 1.8, 0.2), mat(0x2b3a5a), 12, 2, 21.05, false); add(g, BOX(3.6, 0.3, 0.9), mat(0xf4efe4), 12, 1.7, 21.3);
    for(let i=0;i<18;i++){ const a = i/18*Math.PI*2; if(Math.abs(Math.sin(a)) < 0.45 && Math.cos(a) > 0) continue; if(Math.abs(Math.sin(a)) < 0.2) continue; const w = add(g, BOX(2.6, 2, 0.4), mat(GL), Math.sin(a)*17.5, 2.6, Math.cos(a)*17.5, false); w.rotation.y = a; }
    add(g, BOX(4.4, 5.2, 0.6), mat(0xffffff), 0, 0, -17.6); add(g, BOX(3.6, 4.6, 0.6), mat(0x1d2f55), 0, 0, -17.75, false); add(g, BOX(5.4, 0.5, 2.4), mat(0xcfc6b4), 0, 0, -18.9);
    add(g, CYL(1.2, 1.6, 0.8, 12), mat(0xffffff), 0, 22.4, 0); add(g, CYL(0.15, 0.15, 3, 5), mat(0xffffff), 0, 23.2, 0); add(g, SPH(0.7, 8, 6), glowMat(0x7fd7ff), 0, 26.4, 0, false);
  }"""))

A = "    for(let i=0;i<3;i++) add(g, BOX(1.3, 1.3, 1.3), mat(0x9a6b45), -11 + i*1.5,"
R.append((A, """    { /* detail pass 3 2026-12-09: the service yards beside the rides were bare boxes */
      const GL = 0x2b3a4a; [-9, -5, -1].forEach(x=> add(g, BOX(2.6, 1.4, 0.2), mat(GL), x, 3.4, -6.08, false)); [-4, 0].forEach(z=> add(g, BOX(0.2, 1.4, 2.4), mat(GL), -11.58, 3.4, z, false));
      [-9, -1].forEach(x=>{ add(g, CYL(0.6, 0.6, 0.9, 8), mat(0x8a93a3), x, 6.1, -2); add(g, CYL(0.85, 0.85, 0.25, 8), mat(0x3a4250), x, 7, -2); }); add(g, BOX(13.4, 0.5, 8.4), mat(0x6a727c), -5, -0.1, -2);
      add(g, BOX(0.2, 1.4, 2.2), mat(0x9fd3f5), 9.8, 2, -2.5, false); add(g, BOX(2.4, 1.4, 0.2), mat(0x9fd3f5), 6.5, 2, -5.55, false); add(g, BOX(6.9, 0.4, 6.4), mat(0x6e4a2f), 6.5, 4.4, -2.5); add(g, BOX(2.6, 0.3, 1.2), mat(0xd9d4c8), 6.5, 0, 1.1); }
""" + A))

A = "  [-15, 15].forEach(z=> add(g, BOX(22, 1.2, 1.2), mat(0xb07ad8), 0, 14, z));"
R.append((A, A + """
  { /* detail pass 3 2026-12-09: the swing stood on a bare disc; an operator booth, boarding steps, a yellow safety rail, bulbs on the beams */
    add(g, BOX(5, 4.4, 3.6), mat(0xffffff), 0, 1.4, 21); add(g, BOX(5.8, 0.5, 4.4), mat(0xb07ad8), 0, 5.8, 21); add(g, BOX(3.6, 1.8, 0.2), mat(0x2b3a5a), 0, 3.2, 19.15, false); add(g, BOX(1.4, 3.2, 0.2), mat(0x5a3e28), 2.55, 1.4, 21, false).rotation.y = Math.PI/2;
    [-13, 13].forEach(x=>{ add(g, BOX(6, 0.7, 3), mat(0xcfc6b4), x, 0, 22.6).rotation.y = -Math.sign(x)*0.5; });
    add(g, new THREE.TorusGeometry(23.4, 0.14, 6, 56).rotateX(Math.PI/2), mat(0xffd400), 0, 3.2, 0, false); for(let i=0;i<28;i++){ const a = i/28*Math.PI*2; add(g, CYL(0.14, 0.14, 1.8, 5), mat(0xffd400), Math.cos(a)*23.4, 1.4, Math.sin(a)*23.4); }
    [-15, 15].forEach(z=>{ for(let x=-9; x<=9; x+=3) add(g, SPH(0.45, 6, 5), glowMat(0xfff0b8), x, 15.4, z, false); });
  }"""))

A = "  add(carpetRide, BOX(22, 0.6, 7), mat(0x3a3f4a), 0, 0.35, 0);"
R.append((A, A + """
  { /* detail pass 3 2026-12-09: a boarding deck with steps, an operator booth, a queue rail */
    add(carpetRide, BOX(15, 0.9, 2), mat(0xcfc6b4), -1.5, 0.5, 7.2); add(carpetRide, BOX(4, 0.45, 1.4), mat(0xcfc6b4), -1.5, 0.5, 8.4);
    add(carpetRide, BOX(3.4, 4.2, 3), mat(0xffffff), 10.6, 0.5, 7); add(carpetRide, BOX(4.2, 0.5, 3.8), mat(0x6a4bc4), 10.6, 4.7, 7); add(carpetRide, BOX(2.4, 1.6, 0.2), mat(0x2b3a5a), 10.6, 2.4, 5.45, false);
    [-12, -8, -4, 0, 4].forEach(x=> add(carpetRide, CYL(0.14, 0.14, 1.6, 5), mat(0xffd400), x, 0.5, -7.6)); add(carpetRide, BOX(16.4, 0.16, 0.16), mat(0xffd400), -4, 2, -7.6, false);
  }"""))

A = "new THREE.PointsMaterial({color:0xcff2ff, size:1.4, transparent:true, opacity:.85})"
R.append((A, "new THREE.PointsMaterial({color:0xe2f7ff, size:1.5, transparent:true, opacity:.9, depthWrite:false, map:(()=>{ const c = document.createElement('canvas'); c.width = c.height = 32; const x = c.getContext('2d'), gr = x.createRadialGradient(16, 16, 2, 16, 16, 15); gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(0.6, 'rgba(255,255,255,.85)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = gr; x.fillRect(0, 0, 32, 32); return new THREE.CanvasTexture(c); })()})   /* detail pass 3 2026-12-09: the spray was square tiles; round soft drops */"))

A = "  add(F, ICO(1, 2).scale(22, 22, 16), flat(0x9c8f7a), 2, -2, -22).rotation.y = 0.4;"
R.append((A, A + """
  { /* detail pass 3 2026-12-09: the rock under the flume was one smooth lump; ledges, boulders at its foot, low pines and grass on its flanks */
    const on = (lx, lz)=>{ const k = 1 - (lx/22)**2 - (lz/16)**2, c = Math.cos(0.4), s = Math.sin(0.4); return [2 + lx*c + lz*s, -2 + 22*Math.sqrt(Math.max(0, k)), -22 - lx*s + lz*c]; };
    [[-19, 4, 0], [-14, -11, 1], [16, -9, 2], [19.5, 3, 3], [-6, -14.6, 4], [8, 14, 5]].forEach(([lx, lz, i])=>{ const p = on(lx, lz); add(F, ICO(1, 0).scale(4.2 + (i%3), 2.6 + (i%2), 3.6 + (i%2)), flat(i%2 ? 0xaa9e88 : 0x8a7d6a), p[0], p[1] - 1.4, p[2]).rotation.set(i, i*1.7, 0); });
    [[-17, -6], [-10, -13], [13, -11.5], [18, -5], [-19.5, 5]].forEach(([lx, lz], i)=>{ const p = on(lx, lz); add(F, CYL(0.3, 0.4, 1.6, 6), mat(C.trunk), p[0], p[1] - 0.4, p[2]); add(F, CONE(1.8, 3.6, 7), flat(i%2 ? 0x2f7a3a : 0x3f8f4a), p[0], p[1] + 1, p[2]); });
    for(let i=0;i<14;i++){ const a = i*2.4, lx = Math.cos(a)*20.6, lz = Math.sin(a)*15; if(lz > 6) continue; const p = on(lx*0.97, lz*0.97); add(F, CONE(0.7, 1.4, 5), flat(0x6fae4a), p[0], p[1] - 0.2, p[2]); }
  }"""))

A = "  islRoot.userData.mazeDeck = {cx:MX, cz:MZ, rot:MR, half:S/2 + 1, top:G + 0.3};"
R.append((A, A + """
  { /* detail pass 3 2026-12-09: nothing marked the way in; a timber arch with the name and two lanterns at the entrance */
    const [ei, ej, es] = ent, ag = new THREE.Group(); let ax = -S/2 + (ej + 0.5)*cell, az = -S/2 + (ei + 0.5)*cell, ry = 0;
    if(es === 'W'){ ax = -S/2 - 1.6; ry = -Math.PI/2; } else if(es === 'E'){ ax = S/2 + 1.6; ry = Math.PI/2; } else if(es === 'N'){ az = -S/2 - 1.6; ry = Math.PI; } else az = S/2 + 1.6;
    ag.position.set(ax, 0, az); ag.rotation.y = ry; maze.add(ag);
    [-3.9, 3.9].forEach(x=>{ add(ag, CYL(0.45, 0.55, 6.6, 8), mat(0x6e4a2f), x, 0, 0); add(ag, CYL(0.12, 0.12, 1, 5), mat(0x3a2a1c), x, 4.4, 1); add(ag, SPH(0.5, 8, 6), glowMat(0xfff0b8), x, 4, 1, false); });
    add(ag, BOX(9.6, 1.7, 0.6), mat(0x8a5a36), 0, 6, 0); add(ag, BOX(10.4, 0.4, 1.2), mat(0x5a3e28), 0, 7.7, 0);
    add(ag, new THREE.PlaneGeometry(8.4, 1.3), new THREE.MeshBasicMaterial({map:signTex('미스터리 메이즈', {bg:'#8a5a36', fg:'#fff3d6', size:64, w:512, h:80}), side:THREE.DoubleSide}), 0, 6.85, 0.32, false);
  }"""))

for a, b in R:
    if s.count(a) != 1: sys.exit('not unique or missing (%d): %s' % (s.count(a), a[:70]))
    s = s.replace(a, b.replace('\n', NL))
io.open(P, 'w', encoding='utf-8', newline='').write(s)
print('applied', len(R))
