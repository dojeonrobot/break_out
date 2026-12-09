# 2026-12-09 섬 디자인 점검: 떠 있는 물체 고치기 (사용자: 꽃이 공중부양하는 것 같은 문제를 찾아 고칠 것)
# 사용: python -X utf8 scripts/pending/ch5_patch_island_float_20261209.py
import io, sys
F = 'C:/Users/dlgus/break_out/chapter05/index.html'
s = io.open(F, encoding='utf-8', newline='').read()
n0 = len(s)

def rep(old, new, name):
    global s
    c = s.count(old)
    if c != 1:
        sys.exit(f'[{name}] 찾은 횟수 {c} (1이어야 함)')
    s = s.replace(old, new)
    print('ok', name)

# 1 나무 밑 꽃: 줄기를 달고, 길 위에 떨어진 것은 뺀다
rep("const blossoms=new THREE.InstancedMesh(SPH(.36,6,4),new THREE.MeshLambertMaterial({color:0xffffff}),flowerSites.length);\n  flowerSites.forEach(([x,z],i)=>{dummy.position.set(x,G+.6,z);dummy.rotation.set(0,0,0);dummy.scale.set(1,.6,1);dummy.updateMatrix();blossoms.setMatrixAt(i,dummy.matrix);blossoms.setColorAt(i,new THREE.Color([0xeebba6,0xe8d58c,0xe9ded1,0xbb9dbd][i%4]));});\n  crowns.castShadow=trunks.castShadow=true;islRoot.add(crowns,trunks,blossoms);",
    "/* 2026-12-09 (user: 꽃이 공중부양): every blossom stands on a stem, and none lands on a path */\n  const bloomSites=flowerSites.filter(([x,z])=>!nearPath(x,z,3.5));\n  const blossoms=new THREE.InstancedMesh(SPH(.36,6,4),new THREE.MeshLambertMaterial({color:0xffffff}),bloomSites.length),bStems=new THREE.InstancedMesh(CYL(.05,.06,.5,4),mat(0x5d8f47),bloomSites.length);\n  bloomSites.forEach(([x,z],i)=>{dummy.rotation.set(0,0,0);dummy.position.set(x,G,z);dummy.scale.set(1,1,1);dummy.updateMatrix();bStems.setMatrixAt(i,dummy.matrix);dummy.position.set(x,G+.6,z);dummy.scale.set(1,.6,1);dummy.updateMatrix();blossoms.setMatrixAt(i,dummy.matrix);blossoms.setColorAt(i,new THREE.Color([0xeebba6,0xe8d58c,0xe9ded1,0xbb9dbd][i%4]));});\n  crowns.castShadow=trunks.castShadow=true;islRoot.add(crowns,trunks,blossoms,bStems);",
    '꽃 줄기')

# 2 선로 등: 침목 끝에서 나온 받침에 세운다
rep("P.forEach((p, i)=>{ if(i%6) return; const a = i/N*Math.PI*2, r = trackR(a) + 2.8; o.position.set(Math.cos(a)*r, G + TRACK_H + 1.6, Math.sin(a)*r); o.rotation.set(0, 0, 0); o.updateMatrix(); lamps.setMatrixAt(nl++, o.matrix); }); lamps.count = nl; islRoot.add(lamps);",
    "/* 2026-12-09: the lamps hung in the air beside the rails; each one now stands on a post at the end of a bracket off its sleeper, clear of the cars */\n  const lArm = new THREE.InstancedMesh(new THREE.BoxGeometry(1.6, 0.2, 0.3), mat(0x3a3f4a), Math.ceil(N/6)), lPost = new THREE.InstancedMesh(CYL(0.1, 0.1, 1.3, 5), mat(0x3a3f4a), Math.ceil(N/6));\n  P.forEach((p, i)=>{ if(i%6) return; const a = i/N*Math.PI*2, r = trackR(a) + 3.5, ca = Math.cos(a), sa = Math.sin(a);\n    o.rotation.set(0, -a, 0); o.position.set(ca*(r - 0.7), G + TRACK_H + 0.35, sa*(r - 0.7)); o.updateMatrix(); lArm.setMatrixAt(nl, o.matrix);\n    o.rotation.set(0, 0, 0); o.position.set(ca*r, G + TRACK_H + 0.4, sa*r); o.updateMatrix(); lPost.setMatrixAt(nl, o.matrix);\n    o.position.set(ca*r, G + TRACK_H + 2.0, sa*r); o.updateMatrix(); lamps.setMatrixAt(nl++, o.matrix); });\n  lamps.count = lArm.count = lPost.count = nl; islRoot.add(lamps, lArm, lPost);",
    '선로 등 받침')

# 3 플라잉 카펫: 가로대는 두 다리 사이를 잇고, 전구는 앞다리에 붙인다
rep("for(let i=1;i<5;i++) add(carpetRide, BOX(1.0, 0.25, 0.25), mat(0xffffff), sx*10.5, 2.6 + i*2.4, 0, false);\n    for(let i=0;i<6;i++) add(carpetRide, SPH(0.28, 7, 5), glowMat(0xfff0b8), sx*10.5, 1.8 + i*2.0, 2.1, false);",
    "/* 2026-12-09: the rungs and bulbs floated between the legs; the rungs now span from leg to leg and the bulbs sit on the front leg */\n    for(let i=1;i<5;i++){ const y = 2.6 + i*2.4; add(carpetRide, BOX(0.25, 0.25, 6.8*(1 - (y - 0.6)/PH) + 0.3), mat(0xffffff), sx*10.5, y, 0, false); }\n    for(let i=0;i<6;i++){ const y = 1.8 + i*2.0; add(carpetRide, SPH(0.28, 7, 5), glowMat(0xfff0b8), sx*10.5, y, 3.4*(1 - (y - 0.6)/PH) + 0.62, false); }",
    '카펫 가로대·전구')

# 4 하모니 파운틴 톱니: 이를 고리와 같은 면에 둘러 붙인다
rep("add(gear, BOX(0.9, 0.9, 0.9), mat(0xd9a93a), Math.cos(a)*2.7, -0.45, Math.sin(a)*2.7); }",
    "add(gear, BOX(0.9, 0.9, 0.9), mat(0xd9a93a), Math.cos(a)*2.5, Math.sin(a)*2.5, 0).rotation.z = a - Math.PI/2; }   /* 2026-12-09: the teeth sat in the wrong plane, off the ring */",
    '분수 톱니')

# 5 사파리 꼬리: 엉덩이에서 아래로 늘어지고, 술은 꼬리 끝에
rep("const tail = add(g, CYL(0.12, 0.15, 5, 5), mat(Y), -4, 7, 0); tail.rotation.z = 0.25; add(g, SPH(0.45, 6, 5), mat(HOOF), -4.6, 4.8, 0);",
    "const tail = add(g, CYL(0.12, 0.15, 5, 5), mat(Y), -3.7, 9.8, 0); tail.rotation.z = Math.PI - 0.25; add(g, SPH(0.45, 6, 5), mat(HOOF), -4.95, 4.9, 0);   /* 2026-12-09: the tail hangs from the rump and the tuft sits on its tip */",
    '기린 꼬리')
rep("add(g, CYL(0.15, 0.2, 4, 5), mat(E), -5, 6.5, 0).rotation.z = 0.3;",
    "add(g, CYL(0.15, 0.2, 4, 5), mat(E), -4.9, 9.2, 0).rotation.z = Math.PI - 0.2;", '코끼리 꼬리')
rep("add(g, CYL(0.1, 0.12, 4, 5), mat(0x222222), -3.2, 5.2, 0).rotation.z = 0.3;",
    "add(g, CYL(0.1, 0.12, 4, 5), mat(0x222222), -3.0, 7.4, 0).rotation.z = Math.PI - 0.3;", '얼룩말 꼬리')
rep("tail.rotation.z = 1; add(g, SPH(0.55, 6, 5), mat(0x7a4a24), -7.6, 3.2, 0);",
    "tail.rotation.z = 1; add(g, SPH(0.55, 6, 5), mat(0x7a4a24), -7.6, 6.9, 0);", '사자 꼬리 술')
rep("add(g, CYL(0.12, 0.14, 3.4, 5), mat(0x3b2f2a), -4.2, 5.2, 0).rotation.z = 0.4; return g; }",
    "add(g, CYL(0.12, 0.14, 3.4, 5), mat(0x3b2f2a), -4.0, 6.4, 0).rotation.z = Math.PI - 0.3; return g; }", '물소 꼬리')

# 6 절벽 앞 바위: 물에 잠기는 높이까지만 (난수 순서는 그대로)
rep("if(i%3===0){ const r = R + 40 + rr()*8; add(islRoot, ICO(3 + rr()*6, 0), flat(rr() < 0.5 ? 0x9c8468 : 0x8a7560), Math.cos(a)*r, rr()*10, Math.sin(a)*r).rotation.set(rr()*3, rr()*3, 0); }",
    "if(i%3===0){ const r = R + 40 + rr()*8, bs = 3 + rr()*6, bm = flat(rr() < 0.5 ? 0x9c8468 : 0x8a7560), by = Math.min(rr()*10, bs*0.45); add(islRoot, ICO(bs, 0), bm, Math.cos(a)*r, by, Math.sin(a)*r).rotation.set(rr()*3, rr()*3, 0); }   /* 2026-12-09: small boulders hung in the air beside the cliff; each one now reaches the water */",
    '절벽 바위')

# 7 절벽 위 둥근 나무: 줄기를 단다
rep("else { o.scale.set(sc, sc, sc); o.position.y += sc*0.6; o.updateMatrix(); cRound.setMatrixAt(nr, o.matrix); cRound.setColorAt(nr++, c2.clone().multiplyScalar(0.8 + s*0.3)); }\n  });\n  cTree.count = np; cRound.count = nr; cTree.castShadow = cRound.castShadow = true; islRoot.add(cTree, cRound);\n  CLIFF_TREES = [cTree, cRound];",
    "else { o.scale.set(sc*0.09, sc, sc*0.09); o.position.y -= 1.5; o.updateMatrix(); cTrunk.setMatrixAt(nr, o.matrix); o.scale.set(sc, sc, sc); o.position.y += 1.5 + sc*0.6; o.updateMatrix(); cRound.setMatrixAt(nr, o.matrix); cRound.setColorAt(nr++, c2.clone().multiplyScalar(0.8 + s*0.3)); }\n  });\n  cTree.count = np; cRound.count = cTrunk.count = nr; cTree.castShadow = cRound.castShadow = true; islRoot.add(cTree, cRound, cTrunk);\n  CLIFF_TREES = [cTree, cRound, cTrunk];",
    '절벽 나무 줄기')
rep("  let np = 0, nr = 0;\n  cliffSpots.forEach(([x,z,s])=>{\n    const sc = 5 + s*6;",
    "  let np = 0, nr = 0;\n  const cTrunk = new THREE.InstancedMesh(CYL(0.8, 1, 1, 6), mat(C.trunk), cliffSpots.length);   /* 2026-12-09: the round crowns floated 0.6 of their size above the cliff top with nothing under them */\n  cliffSpots.forEach(([x,z,s])=>{\n    const sc = 5 + s*6;",
    '절벽 나무 줄기 메시')

# 8 관람차 언덕 계단: 난간 없는 흰 기둥을 뺀다
rep("    if(i%2===0) add(ferrisHill, CYL(0.25, 0.25, 3, 5), mat(0xffffff), Math.cos(a)*(r+4.6), y, Math.sin(a)*(r+4.6), false);\n",
    "    /* 2026-12-09: the lone white posts beside every other step are gone (no rail joined them, two stood in the air) */\n",
    '계단 흰 기둥')

# 9 관람차 언덕 나무: 비탈 위에 세우고, 계단과 겹치는 자리는 비운다
rep("for(let i=0;i<10;i++){ const a = i/10*Math.PI*2 + 0.3; add(ferrisHill, ICO(4.5, 1), flat(i%2 ? C.leaf : C.leaf2), Math.cos(a)*57, 19 + 4, Math.sin(a)*57); add(ferrisHill, CYL(0.5, 0.7, 4, 6), mat(C.trunk), Math.cos(a)*57, 16, Math.sin(a)*57); }",
    "for(let i=1;i<8;i++){ const a = i/10*Math.PI*2 + 0.3; add(ferrisHill, ICO(4.5, 1), flat(i%2 ? C.leaf : C.leaf2), Math.cos(a)*57, 29.5, Math.sin(a)*57); add(ferrisHill, CYL(0.5, 0.7, 4.5, 6), mat(C.trunk), Math.cos(a)*57, 22, Math.sin(a)*57); }   /* 2026-12-09: the trees were buried in the slope (the surface at r 57 is y 23) and three of them came up through the stairs */",
    '언덕 나무')

# 10 구조대 의자: 다리를 모래 속까지, 사다리는 옆대를 달아 옆면에 기대 세운다
rep("[[-2,-2],[2,-2],[-2,2],[2,2]].forEach(([x,z])=> add(lg, CYL(0.3, 0.3, 10, 6), mat(0xffffff), x, 0, z));",
    "[[-2,-2],[2,-2],[-2,2],[2,2]].forEach(([x,z])=> add(lg, CYL(0.3, 0.3, 13, 6), mat(0xffffff), x, -3, z));   /* 2026-12-09: the legs stopped above the sloping sand */",
    '구조대 의자 다리')
rep("for(let i=0;i<6;i++) add(lg, BOX(2.4, 0.3, 1), mat(0xffffff), 0, 1.6 + i*1.6, 4 + i*0.4).rotation.x = -0.6;",
    "for(let i=0;i<6;i++) add(lg, BOX(0.8, 0.25, 2.4), mat(0xffffff), 5.3 - i*0.5, 1.6 + i*1.6, 0);   /* 2026-12-09: the rungs floated behind the chair, leaning away from it; the ladder now has rails and leans on the side of the seat */\n   [-1.3, 1.3].forEach(z=>{ add(lg, BOX(0.25, 13.7, 0.25), mat(0xffffff), 6.74, -3, z).rotation.z = 0.303; });",
    '구조대 의자 사다리')

# 11 츄러스 하우스: 츄러스가 지붕에 꽂혀 서게
rep("const big = add(g, new THREE.CylinderGeometry(1.4, 1.4, 16, 8), mat(0xc98a4b), 6, 18, 0); big.rotation.z = 0.5;\n  for(let i=0;i<8;i++) add(g, BOX(0.3, 16, 0.3), mat(0xa86a2b), 6 + Math.sin(i)*1.4, 18, Math.cos(i)*1.4, false).rotation.z = 0.5;",
    "/* 2026-12-09: the giant churro hung off the roof edge with its ridges sliding out of it; it now stands planted in the roof */\n  const big = new THREE.Group(); big.position.set(2, 17, 0); big.rotation.z = 0.35; g.add(big); add(big, new THREE.CylinderGeometry(1.2, 1.2, 12, 8), mat(0xc98a4b));\n  for(let i=0;i<8;i++) add(big, new THREE.BoxGeometry(0.3, 12, 0.3), mat(0xa86a2b), Math.sin(i)*1.25, 0, Math.cos(i)*1.25, false);",
    '츄러스')

io.open(F, 'w', encoding='utf-8', newline='').write(s)
print('bytes', n0, '->', len(s))
