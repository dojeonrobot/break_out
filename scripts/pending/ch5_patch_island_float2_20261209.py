# 2026-12-09 섬 디자인 점검 2차: 플라잉 카펫 다리, 스위트 스쿱 콘 받침
import io, sys
F = 'C:/Users/dlgus/break_out/chapter05/index.html'
s = io.open(F, encoding='utf-8', newline='').read()

def rep(old, new, name):
    global s
    c = s.count(old)
    if c != 1:
        sys.exit(f'[{name}] 찾은 횟수 {c} (1이어야 함)')
    s = s.replace(old, new)
    print('ok', name)

# 카펫 탑 다리: CYL은 밑면이 원점이라 다리가 7m 위에서 시작해 X자로 솟아 있었다. 가운데 기준 원기둥으로 바꿔 땅에서 축까지 A자로 선다
rep("const leg = add(carpetRide, CYL(0.42, 0.55, Math.hypot(PH, 3.4), 10), mat(0x5aa0e6), sx*10.5, PH/2 + 0.6, sz*1.7);",
    "const leg = add(carpetRide, new THREE.CylinderGeometry(0.42, 0.55, Math.hypot(PH, 3.4), 10), mat(0x5aa0e6), sx*10.5, PH/2 + 0.6, sz*1.7);   /* 2026-12-09: centred geometry (CYL sits on its base, so the legs started 7 m up and crossed above the shaft) */",
    '카펫 다리')

# 스위트 스쿱: 지붕 위 아이스크림 콘이 받침 없이 떠 있었다
rep("add(shop, CONE(2,6,10).rotateX(Math.PI), mat(0xe6b07a), 0, 24, 0);",
    "add(shop, CONE(2,6,10).rotateX(Math.PI), mat(0xe6b07a), 0, 24, 0); add(shop, CYL(0.35, 0.35, 3.6, 8), mat(0x7a4a2c), 0, 15, 0);   /* 2026-12-09: a post under the cone (it hung above the ridge) */",
    '스위트 스쿱 받침')

io.open(F, 'w', encoding='utf-8', newline='').write(s)
