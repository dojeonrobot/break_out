"""2026-12-09 섬 디자인 점검 4차: 남겨 둔 것 전부.
풍차 자리, 동물 떼 간격, 츄러스 크기, 지정 지점 나무 정리, 뒤에서 안 보이던 간판에 뒷면, 민짜 상자 울타리 다듬기.
사용: python -X utf8 ch5_patch_island_rest_20261209.py  (chapter05/index.html 을 제자리에서 고친다, 한 번만)"""
import io, pathlib, sys
P = pathlib.Path(__file__).resolve().parents[2] / 'chapter05/index.html'
s = io.open(P, encoding='utf-8', newline='').read()
if 'const CLEAR_TREES' in s: sys.exit('already applied')
R = []

# 1) 숲 속 풍차가 사파리 연못 물가에 서 있었다 → 연못 밖으로
R.append(("place(mill, -255, -135, 0.6); mill.scale.setScalar(0.5);", "place(mill, -266, -131, 0.6); mill.scale.setScalar(0.5);   /* 2026-12-09: stood in the safari pond's edge at (-255,-135) */"))
R.append(("pickable(mill, {n:'숲 속 풍차', c:'place', sub:'챕터 4', cx:-255, cz:-135,", "pickable(mill, {n:'숲 속 풍차', c:'place', sub:'챕터 4', cx:-266, cz:-131,"))

# 2) 동물 떼가 서로 겹쳤다 → 간격을 넓힘
R.append(("const spacing=species==='elephant'?6.5:species==='giraffe'?5.9:species==='buffalo'?3.5:3.1;",
          "const spacing=species==='elephant'?7.2:species==='giraffe'?6.4:species==='buffalo'?5:species==='zebra'?5.6:4.6;   /* 2026-12-09: the herds stood inside one another (zebra 3.1 apart, 3.3 long) */"))
R.append(("z=cz+Math.sin(angle)*Math.sqrt(n+.4)*spacing*.65;", "z=cz+Math.sin(angle)*Math.sqrt(n+.4)*spacing*.85;"))

# 3) 츄러스가 집보다 컸다
R.append(("const big = new THREE.Group(); big.position.set(2, 17, 0); big.rotation.z = 0.35; g.add(big);",
          "const big = new THREE.Group(); big.position.set(1.3, 14.9, 0); big.rotation.z = 0.35; big.scale.setScalar(0.62);   /* 2026-12-09: the churro was bigger than the house */ g.add(big);"))

# 4) tidyEmbedded: 지정 지점 나무, 간판 뒷면, 상자 울타리
OLD = "  window.__tidy = {instances:n, sets:gone.size, solids:solids.length, log};"
NEW = r"""  /* trees that reach into a barrier arm or an awning: taken out by hand-picked spots [x, z, r] */
  const CLEAR_TREES = [[441, 114, 7], [358.3, -32.7, 7]]; let cleared = 0;
  islRoot.traverse(o=>{ if(!o.isInstancedMesh || o.count < 20 || !/^(Cylinder|Cone|Icosahedron)Geometry$/.test(o.geometry.type)) return; const gb = o.geometry.boundingBox, h = gb.max.y - gb.min.y; gb.getCenter(c); let dirty = false;
    for(let i=0;i<o.count;i++){ o.getMatrixAt(i, m4); const e = m4.elements; if(Math.abs(e[0]) + Math.abs(e[1]) + Math.abs(e[2]) < 1e-6 || h*Math.hypot(e[4], e[5], e[6]) < 3) continue; v.copy(c).applyMatrix4(m4).applyMatrix4(o.matrixWorld);
      if(CLEAR_TREES.some(([x, z, r])=> Math.hypot(v.x - x, v.z - z) < r)){ o.setMatrixAt(i, zero); dirty = true; cleared++; } }
    if(dirty) o.instanceMatrix.needsUpdate = true; });
  /* signs drawn on one face of a bare panel vanished from behind (user: 특정 시점에서만 보임). Where nothing stands behind such a panel, a second face is added that reads the right way round from the back. */
  const blockers = [], signs = [], n3 = new THREE.Matrix3(), nrm = new THREE.Vector3(), from = new THREE.Vector3(), q = new THREE.Quaternion(), sc = new THREE.Vector3();
  islRoot.traverse(o=>{ if(!o.isMesh || o.isInstancedMesh || !o.geometry) return; const t = o.geometry.type, m = o.material;
    if(t === 'PlaneGeometry'){ if(m && !Array.isArray(m) && m.map && m.side === THREE.FrontSide && !(m.transparent && m.opacity < .5) && Math.max(o.geometry.parameters.width, o.geometry.parameters.height) >= 1.2) signs.push(o); return; }
    if(/^(Circle|Ring|Shape)Geometry$/.test(t)) return; if(!o.geometry.boundingSphere) o.geometry.computeBoundingSphere(); const bs = o.geometry.boundingSphere; o.matrixWorld.decompose(v, q, sc);
    blockers.push({o, c:bs.center.clone().applyMatrix4(o.matrixWorld), r:bs.radius*Math.max(Math.abs(sc.x), Math.abs(sc.y), Math.abs(sc.z))}); });
  let backs = 0;
  signs.forEach(o=>{ const na = o.geometry.attributes.normal; if(!na) return; n3.getNormalMatrix(o.matrixWorld); nrm.fromBufferAttribute(na, 0).applyMatrix3(n3).normalize(); if(Math.abs(nrm.y) > .3) return;
    o.getWorldPosition(c); from.copy(c).addScaledVector(nrm, -1.6); rc.set(from, nrm); rc.far = 1.58; let backed = false;
    for(const b of blockers){ if(b.c.distanceTo(c) > b.r + 1.7) continue; hit.length = 0; try{ b.o.raycast(rc, hit); }catch(e){} if(hit.length){ backed = true; break; } }
    if(backed) return; const back = new THREE.Mesh(o.geometry, o.material); back.position.copy(o.position); back.quaternion.copy(o.quaternion); back.scale.copy(o.scale); back.rotateY(Math.PI); back.renderOrder = o.renderOrder; back.name = 'sign-back'; o.parent.add(back); backs++; });
  /* plain green boxes used as hedges (user: 풀 너무 대충 만든 듯) get the clipped-hedge shape: softened top edges, lumpy faces, flat facets */
  const hedgeGeos = new Map(), hedgeMats = new Map(), GREENS = new Set([0x4f8a3c, 0x5d9e48, 0x3f7f1f, 0x2f8a57, 0x3f8f4a, 0x4a8a3a, 0x58a04a, 0x62854c]); let hedged = 0;
  const hk = (x, y, z)=>{ const w = Math.sin(Math.round(x*50)*12.9898 + Math.round(y*50)*78.233 + Math.round(z*50)*37.719)*43758.5453; return w - Math.floor(w); };
  islRoot.traverse(o=>{ if(!o.isMesh || o.isInstancedMesh || !o.geometry || o.geometry.type !== 'BoxGeometry') return; const m = o.material; if(!m || Array.isArray(m) || m.map || m.transparent || !m.color || !GREENS.has(m.color.getHex())) return;
    const {width:w, height:h, depth:d} = o.geometry.parameters; if(h < .8 || h > 4.5 || Math.min(w, d) < .5 || Math.min(w, d) > 3.6 || Math.max(w, d) < 2) return;
    if(!o.geometry.boundingBox) o.geometry.computeBoundingBox(); if(Math.abs(o.geometry.boundingBox.min.y) > .01) return;   // only boxes that stand on their base (BOX helper)
    const key = w + '|' + h + '|' + d; let g = hedgeGeos.get(key);
    if(!g){ const seg = t=> Math.max(2, Math.min(18, Math.round(t/.95))), b = new THREE.BoxGeometry(w, h, d, seg(w), Math.max(2, Math.min(4, Math.round(h/.6))), seg(d)).translate(0, h/2, 0), p = b.attributes.position;
      for(let i=0;i<p.count;i++){ let x = p.getX(i), y = p.getY(i), z = p.getZ(i); if(y < .05) continue; const k = hk(x, y, z), ex = Math.abs(x) > w/2 - .001, ez = Math.abs(z) > d/2 - .001, top = y > h - .001;
        if(top && ex) y -= Math.min(.22, h*.16); if(top && ez) y -= Math.min(.2, h*.14); if(top && !ex && !ez) y += .04 + k*.16; if(ex && ez){ x -= Math.sign(x)*.1; z -= Math.sign(z)*.1; }
        if(ex && !top && !ez) x += Math.sign(x)*(k - .4)*.13; if(ez && !top && !ex) z += Math.sign(z)*(k - .4)*.13; p.setXYZ(i, x, y, z); }
      g = b.toNonIndexed(); g.computeVertexNormals(); hedgeGeos.set(key, g); }
    const hex = m.color.getHex(); let hm = hedgeMats.get(hex); if(!hm){ hm = new THREE.MeshLambertMaterial({color:hex, flatShading:true}); hedgeMats.set(hex, hm); }
    o.geometry = g; o.material = hm; hedged++; });
  window.__tidy = {instances:n, sets:gone.size, solids:solids.length, log, cleared, backs, signs:signs.length, hedged};"""
R.append((OLD, NEW))

for a, b in R:
    if s.count(a) != 1: sys.exit('not unique or missing: ' + a[:70])
    s = s.replace(a, b)
io.open(P, 'w', encoding='utf-8', newline='').write(s)
print('applied', len(R))
