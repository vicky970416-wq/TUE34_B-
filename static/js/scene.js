// V2.0：玩具收藏感 3D 拆彈控制室與 Q 版公仔角色。
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
export const REVISION = THREE.REVISION;
const SWEEP_START = 210 * Math.PI / 180;
const SWEEP = 240 * Math.PI / 180;
const ZONES = [{from:0,to:.6,color:0x55dfb0},{from:.6,to:.8,color:0xffc247},{from:.8,to:1,color:0xff6474}];
const mat=(color,roughness=.55,metalness=0)=>new THREE.MeshStandardMaterial({color,roughness,metalness});
function rounded(w,h,d,r,color){return new THREE.Mesh(new RoundedBoxGeometry(w,h,d,4,r),mat(color));}
function labelTexture(text,hex){const c=document.createElement('canvas');c.width=512;c.height=128;const g=c.getContext('2d');g.fillStyle='#17283f';g.fillRect(0,0,512,128);g.strokeStyle=hex;g.lineWidth=7;g.strokeRect(4,4,504,120);g.fillStyle='#fff7e8';g.font='bold 43px sans-serif';g.textAlign='center';g.textBaseline='middle';g.fillText(text,256,67,480);const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;return t;}
const LOOKS = [
 {skin:0xffc99f,hair:0x49352e,accent:0xffd16a,kind:'fringe'},
 {skin:0xf1b98f,hair:0x241f35,accent:0x9ce7dc,kind:'bob'},
 {skin:0xffd2b5,hair:0x7a3e2b,accent:0xff9db8,kind:'twin'},
 {skin:0xd99b73,hair:0x171923,accent:0x9ebcff,kind:'short'},
 {skin:0xf3c7a5,hair:0xb77b35,accent:0xc5a7ff,kind:'long'},
 {skin:0xb97855,hair:0x30251f,accent:0x8be0a9,kind:'curl'},
 {skin:0xffdfc7,hair:0x704d75,accent:0xffc77b,kind:'bob'},
 {skin:0xc98b68,hair:0x202b38,accent:0xff8d78,kind:'short'},
];
function makeDoll(hex,lookIndex=0){
 const look=LOOKS[lookIndex%LOOKS.length];
 const g=new THREE.Group(), skin=mat(look.skin,.72), shirt=mat(hex,.42), dark=mat(0x26334a,.65), hair=mat(look.hair,.7), white=mat(0xfff8e9), black=mat(0x20202a,.3), blush=mat(0xf18b86,.8);
 const add=(geo,m,x,y,z,sx=1,sy=1,sz=1)=>{const o=new THREE.Mesh(geo,m);o.position.set(x,y,z);o.scale.set(sx,sy,sz);g.add(o);return o;};
 const sph=new THREE.SphereGeometry(1,24,18);
 // Shoes and legs
 add(new THREE.CapsuleGeometry(.13,.42,5,10),dark,-.19,.42,0);add(new THREE.CapsuleGeometry(.13,.42,5,10),dark,.19,.42,0);
 add(new THREE.SphereGeometry(.17,16,12),white,-.2,.16,.08,1.25,.7,1.5);add(new THREE.SphereGeometry(.17,16,12),white,.2,.16,.08,1.25,.7,1.5);
 // Body, collar, arms
 add(new THREE.CapsuleGeometry(.38,.48,6,12),shirt,0,1.02,0,1.12,1, .85);
 add(new THREE.TorusGeometry(.19,.055,8,24),white,0,1.32,.03,1,1,.7);
 const armL=add(new THREE.CapsuleGeometry(.12,.42,5,10),shirt,-.49,1.05,0);armL.rotation.z=-.25;
 const armR=add(new THREE.CapsuleGeometry(.12,.42,5,10),shirt,.49,1.05,0);armR.rotation.z=.25;
 add(sph,skin,-.52,.78,.02,.15,.15,.15);add(sph,skin,.52,.78,.02,.15,.15,.15);
 // Neck and oversized head
 add(new THREE.CylinderGeometry(.13,.15,.2,16),skin,0,1.43,0);
 add(sph,skin,0,1.92,.02,.62,.69,.53);
 // Hair cap and fringe, stylized side locks
 add(sph,hair,0,2.31,-.035,.64,.39,.56);
 add(sph,hair,-.39,2.18,.36,.27,.27,.22);add(sph,hair,.05,2.22,.48,.31,.22,.16);add(sph,hair,.39,2.17,.34,.24,.28,.2);
 // Each selectable look gets a distinct silhouette and a small signature accessory.
 if(look.kind==='bob'){
   add(sph,hair,-.52,1.98,.02,.19,.48,.25);add(sph,hair,.52,1.98,.02,.19,.48,.25);
 } else if(look.kind==='twin'){
   add(sph,hair,-.55,2.42,-.02,.23,.25,.23);add(sph,hair,.55,2.42,-.02,.23,.25,.23);
   const tie=mat(look.accent,.4);add(sph,tie,-.56,2.24,.12,.12,.1,.1);add(sph,tie,.56,2.24,.12,.1,.1);
 } else if(look.kind==='long'){
   add(sph,hair,-.55,1.72,-.02,.17,.62,.2);add(sph,hair,.55,1.72,-.02,.17,.62,.2);
 } else if(look.kind==='curl'){
   for(const x of [-.48,-.25,0,.25,.48]) add(sph,hair,x,2.48,-.02,.19,.2,.2);
 } else if(look.kind==='short'){
   add(sph,hair,-.48,2.06,.18,.2,.31,.25);add(sph,hair,.48,2.06,.18,.2,.31,.25);
 }
 const headband=rounded(.9,.07,.08,.035,look.accent);headband.position.set(0,2.47,.12);g.add(headband);
 // ears
 add(sph,skin,-.61,1.92,0,.13,.18,.12);add(sph,skin,.61,1.92,0,.13,.18,.12);
 // eyes, highlights, cheeks and smile
 for(const x of [-.22,.22]){add(sph,white,x,1.98,.49,.105,.13,.045);add(sph,black,x,1.98,.535,.055,.085,.03);add(sph,white,x-.018,2.02,.56,.022,.027,.012);}
 add(sph,blush,-.39,1.82,.43,.13,.065,.025);add(sph,blush,.39,1.82,.43,.13,.065,.025);
 const smile=new THREE.Mesh(new THREE.TorusGeometry(.105,.018,6,20,Math.PI),black);smile.position.set(0,1.77,.51);smile.rotation.z=Math.PI;g.add(smile);
 // Decorative chest badge
 add(new THREE.CylinderGeometry(.075,.075,.035,20),mat(look.accent,.3,.2),.23,1.05,.34).rotation.x=Math.PI/2;
 if(lookIndex%3===1){
   const frame=mat(look.accent,.3,.15);
   for(const x of [-.22,.22]){const lens=new THREE.Mesh(new THREE.TorusGeometry(.115,.025,8,24),frame);lens.position.set(x,2.0,.55);g.add(lens);}
   const bridge=rounded(.16,.035,.035,.015,look.accent);bridge.position.set(0,2.0,.56);g.add(bridge);
 } else if(lookIndex%3===2){
   for(const x of [-.64,.64]){const e=new THREE.Mesh(new THREE.SphereGeometry(.065,12,10),mat(look.accent,.25,.3));e.position.set(x,1.83,.02);g.add(e);}
 }
 return g;
}
export function createScene(canvas,helpers={}){
 const colorOf=helpers.color||(()=> '#e69f00'),symOf=helpers.symbol||(()=> '●'),lookOf=helpers.appearance||(()=>0);
 const renderer=new THREE.WebGLRenderer({canvas,antialias:true,alpha:false});renderer.setPixelRatio(Math.min(devicePixelRatio||1,2));renderer.outputColorSpace=THREE.SRGBColorSpace;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.15;
 const scene=new THREE.Scene();scene.background=new THREE.Color(0x14243a);scene.fog=new THREE.Fog(0x14243a,19,42);
 const camera=new THREE.PerspectiveCamera(43,1,.1,100);const target=new THREE.Vector3(0,2.0,0);let zoom=1,baseDistance=17;
 let placeCamera=function(){const d=baseDistance*zoom;camera.position.set(0,target.y+d*.19,d);camera.lookAt(target);};
 function renderOnce(){renderer.render(scene,camera)}
 function resize(){
   const rect=canvas.getBoundingClientRect();
   const w=Math.max(1,Math.round(rect.width)),h=Math.max(1,Math.round(rect.height));
   renderer.setSize(w,h,false);
   camera.aspect=w/h;
   camera.fov=43;
   const v=THREE.MathUtils.degToRad(camera.fov/2),hh=Math.atan(Math.tan(v)*camera.aspect);
   // Keep a stable vertical composition; widen the view on landscape screens instead of flattening the scene.
   baseDistance=Math.max(10.8/Math.tan(hh),8.2/Math.tan(v),13.5);
   placeCamera();renderOnce();
 }
 const resizeObserver=new ResizeObserver(resize);resizeObserver.observe(canvas);
 addEventListener('resize',resize);addEventListener('wheel',e=>{if(e.target.closest?.('.ui'))return;zoom=THREE.MathUtils.clamp(zoom+Math.sign(e.deltaY)*.04,.85,1.18);placeCamera();renderOnce();e.preventDefault();},{passive:false});
 scene.add(new THREE.HemisphereLight(0xe4f2ff,0x26364d,2.0));const key=new THREE.DirectionalLight(0xffe5bd,3.2);key.position.set(-5,10,8);scene.add(key);const fill=new THREE.DirectionalLight(0x77baff,1.8);fill.position.set(7,5,3);scene.add(fill);const rim=new THREE.PointLight(0xffbd54,24,22);rim.position.set(0,6,-2);scene.add(rim);
 // Control-room shell, illuminated trims and wall panels
 const wall=rounded(24,13,.45,.3,0x203954);wall.position.set(0,4.8,-5.1);scene.add(wall);
 const inset=rounded(19.5,9.5,.12,.25,0x172b45);inset.position.set(0,4.8,-4.82);scene.add(inset);
 for(let i=0;i<9;i++){const x=-8+i*2;const p=rounded(1.72,1.05,.16,.14,i%2?0x294969:0x315575);p.position.set(x,7.5,-4.55);scene.add(p);const led=new THREE.Mesh(new THREE.SphereGeometry(.09,16,12),new THREE.MeshStandardMaterial({color:0xffc247,emissive:0xffa51e,emissiveIntensity:1.8}));led.position.set(x,7.55,-4.42);scene.add(led);}
 // side light strips
 for(const x of [-9.7,9.7]){const bar=rounded(.12,7,.12,.05,0x4b8cb6);bar.position.set(x,4.7,-4.5);scene.add(bar);}
 // Main tabletop, bevelled rim and inset surface
 const table=rounded(17,.72,5.6,.32,0x405b78);table.position.set(0,-.1,.2);scene.add(table);const top=rounded(16.5,.18,5.15,.25,0x243c59);top.position.set(0,.31,.2);scene.add(top);
 for(let x=-7.2;x<=7.21;x+=14.4){const strip=rounded(.08,.05,4.7,.03,0x8ec8e8);strip.position.set(x,.42,.2);scene.add(strip);}
 // Central bomb gauge
 const dial=new THREE.Group();dial.position.set(0,3.45,-1.1);scene.add(dial);
 const back=new THREE.Mesh(new THREE.CylinderGeometry(2.65,2.65,.45,64),mat(0x14243a,.35,.35));back.rotation.x=Math.PI/2;dial.add(back);
 const rimRing=new THREE.Mesh(new THREE.TorusGeometry(2.55,.12,12,72),mat(0x8eb6d7,.28,.55));rimRing.position.z=.27;dial.add(rimRing);
 for(const z of ZONES){const a0=SWEEP_START-SWEEP*z.from,a1=SWEEP_START-SWEEP*z.to;const arc=new THREE.Mesh(new THREE.RingGeometry(2.0,2.38,48,1,a1,a0-a1),new THREE.MeshBasicMaterial({color:z.color,side:THREE.DoubleSide}));arc.position.z=.29;dial.add(arc);}
 const pivot=new THREE.Group();pivot.position.z=.42;const needle=rounded(.13,2.05,.09,.05,0xfff0c9);needle.position.y=.92;pivot.add(needle);dial.add(pivot);
 const hub=new THREE.Mesh(new THREE.SphereGeometry(.23,24,16),mat(0xffc247,.25,.15));hub.position.z=.47;dial.add(hub);
 const digitCanvas=document.createElement('canvas');digitCanvas.width=512;digitCanvas.height=192;const digitTex=new THREE.CanvasTexture(digitCanvas);digitTex.colorSpace=THREE.SRGBColorSpace;
 const digit=new THREE.Mesh(new THREE.PlaneGeometry(2.1,.78),new THREE.MeshBasicMaterial({map:digitTex,transparent:true}));digit.position.set(0,-1.02,.36);dial.add(digit);
 function drawDigits(total,bomb){const c=digitCanvas.getContext('2d');c.clearRect(0,0,512,192);c.fillStyle='#101c2d';c.beginPath();c.roundRect(30,8,452,176,24);c.fill();c.fillStyle='#ffd16a';c.font='bold 112px sans-serif';c.textAlign='center';c.textBaseline='middle';c.fillText(String(total),256,77);c.fillStyle='#c4d4e8';c.font='bold 38px sans-serif';c.fillText(`/ ${bomb}`,256,151);digitTex.needsUpdate=true;}
 const lamps=[-3.8,3.8].map(x=>{const m=new THREE.Mesh(new THREE.SphereGeometry(.3,24,16),new THREE.MeshStandardMaterial({color:0x55dfb0,emissive:0x55dfb0,emissiveIntensity:1.5}));m.position.set(x,3.55,-.95);scene.add(m);const stem=rounded(.13,.55,.13,.06,0x55718f);stem.position.set(x,3.08,-.95);scene.add(stem);return m;});
 const label=new THREE.Mesh(new THREE.PlaneGeometry(2.3,.56),new THREE.MeshBasicMaterial({map:labelTexture('CARD SUPPLY  ∞','#ffc247'),transparent:false}));label.position.set(5.1,1.45,-.9);scene.add(label);
 // Decorative console status buttons
 for(let i=0;i<5;i++){const b=new THREE.Mesh(new THREE.CylinderGeometry(.13,.13,.08,24),mat([0x55dfb0,0xffc247,0x78baff,0xff7180,0xb9a5ff][i],.25,.1));b.position.set(-2+i, .43,2.1);scene.add(b);}
 // 會移動的玩具炸彈
 const bomb=new THREE.Group();bomb.position.set(0,1,3.2);scene.add(bomb);
 const bombMat=new THREE.MeshStandardMaterial({color:0x1b1f2a,roughness:.3,metalness:.5,emissive:0xff2233,emissiveIntensity:0});
 const body=new THREE.Mesh(new THREE.SphereGeometry(.48,32,24),bombMat);bomb.add(body);
 const cap=new THREE.Mesh(new THREE.CylinderGeometry(.16,.16,.18,20),mat(0x8eb6d7,.3,.6));cap.position.y=.5;bomb.add(cap);
 const fuse=new THREE.Mesh(new THREE.CylinderGeometry(.035,.035,.34,8),mat(0xd9c39a));fuse.position.set(.07,.73,0);fuse.rotation.z=-.4;bomb.add(fuse);
 const spark=new THREE.Mesh(new THREE.SphereGeometry(.09,10,8),new THREE.MeshBasicMaterial({color:0xffe27a}));spark.position.set(.14,.9,0);bomb.add(spark);
 const bombLight=new THREE.PointLight(0xff3344,0,9);bomb.add(bombLight);
 const bombGoal=new THREE.Vector3(0,1,3.2);
 // 左右安全屏障:總數越高越往中間夾
 const barriers=[-1,1].map(side=>{const m=new THREE.Mesh(new THREE.BoxGeometry(.35,3.6,.3),new THREE.MeshStandardMaterial({color:0x55dfb0,emissive:0x2fb385,emissiveIntensity:.9,transparent:true,opacity:.75}));m.position.set(side*7.6,3.5,-1.9);scene.add(m);return{m,side};});
 let remaining=99,fogged=false;
 const seatGroup=new THREE.Group();scene.add(seatGroup);let seatKey=null,seats=new Map();
 function rebuildSeats(st){seatGroup.clear();seats=new Map();const n=st.turn_order.length,spread=Math.min(150,40+n*14)*Math.PI/180;st.turn_order.forEach((id,i)=>{const a=n===1?0:-spread/2+spread*i/(n-1),x=Math.sin(a)*6.8,z=1.45+(1-Math.cos(a))*1.45,hex=colorOf(id),grp=new THREE.Group();grp.position.set(x,0,z);const doll=makeDoll(hex,lookOf(id));grp.add(doll);const podium=rounded(1.25,.16,.95,.18,0x56799c);podium.position.set(0,.08,.02);grp.add(podium);const ring=new THREE.Mesh(new THREE.TorusGeometry(.82,.065,10,40),new THREE.MeshBasicMaterial({color:0xffd16a}));ring.rotation.x=Math.PI/2;ring.position.y=.2;ring.visible=false;grp.add(ring);const tag=new THREE.Sprite(new THREE.SpriteMaterial({map:labelTexture(`${symOf(id)}  ${st.players.find(p=>p.id===id).name}`,hex),depthTest:false}));tag.scale.set(2.35,.59,1);tag.position.y=3.12;grp.add(tag);seatGroup.add(grp);seats.set(id,{grp,ring,doll});});}
 // ---------- 動畫系統 ----------
 let rendered=false,targetRatio=0,dispRatio=0,curId=null,over=false,shake=0,shakeBase=new THREE.Vector3(),dialSpin=0;
 const anims=[],clock=new THREE.Clock();
 const addAnim=(dur,fn)=>anims.push({t:0,dur,fn});
 const ease=t=>t<.5?2*t*t:1-Math.pow(-2*t+2,2)/2;
 function seatWorld(id){const s=seats.get(id);return s?s.grp.position.clone():new THREE.Vector3();}
 function burst(pos,{count=24,color=0xffc247,speed=4,up=3,life=1,size=.12,gravity=9}={}){
   const m=new THREE.MeshBasicMaterial({color,transparent:true}),geo=new THREE.SphereGeometry(size,8,6),ps=[];
   for(let i=0;i<count;i++){const o=new THREE.Mesh(geo,m.clone());o.position.copy(pos);const a=Math.random()*Math.PI*2,r=Math.random()*speed;o.userData.v=new THREE.Vector3(Math.cos(a)*r,up*(.4+Math.random()),Math.sin(a)*r);scene.add(o);ps.push(o);}
   addAnim(life,(k,dt)=>{for(const o of ps){o.userData.v.y-=gravity*dt;o.position.addScaledVector(o.userData.v,dt);o.material.opacity=1-k;o.scale.setScalar(1-k*.6);}if(k>=1)for(const o of ps){scene.remove(o);o.material.dispose();}});
 }
 function ringPulse(pos,color){
   const r=new THREE.Mesh(new THREE.TorusGeometry(.6,.07,10,40),new THREE.MeshBasicMaterial({color,transparent:true}));r.rotation.x=Math.PI/2;r.position.copy(pos);r.position.y=1;scene.add(r);
   addAnim(.7,(k)=>{r.scale.setScalar(1+k*2.2);r.position.y=1+k*1.6;r.material.opacity=1-k;if(k>=1){scene.remove(r);r.material.dispose();}});
 }
 function hop(id,h=.55,dur=.45){const s=seats.get(id);if(!s)return;s.hopT=0;addAnim(dur,(k)=>{s.hop=Math.sin(k*Math.PI)*h;if(k>=1)s.hop=0;});}
 const flash=new THREE.PointLight(0xffe0a0,0,40);flash.position.set(0,4,2);scene.add(flash);
 function explode(id,lethal){
   const origin=new THREE.Vector3(0,3.45,-.4);
   burst(origin,{count:70,color:0xffa51e,speed:7,up:6,life:1.4,size:.2});
   burst(origin,{count:40,color:0xff4757,speed:5,up:5,life:1.2,size:.15});
   burst(origin,{count:30,color:0xfff3c4,speed:9,up:4,life:.8,size:.1});
   addAnim(.9,(k)=>{flash.intensity=(1-k)*260;});
   shake=1;
   burst(origin,{count:34,color:0x77808c,speed:2.5,up:2,life:2,size:.38,gravity:-1.2});
   const s=seats.get(id);if(s){s.fall=0;addAnim(lethal?.9:1.5,(k)=>{s.fall=lethal?ease(k):Math.sin(k*Math.PI);});}
 }
 function onEvents(events,st){
   for(const e of events){
     const d=e.data||{},id=e.player_id;
     if(e.type==='card_played'){hop(id);const pos=seatWorld(id);burst(pos.setY(1.6),{count:10,color:0xffd16a,speed:2.2,up:2.5,life:.6,size:.08});}
     else if(e.type==='skill_used'){hop(id,.8,.55);ringPulse(seatWorld(id),0x78baff);}
     else if(e.type==='reverse'){dialSpin=1;}
     else if(e.type==='assign'){ringPulse(seatWorld(d.target_id!=null?d.target_id:id),0xffc247);}
     else if(e.type==='bomb_check'){shake=Math.max(shake,.35);}
     else if(e.type==='shield_used'){ringPulse(seatWorld(id),0x55dfb0);burst(seatWorld(id).setY(1.8),{count:30,color:0x9ff0d0,speed:3,up:4,life:1,size:.1,gravity:3});}
     else if(e.type==='bonus_triggered'){burst(seatWorld(id).setY(1),{count:40,color:0xffe27a,speed:2,up:6,life:1.4,size:.1,gravity:-1});ringPulse(seatWorld(id),0xffe27a);}
     else if(e.type==='explosion'){explode(id,d.lethal);}
     else if(e.type==='fake_bomb'){const at=bomb.position.clone();burst(at,{count:40,color:0xffe27a,speed:4,up:4,life:.9,size:.07});burst(at,{count:24,color:0x55dfb0,speed:2.5,up:3,life:1.3,size:.12,gravity:1});const g=new THREE.PointLight(0x35ffaa,0,30);g.position.set(0,4,3);scene.add(g);addAnim(1.4,(k)=>{g.intensity=Math.sin(k*Math.PI)*120;if(k>=1)scene.remove(g);});}
     else if(e.type==='fog'){burst(new THREE.Vector3(0,2.5,0),{count:45,color:0xb9a5ff,speed:5,up:1.5,life:1.8,size:.35,gravity:-.4});}
   }
 }
 function tick(){
   const dt=Math.min(clock.getDelta(),.05),time=clock.elapsedTime;
   for(let i=anims.length-1;i>=0;i--){const a=anims[i];a.t+=dt;const k=Math.min(a.t/a.dur,1);a.fn(k,dt);if(k>=1)anims.splice(i,1);}
   dispRatio+=(targetRatio-dispRatio)*Math.min(1,dt*6);
   pivot.rotation.z=SWEEP_START-SWEEP*Math.min(dispRatio,1)-Math.PI/2+(targetRatio>=.8&&!over?Math.sin(time*40)*.015:0);
   if(dialSpin>0){dialSpin=Math.max(0,dialSpin-dt*1.6);dial.rotation.y=ease(1-dialSpin)*Math.PI*2;}else dial.rotation.y=0;
   for(const [id,s] of seats){
     const cur=id===curId&&!over;
     s.ring.rotation.z+=dt*1.5;
     s.ring.scale.setScalar(cur?1+Math.sin(time*5)*.06:1);
     const bob=Math.sin(time*2+id)*.04;
     let y=(s.hop||0)+(cur?Math.abs(Math.sin(time*3))*.12:bob);
     let rotX=0,rotZ=Math.sin(time*1.5+id)*.02;
     if(over&&s.mood==='win'){y=Math.abs(Math.sin(time*5+id))*.7;rotZ=Math.sin(time*6+id)*.12;}
     if(s.mood==='lose'||s.fall){rotX=-(s.fall||0)*1.35;y=-(s.fall||0)*.15;}
     s.doll.position.y=y;s.doll.rotation.x=rotX;s.doll.rotation.z=rotZ;
   }
   if(flash.intensity>0&&!anims.length)flash.intensity=0;
   if(shake>0){shake=Math.max(0,shake-dt*1.4);const m=shake*.35;camera.position.set(shakeBase.x+(Math.random()-.5)*m,shakeBase.y+(Math.random()-.5)*m,shakeBase.z);}
   else if(camera.position.x!==shakeBase.x||camera.position.y!==shakeBase.y){camera.position.copy(shakeBase);}
   // 炸彈滑到目前玩家面前;剩 10 以內時心跳震動,越近越快
   const gap=bomb.position.distanceTo(bombGoal);
   bomb.position.lerp(bombGoal,Math.min(1,dt*4));
   bomb.position.y=bombGoal.y+Math.min(gap*.35,1.6)+Math.sin(time*3)*.05;
   spark.scale.setScalar(.7+Math.random()*.8);
   const danger=!over&&!fogged&&remaining<=10;
   const beat=danger?Math.pow(Math.max(0,Math.sin(time*(5+(10-remaining)*1.3))),2):0;
   body.scale.setScalar(1+beat*.14);bombMat.emissiveIntensity=beat*.9;bombLight.intensity=beat*30;
   bomb.rotation.z=danger?Math.sin(time*45)*.04*(1+beat):0;
   for(const b of barriers){const x=b.side*(7.6-4.5*Math.min(dispRatio,1));b.m.position.x+=(x-b.m.position.x)*Math.min(1,dt*5);b.m.visible=!fogged||Math.random()>.35;}
   renderOnce();
 }
 let raf=0;function loop(){raf=requestAnimationFrame(loop);try{tick();}catch(err){console.error('動畫錯誤',err);cancelAnimationFrame(raf);}}
 const _place=placeCamera;placeCamera=function(){_place();shakeBase.copy(camera.position);};
 function update(st){
   if(seatKey!==st.game_id){seatKey=st.game_id;rebuildSeats(st);dispRatio=0;over=false;}
   fogged=st.fogged;remaining=fogged?99:st.remaining;
   targetRatio=fogged?.5:st.ratio;over=st.phase==='game_over';curId=st.current_player_id;
   const holder=seats.get(over?st.loser_id:curId);
   if(holder)bombGoal.set(holder.grp.position.x*.94,.95,holder.grp.position.z+1.25);
   drawDigits(fogged?'??':st.total,st.bomb);
   const c=fogged?0xb9a5ff:st.ratio>=.8?0xff6474:st.ratio>=.6?0xffc247:0x55dfb0;
   for(const l of lamps){l.material.color.setHex(c);l.material.emissive.setHex(c);}
   for(const [id,s] of seats){const cur=id===st.current_player_id&&!over;s.ring.visible=cur;s.grp.scale.setScalar(cur?1.08:1);
     s.mood=over?(st.loser_id===id?'lose':(st.winner_ids||[]).includes(id)?'win':null):null;if(!over&&!s.fallLocked){s.fall=0;}}
   rendered=true;
 }
 resize();loop();
 return{update,onEvents,renderOnce,get rendered(){return rendered;},dispose(){cancelAnimationFrame(raf);resizeObserver.disconnect();removeEventListener('resize',resize);renderer.dispose();}};
}
