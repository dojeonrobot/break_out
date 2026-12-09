()=>{ const t0 = performance.now(), T = __t, THREE = T.THREE, G = T.G, root = T.sceneI, IB = T.IB;
  root.updateMatrixWorld(true);
  const v = new THREE.Vector3(), m4 = new THREE.Matrix4(), items = [];
  const vis = o=>{ for(let p = o; p; p = p.parent) if(!p.visible) return false; return true; };
  const label = o=>{ const n = []; for(let p = o; p; p = p.parent){ if(p.name) n.push(p.name); if(p.userData && p.userData.i != null && IB[p.userData.i]){ n.push('@' + (IB[p.userData.i].label || IB[p.userData.i].name || p.userData.i)); break; } } return (n.join('<') || '(이름 없음)') + ':' + (o.geometry.type || '').replace('Geometry', '') + (o.isInstancedMesh ? '[' + o.count + ']' : ''); };
  function addItem(mesh, mw, inst){ const pos = mesh.geometry && mesh.geometry.attributes.position; if(!pos) return; const n = pos.count, step = Math.max(1, Math.floor(n/1200));
    let x0 = 1e9, y0 = 1e9, z0 = 1e9, x1 = -1e9, y1 = -1e9, z1 = -1e9; const pts = [];
    for(let i = 0; i < n; i += step){ v.fromBufferAttribute(pos, i).applyMatrix4(mw); if(!isFinite(v.y)) continue; pts.push(v.x, v.y, v.z); if(v.x < x0) x0 = v.x; if(v.x > x1) x1 = v.x; if(v.y < y0) y0 = v.y; if(v.y > y1) y1 = v.y; if(v.z < z0) z0 = v.z; if(v.z > z1) z1 = v.z; }
    if(y0 > 1e8) return; const low = []; for(let i = 0; i < pts.length; i += 3) if(pts[i + 1] < y0 + .08) low.push([pts[i], pts[i + 2]]);
    const L = low.length, pick = [...new Set([0, Math.floor(L/3), Math.floor(2*L/3), L - 1])].map(i=> low[i]); pick.push([low.reduce((a, p)=> a + p[0], 0)/L, low.reduce((a, p)=> a + p[1], 0)/L]);
    items.push({mesh, mw:mw.clone(), inst, bb:[x0, y0, z0, x1, y1, z1], low:pick}); }
  root.traverse(o=>{ if(!o.isMesh || !vis(o)) return; const mat = Array.isArray(o.material) ? o.material[0] : o.material; if(!mat || mat.visible === false || (mat.transparent && mat.opacity < .15)) return;
    if(o.isInstancedMesh){ for(let i = 0; i < o.count; i++){ o.getMatrixAt(i, m4); const e = m4.elements; if(Math.abs(e[0]) + Math.abs(e[1]) + Math.abs(e[2]) < 1e-6) continue; addItem(o, new THREE.Matrix4().multiplyMatrices(o.matrixWorld, m4), i); } }
    else addItem(o, o.matrixWorld, -1); });
  /* 큰 메시: 지형 높이 지도에 쓰는 것과 그냥 큰 것 */
  const N = 1300, OFF = 650, hf = new Float32Array(N*N).fill(-1e9), bigs = [];
  items.forEach((it, k)=>{ const b = it.bb, sx = b[3] - b[0], sz = b[5] - b[2], sy = b[4] - b[1]; it.big = sx > 80 || sz > 80; if(!it.big) return;
    it.sky = sy > 150 || sx > 4000; it.terrain = !it.sky && b[4] < G + 30 && sy < 60; bigs.push({k, name:label(it.mesh), bb:b.map(q=> Math.round(q)), terrain:it.terrain, sky:it.sky, tris:(it.mesh.geometry.index ? it.mesh.geometry.index.count : it.mesh.geometry.attributes.position.count)/3}); });
  const A = new THREE.Vector3(), B = new THREE.Vector3(), C = new THREE.Vector3();
  items.filter(it=> it.terrain).forEach(it=>{ const g = it.mesh.geometry, pos = g.attributes.position, idx = g.index, nt = (idx ? idx.count : pos.count)/3;
    for(let t = 0; t < nt; t++){ const ia = idx ? idx.getX(t*3) : t*3, ib = idx ? idx.getX(t*3 + 1) : t*3 + 1, ic = idx ? idx.getX(t*3 + 2) : t*3 + 2;
      A.fromBufferAttribute(pos, ia).applyMatrix4(it.mw); B.fromBufferAttribute(pos, ib).applyMatrix4(it.mw); C.fromBufferAttribute(pos, ic).applyMatrix4(it.mw);
      const den = (B.z - C.z)*(A.x - C.x) + (C.x - B.x)*(A.z - C.z); if(Math.abs(den) < 1e-9) continue;
      const cx0 = Math.max(0, Math.floor(Math.min(A.x, B.x, C.x) + OFF)), cx1 = Math.min(N - 1, Math.floor(Math.max(A.x, B.x, C.x) + OFF)), cz0 = Math.max(0, Math.floor(Math.min(A.z, B.z, C.z) + OFF)), cz1 = Math.min(N - 1, Math.floor(Math.max(A.z, B.z, C.z) + OFF));
      for(let cz = cz0; cz <= cz1; cz++) for(let cx = cx0; cx <= cx1; cx++){ const px = cx - OFF + .5, pz = cz - OFF + .5, w1 = ((B.z - C.z)*(px - C.x) + (C.x - B.x)*(pz - C.z))/den, w2 = ((C.z - A.z)*(px - C.x) + (A.x - C.x)*(pz - C.z))/den, w3 = 1 - w1 - w2;
        if(w1 < -.02 || w2 < -.02 || w3 < -.02) continue; const y = w1*A.y + w2*B.y + w3*C.y, q = cz*N + cx; if(y > hf[q]) hf[q] = y; } } });
  const hfAt = (x, z)=>{ const cx = Math.floor(x + OFF), cz = Math.floor(z + OFF); let h = -1e9; for(let dz = -1; dz <= 1; dz++) for(let dx = -1; dx <= 1; dx++){ const a = cx + dx, b = cz + dz; if(a < 0 || b < 0 || a >= N || b >= N) continue; const y = hf[b*N + a]; if(y > h) h = y; } return h; };
  const hfMin = (x, z)=>{ const cx = Math.floor(x + OFF), cz = Math.floor(z + OFF); if(cx < 0 || cz < 0 || cx >= N || cz >= N) return -1e9; return hf[cz*N + cx]; };
  /* 격자 */
  const CELL = 6, grid = new Map(), key = (a, b)=> a*4096 + b;
  items.forEach((it, k)=>{ if(it.terrain || it.sky) return; const b = it.bb; for(let a = Math.floor((b[0] - .15)/CELL); a <= Math.floor((b[3] + .15)/CELL); a++) for(let c = Math.floor((b[2] - .15)/CELL); c <= Math.floor((b[5] + .15)/CELL); c++){ const q = key(a + 2000, c + 2000); let l = grid.get(q); if(!l) grid.set(q, l = []); l.push(k); } });
  /* 닿은 것끼리 묶기(큰 것 제외) */
  const par = items.map((_, i)=> i), find = i=>{ while(par[i] !== i){ par[i] = par[par[i]]; i = par[i]; } return i; }, E = .12;
  grid.forEach(l=>{ for(let i = 0; i < l.length; i++){ const a = items[l[i]]; if(a.big) continue; for(let j = i + 1; j < l.length; j++){ const b = items[l[j]]; if(b.big) continue; const p = a.bb, q = b.bb;
    if(p[0] - E <= q[3] && q[0] - E <= p[3] && p[1] - E <= q[4] && q[1] - E <= p[4] && p[2] - E <= q[5] && q[2] - E <= p[5]){ const ra = find(l[i]), rb = find(l[j]); if(ra !== rb) par[ra] = rb; } } } });
  /* 물체마다 아래 틈 */
  const rc = new THREE.Raycaster(), down = new THREE.Vector3(0, -1, 0), tmp = new THREE.Mesh(); tmp.matrixAutoUpdate = false; let rays = 0;
  items.forEach((it, k)=>{ if(it.terrain || it.sky){ it.gap = 0; return; } const b = it.bb; let best = 1e9, terr = 1e9;
    for(const [x, z] of it.low){ const h = hfAt(x, z); let g = b[1] - h; terr = Math.min(terr, b[1] - hfMin(x, z)); if(g > .3){ const oy = Math.min(b[4], b[1] + .6); rc.set(v.set(x, oy, z).clone(), down); rc.far = oy - h + 1; rays++;
        const l = grid.get(key(Math.floor(x/CELL) + 2000, Math.floor(z/CELL) + 2000)) || []; let top = h;
        for(const j of l){ if(j === k) continue; const o = items[j], q = o.bb; if(x < q[0] || x > q[3] || z < q[2] || z > q[5] || q[1] > oy || q[4] < top) continue; tmp.geometry = o.mesh.geometry; tmp.material = o.mesh.material; tmp.matrixWorld = o.mw; const hit = []; try{ THREE.Mesh.prototype.raycast.call(tmp, rc, hit); }catch(_){ } for(const hh of hit) if(hh.point.y > top) top = hh.point.y; }
        g = b[1] - top; }
      if(g < best) best = g; if(best <= .3) break; }
    it.gap = best; it.terr = terr; });
  const groups = new Map(); items.forEach((it, k)=>{ if(it.terrain || it.sky) return; const r = find(k); let g = groups.get(r); if(!g) groups.set(r, g = []); g.push(k); });
  const col = it=>{ const m = Array.isArray(it.mesh.material) ? it.mesh.material[0] : it.mesh.material; return m && m.color ? '#' + m.color.getHexString() : ''; }, R = q=> Math.round(q*100)/100;
  const clusters = []; groups.forEach(g=>{ let mg = 1e9; for(const k of g) if(items[k].gap < mg) mg = items[k].gap; if(mg <= .3) return;
    let b = [1e9, 1e9, 1e9, -1e9, -1e9, -1e9]; const names = new Map(); for(const k of g){ const q = items[k].bb; for(let i = 0; i < 3; i++){ if(q[i] < b[i]) b[i] = q[i]; if(q[i + 3] > b[i + 3]) b[i + 3] = q[i + 3]; } const n = label(items[k].mesh); names.set(n, (names.get(n) || 0) + 1); }
    clusters.push({n:g.length, gap:R(mg), c:[R((b[0] + b[3])/2), R((b[1] + b[4])/2), R((b[2] + b[5])/2)], bottom:R(b[1]), size:R(Math.max(b[3] - b[0], b[4] - b[1], b[5] - b[2])), label:[...names.entries()].sort((a, c)=> c[1] - a[1]).slice(0, 3).map(e=> e[0] + '×' + e[1]).join(' | '), color:col(items[g[0]]), inst:items[g[0]].inst}); });
  clusters.sort((a, b)=> (a.bottom - a.gap < 40 ? 0 : 1) - (b.bottom - b.gap < 40 ? 0 : 1) || a.gap - b.gap);
  /* 2단: 묶음은 땅에 닿았지만 자기 자신은 땅 가까이에서 떠 있는 것 */
  const t2 = new Map(); items.forEach(it=>{ if(it.terrain || it.sky || it.big || it.gap <= .3 || it.terr > 3 || it.terr <= .3) return; const n = label(it.mesh) + '#' + it.mesh.geometry.uuid.slice(0, 4) + col(it); let g = t2.get(n); const b = it.bb;
    if(!g) t2.set(n, g = {label:label(it.mesh), color:col(it), n:0, gap:R(it.gap), ex:[R((b[0] + b[3])/2), R((b[1] + b[4])/2), R((b[2] + b[5])/2)], size:R(Math.max(b[3] - b[0], b[4] - b[1], b[5] - b[2])*3)}); g.n++; });
  const tier2 = [...t2.values()].sort((a, b)=> b.n - a.n);
  return {power:T.parkPowerOn(), G, nItems:items.length, rays, bigs, clusters, tier2, sec:Math.round((performance.now() - t0)/100)/10}; }
