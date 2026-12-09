()=>{ const t0 = performance.now(), T = __t, THREE = T.THREE, G = T.G, root = T.sceneI, IB = T.IB, islRoot = T.islRoot;
  root.updateMatrixWorld(true);
  const v = new THREE.Vector3(), m4 = new THREE.Matrix4(), items = [];
  const vis = o=>{ for(let p = o; p; p = p.parent) if(!p.visible) return false; return true; };
  const label = o=>{ const n = []; for(let p = o; p; p = p.parent){ if(p.name) n.push(p.name); if(p.userData && p.userData.i != null && IB[p.userData.i]){ n.push('@' + (IB[p.userData.i].label || IB[p.userData.i].name || p.userData.i)); break; } } return (n.join('<') || '(이름 없음)') + ':' + (o.geometry.type || '').replace('Geometry', '') + (o.isInstancedMesh ? '[' + o.count + ']' : ''); };
  const owner = o=>{ let p = o; while(p.parent && p.parent !== islRoot && p.parent !== root) p = p.parent; return p.uuid; };
  const CLOSED = /^(Box|Cylinder|Sphere|Icosahedron|Cone|Extrude|Lathe|Capsule|Dodecahedron|Octahedron)Geometry$/, FLAT = /^(Plane|Circle|Shape|Ring)Geometry$/;
  function addItem(mesh, mw, inst){ const g = mesh.geometry, pos = g && g.attributes.position; if(!pos) return; const n = pos.count, step = Math.max(1, Math.floor(n/600));
    let x0 = 1e9, y0 = 1e9, z0 = 1e9, x1 = -1e9, y1 = -1e9, z1 = -1e9;
    for(let i = 0; i < n; i += step){ v.fromBufferAttribute(pos, i).applyMatrix4(mw); if(!isFinite(v.y)) continue; if(v.x < x0) x0 = v.x; if(v.x > x1) x1 = v.x; if(v.y < y0) y0 = v.y; if(v.y > y1) y1 = v.y; if(v.z < z0) z0 = v.z; if(v.z > z1) z1 = v.z; }
    if(y0 > 1e8) return; const mat = Array.isArray(mesh.material) ? mesh.material[0] : mesh.material;
    const sx = x1 - x0, sy = y1 - y0, sz = z1 - z0, tris = (g.index ? g.index.count : n)/3;
    items.push({mesh, mw:mw.clone(), inst, bb:[x0, y0, z0, x1, y1, z1], size:Math.max(sx, sy, sz), vol:Math.max(sx, .05)*Math.max(sy, .05)*Math.max(sz, .05), tris, own:owner(mesh), lab:label(mesh), type:g.type,
      closed:CLOSED.test(g.type) && !(g.parameters && g.parameters.openEnded) && !(mat.transparent && mat.opacity < .6), flat:FLAT.test(g.type), mat,
      big:sx > 80 || sz > 80, ground:(sx > 80 || sz > 80) && y1 < G + 30 && sy < 60, col:mat && mat.color ? '#' + mat.color.getHexString() : ''}); }
  root.traverse(o=>{ if(!o.isMesh || !vis(o)) return; const mat = Array.isArray(o.material) ? o.material[0] : o.material; if(!mat || mat.visible === false || (mat.transparent && mat.opacity < .15)) return;
    if(o.isInstancedMesh){ for(let i = 0; i < o.count; i++){ o.getMatrixAt(i, m4); const e = m4.elements; if(Math.abs(e[0]) + Math.abs(e[1]) + Math.abs(e[2]) < 1e-6) continue; addItem(o, new THREE.Matrix4().multiplyMatrices(o.matrixWorld, m4), i); } }
    else addItem(o, o.matrixWorld, -1); });
  const CELL = 8, grid = new Map(), key = (a, b)=> a*4096 + b;
  items.forEach((it, k)=>{ if(!it.closed || it.tris > 3000 || it.ground) return; const b = it.bb; for(let a = Math.floor(b[0]/CELL); a <= Math.floor(b[3]/CELL); a++) for(let c = Math.floor(b[2]/CELL); c <= Math.floor(b[5]/CELL); c++){ const q = key(a + 2000, c + 2000); let l = grid.get(q); if(!l) grid.set(q, l = []); l.push(k); } });
  const rc = new THREE.Raycaster(), up = new THREE.Vector3(0, 1, 0), dbl = new THREE.MeshBasicMaterial({side:THREE.DoubleSide}), tmp = new THREE.Mesh(); tmp.matrixAutoUpdate = false; tmp.material = dbl; let rays = 0;
  const inside = (x, y, z, o)=>{ const q = o.bb; if(x < q[0] || x > q[3] || y < q[1] || y > q[4] || z < q[2] || z > q[5]) return false; rc.set(new THREE.Vector3(x, y, z), up); rc.far = q[4] - y + .5; rays++; tmp.geometry = o.mesh.geometry; tmp.matrixWorld = o.mw; const hit = []; try{ THREE.Mesh.prototype.raycast.call(tmp, rc, hit); }catch(_){ return false; }
    const ds = [...new Set(hit.map(h=> Math.round(h.distance*200)))]; return ds.length % 2 === 1; };
  const R = q=> Math.round(q*100)/100, SKIP = /visitors|rider/i;
  /* 1) 다른 물체 속에 박힌 물체 */
  const pairs = new Map();
  items.forEach((a, k)=>{ if(a.big || a.ground || a.size > 40 || SKIP.test(a.lab)) return; const b = a.bb, cx = (b[0] + b[3])/2, cy = (b[1] + b[4])/2, cz = (b[2] + b[5])/2, hx = (b[3] - b[0])*.3, hy = (b[4] - b[1])*.3, hz = (b[5] - b[2])*.3;
    const pts = [[cx, cy, cz], [cx - hx, cy, cz], [cx + hx, cy, cz], [cx, cy - hy, cz], [cx, cy + hy, cz], [cx, cy, cz - hz], [cx, cy, cz + hz]];
    const l = grid.get(key(Math.floor(cx/CELL) + 2000, Math.floor(cz/CELL) + 2000)) || [];
    for(const j of l){ if(j === k) continue; const o = items[j]; if(o.own === a.own || o.mesh === a.mesh || o.vol < a.vol*.6) continue; let n = 0, c0 = false; for(let i = 0; i < 7; i++) if(inside(pts[i][0], pts[i][1], pts[i][2], o)){ n++; if(i === 0) c0 = true; }
      if(!(c0 || n >= 3)) continue; const kk = a.lab + a.col + ' >> ' + o.lab + o.col; let p = pairs.get(kk); if(!p) pairs.set(kk, p = {a:a.lab, ac:a.col, b:o.lab, bc:o.col, n:0, ex:[], size:R(a.size), bsize:R(o.size), full:0}); p.n++; if(n === 7) p.full++; if(p.ex.length < 4) p.ex.push([R(cx), R(cy), R(cz), n]); } });
  /* 2) 한쪽에서만 보이는 서 있는 판: 뒤에 받쳐 주는 것이 없는 것 */
  const all = new Map(); items.forEach((it, k)=>{ if(it.ground || it.tris > 6000) return; const b = it.bb; for(let a = Math.floor(b[0]/CELL); a <= Math.floor(b[3]/CELL); a++) for(let c = Math.floor(b[2]/CELL); c <= Math.floor(b[5]/CELL); c++){ const q = key(a + 2000, c + 2000); let l = all.get(q); if(!l) all.set(q, l = []); l.push(k); } });
  const nrm = new THREE.Vector3(), cen = new THREE.Vector3(), n3 = new THREE.Matrix3(), ones = new Map();
  items.forEach((a, k)=>{ if(!a.flat || a.mat.side !== THREE.FrontSide || a.size < 1.2 || (a.mat.transparent && a.mat.opacity < .5)) return; n3.getNormalMatrix(a.mw); nrm.set(0, 0, 1).applyMatrix3(n3).normalize(); if(Math.abs(nrm.y) > .6) return;
    const b = a.bb; cen.set((b[0] + b[3])/2, (b[1] + b[4])/2, (b[2] + b[5])/2); let backed = false;
    const from = cen.clone().addScaledVector(nrm, -1.6); rc.set(from, nrm); rc.far = 1.58; rays++;
    const l = all.get(key(Math.floor(cen.x/CELL) + 2000, Math.floor(cen.z/CELL) + 2000)) || [];
    for(const j of l){ if(j === k) continue; const o = items[j], q = o.bb; if(cen.x < q[0] - 2 || cen.x > q[3] + 2 || cen.y < q[1] - 2 || cen.y > q[4] + 2 || cen.z < q[2] - 2 || cen.z > q[5] + 2) continue; tmp.geometry = o.mesh.geometry; tmp.matrixWorld = o.mw; const hit = []; try{ THREE.Mesh.prototype.raycast.call(tmp, rc, hit); }catch(_){ } if(hit.length){ backed = true; break; } }
    if(backed) return; const kk = a.lab + a.col; let p = ones.get(kk); if(!p) ones.set(kk, p = {a:a.lab, ac:a.col, n:0, ex:[], size:R(a.size), map:!!a.mat.map}); p.n++; if(p.ex.length < 4) p.ex.push([R(cen.x), R(cen.y), R(cen.z), R(Math.atan2(nrm.z, nrm.x)*180/Math.PI)]); });
  return {power:T.parkPowerOn(), G, nItems:items.length, rays, pairs:[...pairs.values()].sort((a, b)=> b.n - a.n), onesided:[...ones.values()].sort((a, b)=> b.n - a.n), sec:Math.round((performance.now() - t0)/100)/10}; }
