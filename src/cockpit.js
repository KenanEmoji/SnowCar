import * as T from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { clamp, GLSL_NOISE } from './noise.js';

// In local body coordinates X points through the windshield and Z is passenger side.
const PI = Math.PI;
const V = (x, y, z) => new T.Vector3(x,y,z);
const material = (color, roughness = 0.76, metalness = 0) => new T.MeshStandardMaterial({color, roughness, metalness});
function mount(parent, geo, mat, x = 0, y = 0, z = 0) {
  const part = new T.Mesh(geo, mat);
  part.position.set(x,y,z);
  parent.add(part);
  return part;
}
function block(parent, mat, x,y,z, l,h,w, bevel = 0.004) {
  return mount(parent, new RoundedBoxGeometry(l,h,w,2,bevel), mat,x,y,z);
}
function face(parent, x,y,z, width,height, draw) {
  const canvas = document.createElement('canvas');
  canvas.width = 512;
  canvas.height = Math.round(512*height/width);
  draw(canvas.getContext('2d'),canvas.height);
  const map = new T.CanvasTexture(canvas);
  map.colorSpace = T.SRGBColorSpace;
  map.anisotropy = 8;
  return mount(parent, new T.PlaneGeometry(width,height).rotateY(-PI/2),
    new T.MeshBasicMaterial({map,transparent:true}),x,y,z);
}

function instruments(root, trim, black, red) {
  const cluster = new T.Group();
  root.add(cluster);
  cluster.position.set(0.285,1.157,-0.33);
  cluster.rotation.z = -0.21;
  block(cluster,black,0,0,0,0.066,0.178,0.397,0.023);
  function dial(z, max, step, title) {
    const dial = new T.Group();
    cluster.add(dial);
    dial.position.set(-0.036,0,z);
    mount(dial, new T.TorusGeometry(0.069,0.003,8,48).rotateY(PI/2),trim);
    face(dial,0,0,0,0.136,0.136,(c) => {
      c.translate(256,256);
      c.beginPath(); c.arc(0,0,254,0,2*PI); c.fillStyle='#0b121a'; c.fill();
      c.textAlign='center'; c.textBaseline='middle';
      c.font='bold 32px Arial';
      for(let i=0;i<=max/step*5;i++){
        const a = (i*step/(max*5)-0.5)*4.55;
        c.save(); c.rotate(a);
        c.fillStyle = i*step/5 >= max*0.82 ? '#ff542a' : '#fff2cb';
        c.fillRect(-3,-240,6,i%5 ? 14 : 32);
        if(i%5===0) {
          c.translate(0,-174); c.rotate(-a); c.fillText(i*step/5,0,0);
        }
        c.restore();
      }
      c.font='bold 28px Arial'; c.fillStyle='#d7e4e3'; c.fillText(title,0,110);
    });
    const needle = new T.Group();
    dial.add(needle);
    block(needle,red,-0.004,0.023,0,0.003,0.069,0.0025);
    mount(dial,new T.CylinderGeometry(0.008,0.008,0.008,24).rotateZ(PI/2),trim,-0.006);
    return value => { needle.rotation.x = (clamp(value/max,0,1)-0.5)*4.55; };
  }
  const rpm = dial(-0.094,8,1,'×1000'), speed = dial(0.094,180,20,'km/h');
  const led = new T.MeshBasicMaterial({color:0xff5420});
  block(cluster,led,-0.035,0.036,0,0.004,0.009,0.016);
  return (car, revs) => {
    led.color.set(car.braking ? 0xff3728 : 0x57ecbd);
    speed(car.speed*3.6);
    rpm(revs/1000);
  };
}

function steering(root,trim,black,red) {
  const column = new T.Group(), rim = new T.Group();
  root.add(column); column.add(rim);
  column.position.set(0.129,1.126,-0.33);
  column.rotation.z = -0.265;
  mount(rim,new T.TorusGeometry(0.18,0.016,16,80).rotateY(PI/2),black);
  mount(rim,new T.TorusGeometry(0.166,0.0013,6,80).rotateY(PI/2),trim);
  block(rim,red,0,0.18,0,0.034,0.034,0.014);
  for (const a of [PI*0.55,-PI*0.55,PI]) {
    const spoke = new T.Group();
    rim.add(spoke); spoke.rotation.x=a;
    block(spoke,trim,0,0.1,0,0.019,0.151,0.038,0.008);
    block(spoke,black,-0.006,0.097,0,0.012,0.141,0.025);
  }
  block(rim,black,-0.019,0,0,0.046,0.088,0.157,0.021);
  face(rim,-0.043,0,0,0.079,0.028,(c,h) => {
    c.fillStyle='#dfe4e3'; c.font='bold italic 105px Arial'; c.textAlign='center';
    c.fillText('N I V A',256,h*0.72);
  });
  const cloth=material(0x343d47), leather=material(0x201c1b), stitch=material(0xb56b39);
  const hands=[-1,1].map(side=>{
    const grip=new T.Group();
    rim.add(grip);
    grip.position.set(-0.009,0.048,side*0.173);
    grip.rotation.x=-side*0.28;
    block(grip,leather,-0.016,0,0.009*side,0.065,0.088,0.059,0.023);
    // Four fingers wrap over the outer rim. The thumb hooks the inside.
    for(let j=0;j<4;j++) {
      const y=0.031-j*0.021;
      block(grip,black,0.002,y,side*0.023,0.063-j*0.002,0.0198,0.029,0.009);
      block(grip,leather,0.023,y,side*0.004,0.024,0.019,0.044,0.009);
    }
    block(grip,leather,-0.018,0.026,-0.019*side,0.034,0.063,0.031,0.014).rotation.x=side*0.33;
    block(grip,cloth,-0.049,0.005,0.01*side,0.009,0.046,0.042);
    block(grip,stitch,-0.055,0.012,0.01*side,0.003,0.004,0.035);
    // Stitching and reinforced knuckles on the outside of each glove.
    for (let j=0; j<4; j++) {
      block(grip,cloth,-.043,.03-j*.019,side*.027,.012,.014,.019,.005);
    }
    const sleeve = new T.Group();
    root.add(sleeve);
    mount(sleeve,new T.CylinderGeometry(0.037,0.072,1,18),cloth);
    for(const [y,r,m] of [[0.36,0.045,black],[0.30,0.048,stitch],[0.22,0.051,cloth],[-0.08,0.062,cloth]]) {
      mount(sleeve,new T.CylinderGeometry(r,r+0.003,m===stitch?0.014:0.106,18),m,0,y);
    }
    const elbow = V(-0.29,0.918,-0.33+side*0.245), wrist=V(), up=V(0,1,0);
    return () => {
      // Both wrist anchors follow the rim while elbows stay near the seat.
      wrist.set(-0.048,-0.031,side*0.008).applyMatrix4(grip.matrix).applyMatrix4(rim.matrix).applyMatrix4(column.matrix);
      sleeve.position.lerpVectors(wrist,elbow,0.5);
      sleeve.scale.y=wrist.distanceTo(elbow);
      sleeve.quaternion.setFromUnitVectors(up,wrist.sub(elbow).normalize());
    };
  });
  column.updateMatrix();
  for (const grip of rim.children) grip.updateMatrix();
  return steer => {
    rim.rotation.x = clamp(steer * 2.7,-1.17,1.17);
    rim.updateMatrix();
    hands.forEach(move=>move());
  };
}

// Wind-driven snow on the inside-view glass. Accumulation clears in the blade arcs.
function windshield(body, geometry, rubber) {
  const uniforms={ storm:{value:0}, phase:{value:0}, seconds:{value:0} };
  const film=mount(body,geometry,new T.ShaderMaterial({
    transparent:true,side:T.DoubleSide,depthWrite:false,uniforms,
    vertexShader:`varying vec2 pane;
      void main(){
        pane=vec2(position.z,(position.y-1.225)*1.46);
        gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);
      }`,
    fragmentShader:`varying vec2 pane;
      uniform float seconds, storm, phase;
      ${GLSL_NOISE}
      void main(){
        vec2 p=pane;
        float sweep=0.;
        for(int j=0;j<2;j++){
          vec2 q=p-vec2(float(j)*0.537-0.48,0.);
          float a=atan(q.y,q.x);
          float ratio=clamp((a-.1)/1.72,0.,1.);
          float pass=acos(1.-ratio*2.)/6.283;
          float age=min(fract(phase-pass),fract(phase+pass));
          sweep=max(sweep,(1.-smoothstep(.37,.43,length(q))) * (1.-smoothstep(1.75,1.83,a)) * exp(-age*2.2));
        }
        float edge=max(abs(p.x)*1.66,abs(p.y-.255)*3.8);
        float ice=smoothstep(.58,1.22,edge+.42*sc_fbm(p*22.)-.13);
        vec2 cells=p*vec2(95.,108.);
        float t=seconds*1.6+sc_hash(floor(cells))*14.;
        float dotMask=1.-smoothstep(.07,.48,length(fract(cells)-.5));
        float specks=dotMask*step(.8,sc_hash(floor(cells)+floor(t)))*(1.-fract(t));
        float alpha=(ice*.78+specks*.84+.03)*(1.-sweep);
        gl_FragColor=vec4(.73,.84,.95,storm*alpha);
      }`
  }));
  film.renderOrder=11;
  const blades=[-0.48,0.057].map(z=>{
    const pivot=new T.Group();
    pivot.position.set(0.596,1.223,z);
    pivot.rotation.z=0.831;
    const arm=new T.Group();
    pivot.add(arm); body.add(pivot);
    block(arm,rubber,0,0,0.235,0.011,0.013,0.363);
    block(arm,rubber,0.011,0,0.113,0.012,0.011,0.236);
    return arm;
  });
  let phase=0;
  return (dt,storm,time,inside)=>{
    if (storm>0.08) phase=(phase+dt*0.84)%1;
    else phase=0;
    uniforms.phase.value=phase; uniforms.storm.value=storm; uniforms.seconds.value=time;
    film.visible=inside && storm>0.001;
    for(const blade of blades) blade.rotation.x=-0.10-0.86*(1-Math.cos(phase*2*PI));
  };
}

export function buildCockpit(body,materials,pane){
  const root=new T.Group();
  body.add(root);
  const black=material(0x191c20), trim=material(0x707882,0.36,0.63);
  const red=new T.MeshBasicMaterial({color:0xff5828});
  const turn=steering(root,trim,black,red);
  const dials=instruments(root,trim,black,red);
  const wipe=windshield(body,pane,materials.rubber);
  turn(0);
  dials({speed:0,braking:false},900);
  wipe(0,0,0,false);
  // Center vents, hazard switch, analog heater controls and passenger grab handle.
  for (const z of [-0.022,0.112]){
    block(root,black,0.309,1.131,z,0.035,0.091,0.128);
    for(let i=0;i<6;i++) block(root,trim,0.288,1.101+i*0.012,z,0.009,0.004,0.113);
  }
  for(let i=0;i<5;i++) block(root,i===2?red:black,0.301,1.049,-0.056+0.051*i,0.034,0.041,0.038);
  block(root,trim,0.293,1.113,0.395,0.028,0.024,0.318);
  block(root,black,0.307,0.979,0.044,0.041,0.081,0.262);
  face(root,0.284,0.979,0.047,0.175,0.046,(c,h)=>{
    c.fillStyle='#1b302d'; c.fillRect(0,0,512,h);
    c.fillStyle='#9ffbd4'; c.font='bold 68px monospace'; c.fillText('FM  104.5',46,h*.68);
  });
  for(const z of [-0.061,0.15]) mount(root,new T.CylinderGeometry(0.018,0.018,0.032,24).rotateZ(PI/2),trim,0.278,0.979,z);
  block(root,trim,0.265,1.05,-0.541,0.027,0.023,0.18);
  block(root,black,0.265,1.05,-0.613,0.037,0.035,0.068);
  return (car,revs,dt,storm,time,inside)=>{
    root.visible=inside;
    materials.glass.opacity=inside?0.055:0.66;
    wipe(dt,storm,time,inside);
    if(inside){turn(car.steer);dials(car,revs);}
  };
}
