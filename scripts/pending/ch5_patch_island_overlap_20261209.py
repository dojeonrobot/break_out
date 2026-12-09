"""2026-12-09 섬 디자인 점검 2차: 건물·언덕 속에 박힌 장식 정리.
사용: python -X utf8 ch5_patch_island_overlap_20261209.py  (chapter05/index.html 을 제자리에서 고친다, 한 번만)"""
import io, pathlib, sys
P = pathlib.Path(__file__).resolve().parents[2] / 'chapter05/index.html'
s = io.open(P, encoding='utf-8', newline='').read()
if 'function tidyEmbedded' in s: sys.exit('already applied')
R = []

# 1) 푸드코트 탁자: 왼쪽 줄이 직원 숙소 벽 속에 들어가 있었다 → 3줄 6개
R.append(("  for(let i=0;i<8;i++){\n    const x = -12 + (i%4)*8, z = 2 + Math.floor(i/4)*10, g = new THREE.Group(); g.position.set(x, 0, z); food.add(g);",
          "  for(let i=0;i<6;i++){   /* 2026-12-09: the left column stood inside the staff building wall — three columns now */\n    const x = -4 + (i%3)*8, z = 2 + Math.floor(i/3)*10, g = new THREE.Group(); g.position.set(x, 0, z); food.add(g);"))

# 2) 물품보관소가 항구 건물 속에 있었다
R.append(("hut(-150, 468, 0.9, '물품보관소', 0xf3e6f7, 0x6a4bc4);", "hut(-112, 462, 0.9, '물품보관소', 0xf3e6f7, 0x6a4bc4);   /* 2026-12-09: was inside the harbour building at (-150,468) */"))

# 3) 선착장 말뚝 하나가 꽃 간판 화단 속
R.append(("for(let d=5;d<len;d+=16){const x=a[0]+dx*d/len,z=a[1]+dz*d/len;add(apron,CYL(.65,.85,1.2,8)",
          "for(let d=5;d<len;d+=16){const x=a[0]+dx*d/len,z=a[1]+dz*d/len;if(Math.hypot(x-15,z-486)<4)continue;/* 2026-12-09: this one stood in the floral sign bed */add(apron,CYL(.65,.85,1.2,8)"))

# 4) 돗자리 세트에 꼬리표
R.append(("    } else if(kind===3){                                                           // picnic blanket with a basket and two visitors\n",
          "    } else if(kind===3){                                                           // picnic blanket with a basket and two visitors\n      const loose0 = islRoot.children.length;   /* 2026-12-09: tagged so tidyEmbedded() can take the whole set out when it landed inside a building */\n"))
R.append(("      bushSpots.push([x + 5, z + 4, 2.4]);", "      for(let q=loose0;q<islRoot.children.length;q++) islRoot.children[q].userData.loose = loose0;\n      bushSpots.push([x + 5, z + 4, 2.4]);"))

# 5) 정리 함수와 호출
TIDY = r"""/* 2026-12-09: scattered decorations (flowers, bushes, trees, picnic sets) whose centre landed inside a building, a dome or a mound
   poked through the walls. They are taken out once, before batching. Only instanced scatter and tagged picnic sets are touched. */
function tidyEmbedded(){
  sceneI.updateMatrixWorld(true);
  const solids = [], v = new THREE.Vector3(), c = new THREE.Vector3(), m4 = new THREE.Matrix4(), up = new THREE.Vector3(0, 1, 0), rc = new THREE.Raycaster(), hit = [];
  const probe = new THREE.Mesh(undefined, new THREE.MeshBasicMaterial({side:THREE.DoubleSide})); probe.matrixAutoUpdate = false;
  const topOf = o=>{ let p = o; while(p.parent && p.parent !== islRoot) p = p.parent; return p; };
  islRoot.traverse(o=>{ if(!o.isMesh || o.isInstancedMesh || !o.geometry) return; const t = o.geometry.type, m = o.material; if(!m || Array.isArray(m) || m.transparent) return;
    const hill = t === 'IcosahedronGeometry'; if(!hill && !/^(Box|Cylinder|Sphere)Geometry$/.test(t)) return; if(o.geometry.parameters && o.geometry.parameters.openEnded) return;
    const b = new THREE.Box3().setFromObject(o), s = Math.max(b.max.x - b.min.x, b.max.z - b.min.z), sy = b.max.y - b.min.y;
    if(s > 130 || (hill ? s < 30 : (s < 8 || sy < 3))) return; solids.push({o, b, hill, top:topOf(o)}); });
  const inside = (p, s)=>{ if(!s.b.containsPoint(p)) return false; rc.set(p, up); rc.far = s.b.max.y - p.y + 1; probe.geometry = s.o.geometry; probe.matrixWorld = s.o.matrixWorld; hit.length = 0;
    try{ probe.raycast(rc, hit); }catch(e){ return false; } return new Set(hit.map(h=> Math.round(h.distance*200))).size % 2 === 1; };
  const zero = new THREE.Matrix4().makeScale(0, 0, 0), log = {}; let n = 0;
  islRoot.traverse(o=>{ if(!o.isInstancedMesh || o.count < 20 || /visitor|rider/i.test(o.name) || /^(Box|Plane|Circle|Ring|Torus)Geometry$/.test(o.geometry.type)) return;
    if(!o.geometry.boundingBox) o.geometry.computeBoundingBox(); const gb = o.geometry.boundingBox; gb.getCenter(c); const h = gb.max.y - gb.min.y, top = topOf(o); let dirty = false;
    for(let i=0;i<o.count;i++){ o.getMatrixAt(i, m4); const e = m4.elements; if(Math.abs(e[0]) + Math.abs(e[1]) + Math.abs(e[2]) < 1e-6) continue;
      v.copy(c).applyMatrix4(m4).applyMatrix4(o.matrixWorld); const tall = h*Math.hypot(e[4], e[5], e[6]) >= 3;
      for(const s of solids){ if(s.top === top || (s.hill && tall) || !inside(v, s)) continue; o.setMatrixAt(i, zero); dirty = true; n++; const k = o.geometry.type.replace('Geometry', '') + o.count + '>' + (s.top.name || s.o.geometry.type.replace('Geometry', '')); log[k] = (log[k] || 0) + 1; break; } }
    if(dirty) o.instanceMatrix.needsUpdate = true; });
  const gone = new Set();
  islRoot.children.forEach(o=>{ const k = o.userData.loose; if(k == null || gone.has(k) || !o.isMesh) return; o.getWorldPosition(v); v.y += 0.3; if(solids.some(s=> s.o !== o && inside(v, s))) gone.add(k); });
  islRoot.children.filter(o=> gone.has(o.userData.loose)).forEach(o=> islRoot.remove(o));
  window.__tidy = {instances:n, sets:gone.size, solids:solids.length, log};
}
try{ tidyEmbedded(); }catch(e){ console.warn('tidy', e); }
"""
R.append(("if(!/[?&]nobatch/.test(location.search)) batchIsland();", TIDY + "if(!/[?&]nobatch/.test(location.search)) batchIsland();"))

for a, b in R:
    if s.count(a) != 1: sys.exit('not unique or missing: ' + a[:70])
    s = s.replace(a, b)
io.open(P, 'w', encoding='utf-8', newline='').write(s)
print('applied', len(R))
