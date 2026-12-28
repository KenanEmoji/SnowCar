import * as T from 'three';
import { clamp, lerp, smoothstep } from './noise.js';
import { ground, track, WORLD_SIZE, TRAILS, VILLAGE } from './world.js';

const top = new T.Quaternion().setFromAxisAngle(new T.Vector3(1,0,0),-Math.PI/2);
const temp = new T.Vector3();
const bound = WORLD_SIZE/2-30;
const xy = (v,n) => (v/WORLD_SIZE+0.5)*n;

function drawBase(terrain,trees) {
  const canvas = document.createElement('canvas'), g = canvas.getContext('2d');
  const n = canvas.width = canvas.height = Math.sqrt(terrain.length);
  const pixels = g.createImageData(n,n);
  for(let i=0;i<n;i++) for(let j=0;j<n;j++) {
    const y=terrain[i*n+j], slope=terrain[Math.min(n-1,i+1)*n+j]-y;
    const light = clamp(0.7+0.004*y+slope*0.09,0.25,1.45);
    pixels.data.set(y<0 ? [63,158,191,255] : [65*light,88*light,104*light,255],(j*n+i)*4);
  }
  g.putImageData(pixels,0,0);
  g.fillStyle='#091f2a99';
  for(const tree of trees) g.fillRect(xy(tree.x,n)-1,xy(tree.z,n)-1,2,2);
  g.fillStyle='#ffc083';
  for(const [x,z] of VILLAGE) g.fillRect(xy(x,n)-1,xy(z,n)-1,3,3);
  g.strokeStyle='#98afb9';
  g.lineWidth=1.4;
  for(const path of TRAILS) {
    g.beginPath();
    const line=new T.CatmullRomCurve3(path.map(([x,z])=>new T.Vector3(x,0,z)));
    for (const p of line.getPoints(80)) g.lineTo(xy(p.x,n),xy(p.z,n));
    g.stroke();
  }
  g.strokeStyle='#e8f4fa';
  g.lineWidth=2.7;
  g.beginPath();
  for(let i=0;i<track.count;i+=3) g.lineTo(xy(track.x[i],n),xy(track.z[i],n));
  g.closePath(); g.stroke();
  return canvas;
}

function arrow(g,x,y,heading,size) {
  g.save(); g.translate(x,y); g.rotate(heading);
  g.shadowColor='#0a1c2a'; g.shadowBlur=6;
  g.fillStyle='#ff632a'; g.strokeStyle='white'; g.lineWidth=2.5;
  g.beginPath(); g.moveTo(size,0);g.lineTo(-size*.7,size*.65);g.lineTo(-size*.4,0);
  g.lineTo(-size*.7,-size*.65);g.closePath();g.fill();g.stroke();
  g.restore();
}

export class Navigation {
  constructor(camera,terrain,trees) {
    this.camera=camera;
    this.map=document.getElementById('atlas');
    this.radar=document.getElementById('radar').getContext('2d');
    this.route=document.getElementById('route');
    this.base=drawBase(terrain,trees);
    this.open=false;
    this.t=0;
    this.labels=[['Böyük göl',35,-200],['Dağ keçidi',-410,-375],['Ralli',-260,300],['Qar kəndi',147,182],['Şamlıq',387,91]];
    this.zoom=1;
    this.center=new T.Vector3();
    this.map.onwheel=e=>{
      e.preventDefault();
      this.changeZoom(Math.exp(-e.deltaY*0.0018),e.clientX,e.clientY);
    };
    document.getElementById('plus').onclick=()=>this.changeZoom(1.55);
    document.getElementById('minus').onclick=()=>this.changeZoom(1/1.55);
    let drag=null;
    this.map.onpointerdown=e=>{
      if (this.t!==1 || drag) return;
      this.map.setPointerCapture(e.pointerId);
      drag={id:e.pointerId,x:e.clientX,y:e.clientY,start:this.center.clone(),moved:false};
    };
    this.map.onpointermove=e=>{
      if (!drag || drag.id!==e.pointerId) return;
      const dx=drag.x-e.clientX, dy=drag.y-e.clientY;
      if (!drag.moved && Math.hypot(dx,dy)<5) return;
      drag.moved=true;
      const scale=2*this.camera.position.y/innerHeight;
      this.center.set(drag.start.x+dx*scale,0,drag.start.z+dy*scale);
      this.constrain();
    };
    this.map.onpointerup=e=>{
      if(drag?.id===e.pointerId && !drag.moved) this.pin(e.clientX,e.clientY);
    };
    this.map.onlostpointercapture=()=>{drag=null;};
    document.getElementById('remove').onclick=()=>this.clear();
  }
  constrain() {
    const limit=bound*(1-1/this.zoom);
    this.center.clampScalar(-limit,limit);
  }
  changeZoom(factor,x=innerWidth/2,y=innerHeight/2) {
    if(this.t!==1) return;
    const old=this.zoom;
    this.zoom=clamp(old*factor,1,4.6);
    const scale=2*this.camera.position.y/innerHeight*(1-old/this.zoom);
    this.center.x+=(x-innerWidth/2)*scale;
    this.center.z+=(y-innerHeight/2)*scale;
    this.constrain();
  }
  clear() {
    this.waypoint=null;
    this.route.hidden=true;
    document.getElementById('remove').hidden=true;
  }
  pin(x,y) {
    if(this.t<1) return;
    const {camera}=this;
    const ray=temp.set(x/innerWidth*2-1,1-y/innerHeight*2,0).unproject(camera).sub(camera.position).normalize();
    // Intersect the same height field used by the wheels, including ice.
    let h=0,wx,wz;
    for(let i=0;i<5;i++){
      wx=camera.position.x+(h-camera.position.y)*ray.x/ray.y;
      wz=camera.position.z+(h-camera.position.y)*ray.z/ray.y;
      h=ground(wx,wz).y;
    }
    if(Math.max(Math.abs(wx),Math.abs(wz))>bound) return;
    this.waypoint={x:wx,z:wz,y:h};
    document.getElementById('remove').hidden=false;
  }
  toggle() {
    if(!this.busy) {
      this.zoom=1;
      this.center.set(0,0,0);
    }
    this.open=!this.open;
    document.body.dataset.map=String(this.open);
    document.getElementById('map').setAttribute('aria-expanded',this.open);
  }
  get busy(){return this.open || this.t>0;}
  fly(dt,car,reduced) {
    if(!this.busy) return 0;
    this.t = reduced ? Number(this.open) : clamp(this.t+(this.open?1:-1)*dt/1.48,0,1);
    const {camera,t} = this;
    const u=smoothstep(0,1,t), tilt=smoothstep(0,0.73,t);
    // Zoom exponentially so the first metres and the last kilometre both read clearly.
    const targetHeight=(WORLD_SIZE/2+148)/Math.min(camera.aspect,1)/this.zoom;
    const initial=Math.max(0.42,camera.position.distanceTo(temp.set(car.x,car.y+0.94,car.z)));
    const distance=(initial+9)*Math.pow((targetHeight+9)/(initial+9),u)-9;
    const focus=camera.getWorldDirection(temp).multiplyScalar(initial).add(camera.position);
    focus.lerp(new T.Vector3(car.x,car.y+0.94,car.z),smoothstep(0,0.35,t));
    focus.lerp(this.center,smoothstep(0.42,1,distance/targetHeight));
    camera.quaternion.slerp(top,tilt);
    camera.position.set(0,0,distance).applyQuaternion(camera.quaternion).add(focus);
    camera.position.y=Math.max(camera.position.y,car.y+0.55);
    camera.fov=lerp(camera.fov,90,u);
    camera.near=Math.max(camera.near,distance*0.008*u);
    camera.far=Math.max(5000,targetHeight+3000);
    camera.updateProjectionMatrix();
    camera.updateMatrixWorld();
    this.map.style.opacity=smoothstep(.84,1,t);
    if(t>.84) this.chart(car);
    return smoothstep(0.1,.82,t);
  }
  chart(car) {
    const canvas=this.map, g=canvas.getContext('2d'), camera=this.camera;
    const w=innerWidth,h=innerHeight,dpr=Math.min(2,devicePixelRatio);
    if(canvas.width!==Math.round(w*dpr)||canvas.height!==Math.round(h*dpr)){
      canvas.width=Math.round(w*dpr); canvas.height=Math.round(h*dpr);
    }
    g.setTransform(dpr,0,0,dpr,0,0);
    g.clearRect(0,0,w,h);
    const point=(x,z,y=0)=>{
      temp.set(x,y,z).project(camera);
      return [(temp.x+1)*w/2,(1-temp.y)*h/2];
    };
    const [cx,cy]=point(car.x,car.z,car.y);
    const left=point(-bound,0)[0], right=point(bound,0)[0];
    const wash=g.createRadialGradient(w/2,h/2,0,w/2,h/2,Math.max(w,h)*.68);
    wash.addColorStop(.28,'rgba(9,23,36,.35)');
    wash.addColorStop(.8,'rgba(9,23,36,.84)');
    g.fillStyle=wash;
    g.beginPath();g.rect(0,0,w,h);g.rect(left,point(0,-bound)[1],right-left,right-left);g.fill('evenodd');
    g.strokeStyle='#ffffff44';g.lineWidth=1;
    g.beginPath();
    for(let n=-600;n<=600;n+=200){
      g.moveTo(...point(n,-bound));g.lineTo(...point(n,bound));
      g.moveTo(...point(-bound,n));g.lineTo(...point(bound,n));
    }
    g.stroke();
    g.lineJoin='round';
    g.beginPath();
    for(let i=0;i<track.count;i+=4) g.lineTo(...point(track.x[i],track.z[i],Math.max(0,track.y[i])));
    g.closePath();g.strokeStyle='#19263698';g.lineWidth=4;g.stroke();
    g.strokeStyle='#ff9c51';g.lineWidth=2;g.stroke();
    g.font='600 '+clamp(Math.min(w,h)*0.023,12,19)+'px "Barlow Condensed",sans-serif';
    g.textAlign='center';g.textBaseline='middle';
    for(const [label,x,z] of this.labels) {
      const [px,py]=point(x,z);
      if(Math.hypot(px-cx,py-cy)<42 || Math.min(w,h)<480 && label!=='Böyük göl')continue;
      g.fillStyle='#0b1d2ad9';
      const width=g.measureText(label).width+18;
      g.fillRect(px-width/2,py-12,width,24);
      g.fillStyle='white';g.fillText(label,px,py);
    }
    if(this.waypoint){
      const {x,z,y}=this.waypoint, [px,py]=point(x,z,y);
      g.strokeStyle='#122431'; g.lineWidth=2;
      g.setLineDash([5,5]);g.beginPath();g.moveTo(cx,cy);g.lineTo(px,py);g.stroke();g.setLineDash([]);
      g.fillStyle='#46ebf1';g.beginPath();g.arc(px,py,7,0,Math.PI*2);g.fill();g.stroke();
      g.fillStyle='#122431';g.fillRect(px-32,py-36,64,22);
      g.fillStyle='#fff';g.fillText(Math.round(Math.hypot(x-car.x,z-car.z))+' m',px,py-25);
    }
    arrow(g,clamp(cx,20,w-20),clamp(cy,20,h-20),car.heading,15);
    const metres=this.zoom>2?50:200;
    const bar=(right-left)*metres/(2*bound);
    g.fillStyle='#fff'; g.fillRect(w-26-bar,h-26,bar,3); g.fillText(metres+' m',w-26-bar/2,h-42);
  }
  update(car) {
    const g=this.radar;
    g.setTransform(1,0,0,1,0,0);
    g.fillStyle='#0e1b29';g.fillRect(0,0,320,320);
    g.translate(160,160);
    const scale=0.72;
    g.scale(scale,scale);
    g.translate(-car.x,-car.z);
    g.drawImage(this.base,-WORLD_SIZE/2,-WORLD_SIZE/2,WORLD_SIZE,WORLD_SIZE);
    if(this.waypoint) {
      const dx=this.waypoint.x-car.x,dz=this.waypoint.z-car.z;
      const metres=Math.hypot(dx,dz), angle=Math.atan2(dz,dx);
      g.fillStyle='#46ebf1';g.beginPath();g.arc(car.x+Math.cos(angle)*Math.min(194,metres),car.z+Math.sin(angle)*Math.min(194,metres),12,0,Math.PI*2);g.fill();
      this.route.hidden=false;
      const distance=Math.round(metres)+' m';
      if(this.route.lastElementChild.textContent!==distance) this.route.lastElementChild.textContent=distance;
      this.route.firstElementChild.style.transform='rotate('+(angle-car.heading)+'rad)';
      if(metres<9) this.clear();
    }
    arrow(g,car.x,car.z,car.heading,30);
  }
}
