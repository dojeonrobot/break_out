"""2026-12-09 (사용자: 관람차 올라가는 길을 만들고 싶음): 관람차 언덕의 나선 계단을 비탈에 붙은 돌 계단(받침·난간·등)으로 다시 만들고,
입구 길을 잇고, 걷기 모드에서 계단과 꼭대기 둘레를 걸을 수 있게 한다.  python -I -X utf8 ch5_patch_ferris_climb_20261209.py (한 번만)"""
import io, pathlib, re, sys
P = pathlib.Path(__file__).resolve().parents[2] / 'chapter05/index.html'
s = io.open(P, encoding='utf-8', newline='').read()
if 'ferrisClimb(' in s: sys.exit('already applied')
NL = '\r\n' if '\r\n' in s else '\n'

def sub1(a, b):
    global s
    if s.count(a) != 1: sys.exit('not unique or missing (%d): %s' % (s.count(a), a[:70]))
    s = s.replace(a, b.replace('\n', NL))

# 1. 높이·반지름 함수
A = "const FERRIS_X = 160, FERRIS_Z = -180, FERRIS_BASE = 30;"
sub1(A, A + """
/* 2026-12-09 (user: a way up to the wheel): the stair hugs the terraced slope. ferrisClimb() tells walk mode where the stair and the top ring are and how high. */
const FERRIS_A0 = Math.PI*0.55, FERRIS_SWEEP = Math.PI*1.7, ferrisClimbR = y=> (y < 16 ? 78 - y : 62 - (y - 16)*10/14) + 1.5;
function ferrisClimb(x, z){ const dx = x - FERRIS_X*K, dz = z - FERRIS_Z*K, d = Math.hypot(dx, dz); if(d > 82) return null;
  if(d <= 50.5) return {y:FERRIS_BASE, top:true, free:d > 42.2 && Math.hypot(dx + 16, dz - 36) > 10.5};
  let rel = Math.atan2(dz, dx) - FERRIS_A0; rel -= Math.floor(rel/(Math.PI*2))*Math.PI*2; if(rel > FERRIS_SWEEP){ if(rel > Math.PI*2 - 0.06) rel = 0; else return null; }
  const u = rel/FERRIS_SWEEP, y = u*FERRIS_BASE, r = ferrisClimbR(y); if(Math.abs(d - r) > 3.3 || (u > 0.03 && d > Math.max(78.6, r + 1))) return null; return {y, free:true}; }""")

# 2. 계단
m = re.search(r"  // spiral path with a railing climbing round the hill.*?\n(?=  for\(let i=1;i<8;i\+\+\)\{ const a = i/10)", s, re.S)
if not m: sys.exit('stair block not found')
STAIR = """  // 2026-12-09 (user: a way up to the wheel): stone stair on the slope — a retaining base under every tread, a white rail on the outer edge, lamps, a landing at the top
  { const STEPS = 64, stone = mat(0xa89478), tread = mat(C.path), white = mat(0xffffff), dark = mat(0x3a4250); let prev = null;
    const rail = (p, q, h)=>{ const L = Math.hypot(q[0] - p[0], q[1] - p[1], q[2] - p[2]), r = add(ferrisHill, new THREE.BoxGeometry(0.22, 0.22, L), white, (p[0] + q[0])/2, (p[1] + q[1])/2 + h, (p[2] + q[2])/2, false); r.lookAt(q[0], q[1] + h, q[2]); };
    for(let i=0;i<=STEPS;i++){
      const u = i/STEPS, a = FERRIS_A0 + u*FERRIS_SWEEP, y = u*FERRIS_BASE, r = ferrisClimbR(y), cx = Math.cos(a), cz = Math.sin(a);
      add(ferrisHill, BOX(7.4, 9, 6.6), stone, cx*r, y - 9.3, cz*r).rotation.y = -a; add(ferrisHill, BOX(7.8, 0.5, 6.8), tread, cx*r, y - 0.4, cz*r).rotation.y = -a;
      if(i%2 === 0){ const p = [cx*(r + 3.6), y + 0.1, cz*(r + 3.6)]; add(ferrisHill, CYL(0.2, 0.2, 2.3, 6), white, p[0], p[1], p[2]); if(prev){ rail(prev, p, 2.2); rail(prev, p, 1.2); } prev = p; }
      if(i%8 === 4){ add(ferrisHill, CYL(0.2, 0.28, 5.4, 6), dark, cx*(r + 3.7), y + 0.1, cz*(r + 3.7)); add(ferrisHill, SPH(0.6, 8, 6), glowMat(0xfff0b8), cx*(r + 3.7), y + 5.7, cz*(r + 3.7), false); } }
    const aE = FERRIS_A0 + FERRIS_SWEEP; add(ferrisHill, BOX(13, 0.3, 8), tread, Math.cos(aE)*46.5, FERRIS_BASE - 0.1, Math.sin(aE)*46.5).rotation.y = -aE;
    for(let k=0;k<44;k++){ const a = k/44*Math.PI*2, da = ((a - aE + Math.PI*3) % (Math.PI*2)) - Math.PI; if(Math.abs(da) < 0.16) continue; add(ferrisHill, CYL(0.18, 0.18, 2.2, 6), white, Math.cos(a)*51, FERRIS_BASE, Math.sin(a)*51); }
    for(let k=0;k<44;k++){ const a = k/44*Math.PI*2, b = (k + 1)/44*Math.PI*2, mid = (a + b)/2, da = ((mid - aE + Math.PI*3) % (Math.PI*2)) - Math.PI; if(Math.abs(da) < 0.22) continue; [1.1, 2.1].forEach(h=> rail([Math.cos(a)*51, FERRIS_BASE, Math.sin(a)*51], [Math.cos(b)*51, FERRIS_BASE, Math.sin(b)*51], h)); }
    const a0 = FERRIS_A0; [-4.3, 4.3].forEach(o=>{ const px = Math.cos(a0)*(79.5 + o) + Math.sin(a0)*3.6, pz = Math.sin(a0)*(79.5 + o) - Math.cos(a0)*3.6; add(ferrisHill, BOX(1.2, 3.4, 1.2), stone, px, 0, pz).rotation.y = -a0; add(ferrisHill, SPH(0.7, 8, 6), glowMat(0xfff0b8), px, 3.6, pz, false); });
  }
"""
s = s[:m.start()] + STAIR.replace('\n', NL) + s[m.end():]
sub1("  for(let i=1;i<8;i++){ const a = i/10*Math.PI*2 + 0.3; add(ferrisHill, ICO(4.5, 1)", "  for(let i=2;i<8;i++){ const a = i/10*Math.PI*2 + 0.3; add(ferrisHill, ICO(4.5, 1)")

# 3. 입구 길
A = "PATHS[4]=[[81,0],[135,-81],[159,-135],[221,-127]];"
sub1(A, A + " PATHS.push([[159,-135],[185,-155],[203.6,-165.5]]);   /* 2026-12-09: through the cloud arch to the foot of the wheel stair */")

# 4. 걷기
A = "const floor = mazeFloorAt(x, z); return floor ? Math.max(y, floor.top) : y; }"
sub1(A, "const fc = ferrisClimb(x, z); if(fc) y = Math.max(y, G + fc.y); " + A)
A = "function walkBlocked(x, z){ if(portFenceBlocked(x,z))return true;"
sub1(A, A + " { const fc = ferrisClimb(x, z); if(fc) return !fc.free; }   /* the wheel stair and the ring round the top are walkable (user, 2026-12-09) */")
io.open(P, 'w', encoding='utf-8', newline='').write(s)
print('applied')
