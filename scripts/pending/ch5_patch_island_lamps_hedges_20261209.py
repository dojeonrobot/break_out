"""2026-12-09 섬 디자인 점검 3차: 가로등 팔이 길을 보게, 길가 벤치에 다리, 길가 울타리 풀 모양.
사용: python -X utf8 ch5_patch_island_lamps_hedges_20261209.py  (chapter05/index.html 을 제자리에서 고친다, 한 번만)"""
import io, pathlib, sys
P = pathlib.Path(__file__).resolve().parents[2] / 'chapter05/index.html'
s = io.open(P, encoding='utf-8', newline='').read()
if 'const hedgeGeo' in s: sys.exit('already applied')
R = []

# 1) 팔 달린 가로등: 팔이 늘 동쪽(+x)을 보고 있었다 → 길(또는 광장 가운데)을 보게
R.append(("const lampPost = (parent, x, z, h=7, s=1)=>{ const g = new THREE.Group(); g.position.set(x, 0, z); g.scale.setScalar(s); parent.add(g);",
          "const lampPost = (parent, x, z, h=7, s=1, rot=0)=>{ const g = new THREE.Group(); g.position.set(x, 0, z); g.scale.setScalar(s); g.rotation.y = rot;   /* 2026-12-09: rot turns the arm toward the path — every arm used to point east */ parent.add(g);"))
R.append(("lampPost(islRoot, p.x + t.z*9.5, p.z - t.x*9.5, 7, 0.9).position.y = G;", "lampPost(islRoot, p.x + t.z*9.5, p.z - t.x*9.5, 7, 0.9, Math.atan2(-t.x, -t.z)).position.y = G;"))
R.append(("lampPost(islRoot, x, z, 9, 1.1).position.y = G;", "lampPost(islRoot, x, z, 9, 1.1, Math.atan2(Math.sin(a), -Math.cos(a))).position.y = G;"))
R.append(("lampPost(Cs, p.x - t.z*6.2, p.z + t.x*6.2, 5, 0.75);", "lampPost(Cs, p.x - t.z*6.2, p.z + t.x*6.2, 5, 0.75, Math.atan2(t.x, t.z));"))
R.append(("  const lampPost = (x, z, h=7)=>{\n    if(occupied(x, z, 0) || Math.hypot(x, z) > edgeR(x, z) - 12 || nearPath(x, z, 8)) return;   // its own path is 10.8 away; anything closer is another path or a junction\n    const g = new THREE.Group(); g.position.set(x, G, z); islRoot.add(g);",
          "  const lampPost = (x, z, h=7, px=x+1, pz=z)=>{\n    if(occupied(x, z, 0) || Math.hypot(x, z) > edgeR(x, z) - 12 || nearPath(x, z, 8)) return;   // its own path is 10.8 away; anything closer is another path or a junction\n    const g = new THREE.Group(); g.position.set(x, G, z); const rot = Math.atan2(-(pz - z), px - x); g.rotation.y = rot;   /* 2026-12-09: the arm reaches toward its path */ islRoot.add(g);"))
R.append(("    LAMPS.push([x, z, x + 1.3, G + h - 0.3, z]);", "    LAMPS.push([x, z, x + 1.3*Math.cos(rot), G + h - 0.3, z - 1.3*Math.sin(rot)]);"))
R.append(("      lampPost(p.x - t.z*s*10.8, p.z + t.x*s*10.8); }", "      lampPost(p.x - t.z*s*10.8, p.z + t.x*s*10.8, 7, p.x, p.z); }"))

# 2) 길가 벤치: 앉는 판이 땅에서 0.4 떠 있었다 → 다리 두 개
R.append(("  seat.castShadow = back.castShadow = true; islRoot.add(seat, back); islRoot.userData.pathBench = {list:benches, seat, back};",
          "  /* 2026-12-09: the seats hung 0.4 above the ground with nothing under them — two legs each */\n"
          "  const legs = new THREE.InstancedMesh(BOX(0.14,0.42,0.5), mat(0x3a3f4a), benches.length*2);\n"
          "  benches.forEach(([x,z,r],i)=>{ [-0.75, 0.75].forEach((dx,k)=>{ o.position.set(x,G,z); o.rotation.set(0,r+Math.PI/2,0); o.translateX(dx); o.updateMatrix(); legs.setMatrixAt(i*2+k,o.matrix); }); });\n"
          "  legs.castShadow = true; islRoot.add(legs);\n"
          "  seat.castShadow = back.castShadow = true; islRoot.add(seat, back); islRoot.userData.pathBench = {list:benches, seat, back, legs};"))

# 3) 길가 울타리 풀: 민짜 상자 → 윗모서리를 깎고 옆을 울퉁불퉁하게 다듬은 덩어리, 높이도 조금씩 다르게
R.append(("  const hedges=new THREE.InstancedMesh(BOX(1.25,1.45,4.35),new THREE.MeshLambertMaterial({color:0xffffff}),parkPolish.borders.length);",
          "  /* 2026-12-09 (user: 풀 너무 대충 만든 듯): the border hedges were plain boxes. Now a clipped hedge: rounded top edges, lumpy sides, flat-shaded facets. */\n"
          "  const hedgeGeo=(()=>{const g=new THREE.BoxGeometry(1.25,1.45,4.35,3,3,8).translate(0,.725,0),p=g.attributes.position,hh=(x,y,z)=>{const q=Math.sin(x*12.9898+y*78.233+z*37.719)*43758.5453;return q-Math.floor(q);};\n"
          "    for(let i=0;i<p.count;i++){let x=p.getX(i),y=p.getY(i),z=p.getZ(i);const k=hh(Math.round(x*100),Math.round(y*100),Math.round(z*100)),ex=Math.abs(x)>.6,ez=Math.abs(z)>2.1,top=y>1.4;\n"
          "      if(y>.05){if(top&&ex)y-=.22;if(top&&ez)y-=.2;if(top&&!ex&&!ez)y+=.05+k*.17;if(ex&&ez){x*=.84;z*=.975;}if(ex&&!top)x*=1.06+(k-.5)*.2;if(!ex&&!ez&&!top){}if(ez&&!top&&!ex)z+=Math.sign(z)*(k-.5)*.1;}\n"
          "      p.setXYZ(i,x,y,z);}\n"
          "    const f=g.toNonIndexed();f.computeVertexNormals();return f;})();\n"
          "  const hedges=new THREE.InstancedMesh(hedgeGeo,new THREE.MeshLambertMaterial({color:0xffffff,flatShading:true}),parkPolish.borders.length);"))
R.append(("dummy.position.set(p.x,G,p.z);dummy.rotation.set(0,p.rotation,0);dummy.scale.setScalar(1);dummy.updateMatrix();hedges.setMatrixAt(i,dummy.matrix);",
          "dummy.position.set(p.x,G,p.z);dummy.rotation.set(0,p.rotation,0);dummy.scale.set(1,.9+((i*37)%10)*.022,1);dummy.updateMatrix();hedges.setMatrixAt(i,dummy.matrix);"))

for a, b in R:
    if s.count(a) != 1: sys.exit('not unique or missing: ' + a[:70])
    s = s.replace(a, b)
io.open(P, 'w', encoding='utf-8', newline='').write(s)
print('applied', len(R))
