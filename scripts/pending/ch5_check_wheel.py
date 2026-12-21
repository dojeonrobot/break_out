"""고목 바람 악기, 관람차 전망, 섬 시설과 전원을 확인한다. 운영 API를 사용하지 않는다.
Windows에서 python -I -X utf8 scripts/pending/ch5_check_wheel.py [스크린샷 폴더]
"""
from pathlib import Path
import mimetypes
import subprocess
import sys
from urllib.parse import unquote, urlsplit

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else None
URL = 'http://127.0.0.1:18763/'
GPU = ['--use-gl=angle', '--use-angle=d3d11', '--ignore-gpu-blocklist']
HOOK = 'const tutWorld = goWorld;'
PROBE = """
window.wheelTest = {
  visiting:()=>guestWalk() && W.id==='island' && !!walk && !questLive && !mini &&
    !RESTORED_LOCAL && !walkBlocked(walk.x,walk.z) && !localStorage.getItem('void-team'),
  light:()=>parkScenery.root.children.filter(m=>m.isPointLight).map(m=>m.intensity),
  on:()=>parkScenery.root.visible,
  pavilion:()=>parkScenery.root.getObjectByName('moon-pavilion').visible,
  access:()=>{
    const bad=[];
    function check(name,x,z,blocked=false){
      if(walkBlocked(x,z)!==blocked && !bad.some(b=>b.name===name))bad.push({name,x,z,blocked});
    }
    PATHS.forEach((path,i)=>path.forEach(([x,z])=>check('path '+i,x,z)));
    function checkSpur(name,pts){
      const curve=new THREE.CatmullRomCurve3(pts.map(([x,z])=>new THREE.Vector3(x,0,z)));
      for(const p of curve.getSpacedPoints(100))check(name,p.x,p.z);
    }
    islRoot.userData.spurs.forEach((p,i)=>checkSpur('spur '+i,p));
    for(const name of ['food-counter','dorm-entry','canopy-exit']){
      const link=parkPolish.links.find(l=>l.name===name);
      if(link)checkSpur(name,link.points);
      else bad.push({name,missing:true});
    }
    check('closed warehouse',shed.position.x,shed.position.z,true);
    const gateZ=PARK_ENTRY.z+20*gate.scale.x;
    for(let i=-11;i<=11;i++)check('turnstiles',i*1.8*gate.scale.x,gateZ,!!(i%2));
    for(let i=0;i<=100;i++){
      const t=i/100;
      const p=castle.localToWorld(new THREE.Vector3(-3+3*t*t,0,9.1+25.805*t));
      check('phantom walk',p.x,p.z);
      const x=lake.position.x-46+52*t-4*t*t,z=lake.position.z+18-20*t;
      check('lake bridge',x,z);
      if(Math.abs(groundY(x,z)-(G+1.1+16.8*t-15.8*t*t))>.15){
        bad.push({name:'bridge deck height',x,z});break;
      }
    }
    for(let d=0;d<=150;d++)check('pier',0,pier.position.z+d);
    check('pier rail',11.5,pier.position.z+34,true);
    return bad;
  },
  paving:()=>{
    const edge=islRoot.getObjectByName('walk-borders');
    const paths=islRoot.children.filter(o=>o.material?.map===parkPaving.stone);
    // prepGroup clones pickable materials, retaining the shared texture.
    const turf=course.children.find(o=>o.material?.map===lawnMap);
    if(!edge || !paths.length || !turf || !edge.geometry.index.count)return false;
    // Both sides of a junction must address the same point on the paving texture.
    for(const path of paths){
      const {position:p,uv}=path.geometry.attributes;
      for(let i=0;i<p.count;i++){
        if(!(Math.abs(24*uv.getX(i)-p.getX(i))<.001 && Math.abs(24*uv.getY(i)+p.getZ(i))<.001))return false;
      }
    }
    const {position:p,uv}=turf.geometry.attributes;
    const pt=new THREE.Vector3();
    for(let i=0;i<p.count;i++){
      const {x,z}=pt.fromBufferAttribute(p,i).applyMatrix4(course.matrix);
      if(!(Math.abs(54*uv.getX(i)-.8*x-.6*z)<.001 && Math.abs(54*uv.getY(i)-.8*z+.6*x)<.001))return false;
    }
    const normals=edge.geometry.attributes.normal;
    for(let i=0;i<normals.count;i++)if(!(normals.getY(i)>.99))return false;
    return true;
  },
  course:()=>{
    const pb=islRoot.userData.pathBench;
    const a=new THREE.Matrix4(),b=new THREE.Matrix4();
    for(let i=0;i<pb.list.length;i++){
      pb.seat.getMatrixAt(i,a);
      for(let k=0;k<2;k++){
        pb.legs.getMatrixAt(2*i+k,b);
        const hidden=a.elements[5]===0;
        if(hidden!==(b.elements[5]===0))return false;
        if(!hidden&&Math.abs(b.elements[8]-a.elements[8])>.01)return false;
      }
    }
    const car=course.getObjectByName('course-car-0'),gate=course.getObjectByName('course-gate-1');
    const bays=Array.from({length:6},(_,i)=>course.getObjectByName('course-bay-'+i)?.position.x);
    if(!car||!gate||bays.includes(undefined)||new Set(bays).size!==6)return false;
    // Sample one cycle in the isolated test scene and restore the park clock.
    const drive=u=>islAnim.forEach(f=>{if(f.powered)f(u/.016)});
    RIDE_PROBE=true;
    try{
      drive(.5);
      if(car.position.y<1.1)return false;
      drive(.491);
      if(car.rotation.z<=0)return false;
      for(const u of [.76,.76-1/3,.76-2/3]){
        drive(u);
        if(Math.abs(gate.rotation.z)<1.4)return false;
      }
      drive(.87);
      return Math.abs(gate.rotation.z)<.01;
    }finally{
      RIDE_PROBE=false;
      islAnim.forEach(f=>{if(f.powered)f(PARK_T)});
    }
  },
  spray:()=>islRoot.getObjectByName('plaza-spray').visible,
  parade:()=>{
    const {floats,band,loop,speed,march}=parade.userData.testRoute;
    const lead=floats[0],robot=lead.getObjectByName('parade-void');
    if(!robot || robot.parent!==lead || floats.length!==4 || band.length!==12)return false;
    if(!floats.every(f=>f.userData.dynamic && f.parent===parade))return false;
    const base=robot.position.clone();
    let north=Infinity,south=-Infinity;
    try{
      march(0);
      const start=lead.position.clone(),prev=start.clone(),n=Math.ceil(loop);
      for(let i=1;i<=n;i++){
        march(i*loop/(n*speed));
        const p=lead.position;
        if(!(p.distanceTo(prev)<1.01) || walkBlocked(p.x,p.z) || !robot.position.equals(base))return false;
        north=Math.min(north,p.z);south=Math.max(south,p.z);
        prev.copy(p);
      }
      return north < -19 && south > 322 && start.distanceTo(prev)<.001 &&
        walkBlocked(court.x,court.z) && courtLinks.every(([a,b])=>
          Array.from({length:51},(_,i)=>i/50).every(u=>
            !walkBlocked(a[0]+(b[0]-a[0])*u,a[1]+(b[1]-a[1])*u)));
    }finally{march(PARK_ON?PARK_T:0)}
  },
  gardens:()=>{
    const {planters,smallFountains}=islRoot.userData;
    const clear=(r,x,z,margin)=>{
      const dx=x-r.x,dz=z-r.z;
      return Math.abs(dx*r.u[0]+dz*r.u[1])>r.w+margin ||
             Math.abs(dx*r.v[0]+dz*r.v[1])>r.h+margin;
    };
    // Sample all four edges of the rotated enclosure, including its corners.
    const fence=[];
    for(let s of [-1,1])for(let i=-64;i<=64;i++){
      for(const [x,z] of [[62*s,52*i/64],[62*i/64,52*s]]){
        fence.push(course.localToWorld(new THREE.Vector3(x,0,z)));
      }
    }
    const free=planters.beds.every(r=>
      pathSamples.every(([x,z])=>clear(r,x,z,3)) &&
      cartSites.every(({x,z})=>clear(r,x,z,3)) &&
      fence.every(({x,z})=>clear(r,x,z,1)));
    return {free,beds:planters.beds.length,missing:planters.skipped.length,
      jets:smallFountains.map(f=>f.arcs.length),sprays:smallFountains.map(f=>f.spray.visible)};
  },
  wake:()=>{
    const fov=camera.fov,hr=flowHour,view=camera.position.clone(),shots=[];
    let finished=0;
    POWER_TEAM=TEAM;PARK_HOLD=true;rideSync();
    parkWake(()=>finished++);
    for(const end of [1,5.2,7.8,10.6,13]){
      while(PARK_WAKE && PARK_WAKE.k<end){parkWakeTick(.05);if(PARK_WAKE)parkWakeCam();}
      shots.push(['dl-harmonia','dl-coaster','dl-ferris'].map(id=>RIDE[id].s));
    }
    const restored=finished===1 && fov===camera.fov && hr===flowHour && view.equals(camera.position)
      && !sceneI.getObjectByName('전원 복구') && !document.body.classList.contains('park-wake')
      && TRAIN.mode==='run' && Object.values(RIDE).every(r=>r.U.uPow.value===0);
    return {shots,restored};
  },
  tips:()=>VK.line.getObjectByName('line-tips').visible,
  facilities:()=>{
    const cascade=islRoot.getObjectByName('cascade');
    const trim=name=>parkScenery.root.getObjectByName(name);
    const pathOpen=[[0,394],[155,375],[155,378],CAVE_MOUTH].every(([x,z])=>!walkBlocked(x,z));
    const terrainClear=pathSamples.every(([x,z])=>Math.hypot(x-128,z+348)>40);
    const flow=cascade.children.some(o=>o.isMesh && o.material.isShaderMaterial);
    const bad=[];
    sceneI.traverse(o=>{
      if(o.geometry?.boundingSphere && !Number.isFinite(o.geometry.boundingSphere.radius))bad.push(o.name||o.type);
    });
    const visitor=islRoot.getObjectByName('park-visitors-body');
    const hedges=islRoot.getObjectByName('connected-path-hedges');
    const restored=[visitor,hedges].every(o=>o.userData.overview && o.geometry!==o.userData.overview);
    return {pathOpen,terrainClear,flow,restored,trim:!!trim('gate-trim')&&!!trim('carousel-trim'),finite:!bad.length};
  },
  viking:on=>vikSet(on,on?new THREE.Group():null,false),
  people:()=>islRoot.getObjectByName('park-visitors-body').count,
  free:()=>{RESTORED_LOCAL=true;},
  setup:()=>{
    RESTORED_LOCAL=false;TEAM=12;rideSync();
    SCANS.push({id:'test-z1',mission:'z1',team:12,caption:'',author:'',captured:Date.now(),url:'',thumb:'',file:''});
    rebuildIndex();rescan();
  },
  go:()=>startWalk(PAIR), mission:()=>questLive?.id,
  stop:()=>stopWalk(false),
  hold:on=>{PARK_HOLD=on;rideSync();},
  coaster:()=>{
    const {trains,links,lights}=coaster.userData.testRide;
    const cars=trains.flatMap(t=>t.cars);
    const riders=window.__RIDERS.filter(r=>cars.includes(r.parent));
    return {lengths:trains.map(t=>t.cars.length),links:links.count,
      positions:cars.map(c=>c.position.toArray()),riders:riders.filter(r=>r.visible).length,
      lit:lights.material.userData.bulb && RIDE['dl-coaster'].U.uLv.value>0};
  },
  summit:()=>{startWalk(PAIR);walk.x=216;walk.z=-196;walk.snap=true;},
  tree:()=>{walk.x=74;walk.z=-98;walk.snap=true;},
  card:()=>select(bigTree.userData.i,false),
  notes:()=>Array.from(chimeHits),
  audio:()=>SND.on&&SND.ctx?.state==='running',
  pipes:()=>windPipes.map(({shell})=>{
    const p=shell.getWorldPosition(new THREE.Vector3()).project(camera);
    const b=renderer.domElement.getBoundingClientRect();
    return [b.left+(1+p.x)*b.width/2,b.top+(1-p.y)*b.height/2];
  }),
  effects:()=>{
    let count=0;
    islRoot.traverseVisible(o=>{if(o.userData.needsPower)count++});
    return count;
  },
  mode:()=>tour?.mode, sim:setSim,
  pos:()=>[walk?.x,walk?.z],
  flowers:()=>{
    const f=islRoot.userData.flowerClusters;
    const m=new THREE.Matrix4(),stems=f.extra[0][0];
    let n=0,bad=0;
    for(let i=0;i<stems.count;i++){
      stems.getMatrixAt(i,m);
      if(!m.elements[5])continue;
      if(Math.abs(m.elements[13]-G)>.05)bad++;
      n++;
    }
    return {n,bad};
  }
};
"""
HTML = (ROOT/'chapter05/index.html').read_text('utf-8')
assert HTML.count('  march(0);') == 1
HTML = HTML.replace('  march(0);', '  parade.userData.testRoute={floats,band,loop,speed,march}; march(0);')
assert HTML.count('coaster.add(links);') == 1
HTML = HTML.replace('coaster.add(links);', 'coaster.add(links); coaster.userData.testRide={trains,links,lights};')
assert HTML.count(HOOK) == 1
HTML = HTML.replace(HOOK, HOOK + PROBE)


def serve(route):
    path = unquote(urlsplit(route.request.url).path).lstrip('/')
    if path.startswith('api/'):
        return route.abort()
    if path == 'chapter05/index.html':
        return route.fulfill(body=HTML, content_type='text/html; charset=utf-8')
    f = (ROOT/path).resolve()
    if not f.is_relative_to(ROOT) or not f.is_file():
        return route.fulfill(status=404, body='missing')
    return route.fulfill(path=f, content_type=mimetypes.guess_type(f.name)[0] or 'application/octet-stream')


def test(br):
    ctx = br.new_context(viewport={'width': 1280, 'height': 800}, has_touch=True)
    ctx.route(URL+'**', serve)
    ctx.add_init_script("localStorage.setItem('void-sound','0');localStorage.setItem('void-reset','9999999999999')")
    pg = ctx.new_page()
    errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.on('console', lambda m: errors.append(m.text[:300]) if 'Shader Error' in m.text else None)
    pg.set_default_timeout(9000)
    ev, until = pg.evaluate, pg.wait_for_function
    gpu = ev("""()=>{const gl=document.createElement('canvas').getContext('webgl');
      const e=gl.getExtension('WEBGL_debug_renderer_info');return gl.getParameter(e.UNMASKED_RENDERER_WEBGL)}""")
    print(gpu, flush=True)
    assert 'SwiftShader' not in gpu and 'Microsoft Basic Render' not in gpu

    def shot(name):
        if OUT:
            OUT.mkdir(parents=True, exist_ok=True)
            pg.screenshot(path=OUT/(name+'.jpg'), quality=89, scale='css')

    def tap(selector):
        pg.locator(selector).tap()
        pg.wait_for_timeout(350)

    pg.goto(URL+'chapter05/index.html?world=island&hour=12', wait_until='domcontentloaded', timeout=60000)
    until("!!window.__dbg?.rideState && !document.body.classList.contains('intro')", timeout=45000)
    until('document.getElementById("teamPick").dataset.on')
    pg.wait_for_timeout(610)
    shot('picker')
    assert ev('wheelTest.paving()'), 'path joints, edging or driving course grass'
    print('OK continuous paving and lawn coordinates, upward-facing borders', flush=True)
    tap('#tpSkip')
    until('wheelTest.visiting()')
    blocked = ev('wheelTest.access()')
    assert not blocked, blocked
    print('OK walkways, warehouse, turnstiles, arched bridge, pier and Phantom House', flush=True)
    shot('explore')
    pos = ev('wheelTest.pos()')
    pg.keyboard.down('ArrowUp')
    pg.wait_for_timeout(520)
    pg.keyboard.up('ArrowUp')
    assert ev('wheelTest.pos()') != pos and ev('wheelTest.visiting()')
    tap('#walkTeam')
    until('document.getElementById("teamPick").dataset.on')
    tap('#tpSkip')
    assert ev('wheelTest.visiting()')
    tap('#walkX')
    tap('#lWalk')
    assert ev('wheelTest.visiting()')
    ev('wheelTest.tree()')
    until('!document.querySelector("#walkChime").hidden')
    assert ev('wheelTest.visiting()')
    pos = ev('wheelTest.pos()')
    shot('walk-tree')
    tap('#walkChime')
    assert ev('wheelTest.mode()') == 'wind'
    assert pg.locator('#lookout').is_hidden()
    assert pg.locator('#chimeKeys button').count() == 7
    assert ev('wheelTest.effects()') > 0
    assert not ev('wheelTest.audio()')
    tap('#chimeSound')
    until('wheelTest.audio()')
    for i,(x,y) in enumerate(ev('wheelTest.pipes()')):
        pg.touchscreen.tap(x,y)
        assert ev('wheelTest.notes()')[i] > 0
    shot('chimes')
    tap('#chimeSound')
    before = ev('wheelTest.notes()')
    pg.keyboard.press('3')
    assert ev('wheelTest.notes()')[2] > before[2] and not ev('wheelTest.audio()')
    pg.keyboard.press('Escape')
    until('!wheelTest.mode()')
    assert ev('wheelTest.pos()') == pos
    tap('#walkChime')
    keys = pg.locator('#chimeKeys')
    boxes = [k.bounding_box() for k in keys.locator('button').all()]
    for i,b in enumerate(boxes):
        pg.mouse.move(b['x']+b['width']/2,b['y']+20,steps=3)
        if not i:
            pg.mouse.down()
    pg.mouse.up()
    assert min(ev('wheelTest.notes()')) > 0
    tap('#chimeBack')
    assert ev('wheelTest.visiting()') and ev('wheelTest.pos()') == pos
    print('OK wind chimes, sound, touch, drag, hotkeys and return to walk', flush=True)
    tap('#walkX')
    print('OK no-team exploration, movement, team picker and map', flush=True)
    until('!document.querySelector("#openWheel").hidden')
    assert ev("wheelTest.people()") == 250
    facilities = ev('wheelTest.facilities()')
    assert all(facilities.values()), facilities
    assert ev('wheelTest.course()'), 'course gates, slope, parking or bench legs'
    assert ev('wheelTest.parade()'), 'parade loop, mascot or fountain paths'
    print('OK full Harmonia circuit, four floats, Void and both fountain paths', flush=True)
    assert not ev('wheelTest.pavilion()')
    print('OK six bays, moving gate, hill and bench alignment', flush=True)
    until('wheelTest.spray() && !wheelTest.tips()')
    gardens = ev('wheelTest.gardens()')
    assert gardens['free'] and gardens['beds'] == 23 and gardens['missing'] == 0, gardens
    assert gardens['jets'] == [8, 8], gardens
    assert ev('__vik().site')
    ev('wheelTest.viking(true)')
    assert ev('__vik().on && !__vik().site && __vik().swing && __vik().kids===1')
    ev('wheelTest.viking(false)')
    assert ev('__vik().site && !__vik().swing && !__vik().kids')
    print('OK paths, cascade, level of detail, trims and Viking site', flush=True)
    stats = ev('wheelTest.flowers()')
    assert stats['n']>200 and stats['bad']==0, stats
    ev('wheelTest.card()')
    tap('#iIsl [data-view="wind"]')
    assert ev('wheelTest.mode()') == 'wind'
    tap('#chimeBack')
    tap('#iX')
    pg.wait_for_timeout(380)
    origin = ev('__dbg.camera.position.toArray()')
    tap('#openWheel')
    assert ev('wheelTest.mode()') == 'sunset'
    shot('sunset')
    tap('#lookout [data-view=ride]')
    xyz = ev('__dbg.camera.position.toArray()')
    pg.wait_for_timeout(680)
    assert ev('__dbg.camera.position.toArray()') != xyz
    q = ev('__dbg.camera.quaternion.toArray()')
    pg.keyboard.press('ArrowRight')
    pg.wait_for_timeout(150)
    assert ev('__dbg.camera.quaternion.toArray()') != q
    shot('ride')
    tap('#lookout [data-view=tower]')
    assert ev('wheelTest.mode()') == 'tower'
    assert min(ev('wheelTest.light()'))>0
    shot('tower')
    assert ev("[...document.querySelectorAll('#lookout [data-view]')].map(b=>b.dataset.view)") == [
        'sunset', 'ride', 'tower', 'pavilion'
    ]
    tap('#lookout [data-view=pavilion]')
    assert ev('wheelTest.mode()') == 'pavilion'
    assert ev('wheelTest.pavilion()')
    shot('pavilion')
    pg.keyboard.press('Escape')
    until('!wheelTest.mode()')
    assert pg.locator('#hr').input_value() == '12'
    assert not ev('wheelTest.pavilion()')
    assert max(abs(x-y) for x,y in zip(origin,ev('__dbg.camera.position.toArray()'))) < .1
    print('OK 250 visitors, flowers, sunset, moving gondola, tower, return', stats, flush=True)

    ev("""()=>{const h=document.querySelector('#hr');h.value=20.75;h.dispatchEvent(new Event('input'));wheelTest.hold(true)}""")
    until("wheelTest.light().every(n=>n===0) && __dbg.rideState()['dl-ferris'].s===0")
    until('!wheelTest.spray() && !wheelTest.tips()')
    until('!wheelTest.effects()')
    assert not ev('wheelTest.pavilion()')
    assert pg.locator('#openWheel').is_hidden()
    stopped = ev('wheelTest.coaster()')
    assert stopped['lengths'] == [7, 7] and stopped['links'] == 12, stopped
    assert stopped['riders'] == 0 and not stopped['lit'], stopped
    pg.wait_for_timeout(180)
    assert ev('wheelTest.coaster()') == stopped, 'coaster moved during blackout'
    ev('wheelTest.hold(false)')
    until('!document.querySelector("#openWheel").hidden')
    until('''before=>{const now=wheelTest.coaster();
      return now.lit && now.riders===28 && now.positions.every((p,i)=>
        p.every(Number.isFinite) && p.some((v,j)=>Math.abs(v-before[i][j])>.01));}''', arg=stopped['positions'])
    print('OK both seven-car trains stop and restart, lamps and 28 riders follow power', flush=True)
    ev('wheelTest.sim(true)')
    until('!wheelTest.on()')
    until('!wheelTest.effects()')
    assert not ev('wheelTest.pavilion()')
    ev('wheelTest.sim(false)')
    until('wheelTest.on()')
    ev('()=>{wheelTest.free();wheelTest.summit()}')
    until('!document.querySelector("#walkWheel").hidden')
    pos = ev('wheelTest.pos()')
    tap('#walkWheel')
    assert ev('wheelTest.mode()') == 'ride'
    tap('#leaveWheel')
    assert ev('wheelTest.pos()') == pos
    assert pg.locator('#hr').input_value() == '20.75'
    ev('()=>{wheelTest.stop();__dbg.setWorld("erica",true)}')
    assert pg.locator('#openWheel').is_hidden()
    assert ev('__dbg.hemi.color.getHex()') == 0xffffff
    print('OK blackout, simulator, summit, disembarkation and campus', flush=True)
    ev('()=>{wheelTest.setup();__dbg.setWorld("island",true)}')
    until("__dbg.rideState()['dl-ferris'].s===0")
    ev('wheelTest.go()')
    until("wheelTest.mission()==='q1'")
    until('wheelTest.tips() && !wheelTest.spray()')
    assert ev('wheelTest.gardens().sprays') == [False, False]
    wake = ev('wheelTest.wake()')
    assert wake['restored'], wake
    assert wake['shots'] == [[0, 0, 0], [1, 0, 0], [1, 1, 0], [1, 1, 1], [1, 1, 1]], wake
    print('OK 23 planters, paired fountains, staged power and camera return', flush=True)
    until("__dbg.rideState()['dl-ferris'].s===1")
    until('!wheelTest.tips() && wheelTest.spray()')
    assert pg.locator('#openWheel').is_hidden() and pg.locator('#walkWheel').is_hidden()
    ev('wheelTest.tree()')
    pg.wait_for_timeout(250)
    assert pg.locator('#walkChime').is_hidden() and pg.locator('#chimeDeck').is_hidden()
    print('OK first mission, lights restored, tour stayed closed', flush=True)
    assert not errors, errors
    ctx.close()


if __name__ == '__main__':
    for name in ('chrome-headless-shell', 'ffmpeg'):
        jobs = subprocess.check_output(['tasklist', '/FI', 'IMAGENAME eq '+name+'.exe', '/NH'])
        if name.encode() in jobs:
            sys.exit('busy '+name)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=GPU)
        try:
            test(browser)
        finally:
            browser.close()
