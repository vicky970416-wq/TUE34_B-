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
 function placeCamera(){const d=baseDistance*zoom;camera.position.set(0,target.y+d*.19,d);camera.lookAt(target);}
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
 const seatGroup=new THREE.Group();scene.add(seatGroup);let seatKey=null,seats=new Map();
 function rebuildSeats(st){seatGroup.clear();seats=new Map();const n=st.turn_order.length,spread=Math.min(150,40+n*14)*Math.PI/180;st.turn_order.forEach((id,i)=>{const a=n===1?0:-spread/2+spread*i/(n-1),x=Math.sin(a)*6.8,z=1.45+(1-Math.cos(a))*1.45,hex=colorOf(id),grp=new THREE.Group();grp.position.set(x,0,z);const doll=makeDoll(hex,lookOf(id));grp.add(doll);const podium=rounded(1.25,.16,.95,.18,0x56799c);podium.position.set(0,.08,.02);grp.add(podium);const ring=new THREE.Mesh(new THREE.TorusGeometry(.82,.065,10,40),new THREE.MeshBasicMaterial({color:0xffd16a}));ring.rotation.x=Math.PI/2;ring.position.y=.2;ring.visible=false;grp.add(ring);const tag=new THREE.Sprite(new THREE.SpriteMaterial({map:labelTexture(`${symOf(id)}  ${st.players.find(p=>p.id===id).name}`,hex),depthTest:false}));tag.scale.set(2.35,.59,1);tag.position.y=3.12;grp.add(tag);seatGroup.add(grp);seats.set(id,{grp,ring,doll});});}
 let rendered=false;function update(st){if(seatKey!==st.game_id){seatKey=st.game_id;rebuildSeats(st);}pivot.rotation.z=SWEEP_START-SWEEP*Math.min(st.ratio,1)-Math.PI/2;drawDigits(st.total,st.bomb);const c=st.ratio>=.8?0xff6474:st.ratio>=.6?0xffc247:0x55dfb0;for(const l of lamps){l.material.color.setHex(c);l.material.emissive.setHex(c);}for(const [id,s]of seats){const cur=id===st.current_player_id&&st.phase!=='game_over';s.ring.visible=cur;s.grp.scale.setScalar(cur?1.08:1);}renderOnce();rendered=true;}
 resize();return{update,onEvents(){},renderOnce,get rendered(){return rendered;},dispose(){resizeObserver.disconnect();removeEventListener('resize',resize);renderer.dispose();}};
}
