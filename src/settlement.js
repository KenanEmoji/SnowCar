import * as T from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { ground, VILLAGE } from './world.js';
import { rng } from './noise.js';
import { DAY } from './sky.js';

// Furniture beside the valley tracks. All static geometry is batched by surface.
export function buildSettlement(scene) {
  const obstacles=[], timber=[], snow=[], iron=[], lamps=[], wires=[];
  const rand=rng(507);
  function post(x,z) {
    const y=ground(x,z).y;
    timber.push(new T.CylinderGeometry(.096,.148,6.85,9).translate(x,y+3.25,z));
    timber.push(new T.BoxGeometry(2.2,.11,.12).translate(x,y+6.05,z));
    snow.push(new T.BoxGeometry(2.18,.057,.12).translate(x,y+6.13,z));
    for(const dx of [-.87,.87]) iron.push(new T.CylinderGeometry(.062,.062,.31,8).translate(x+dx,y+6.25,z));
    iron.push(new T.BoxGeometry(1.35,.056,.06).translate(x+.6,y+4.97,z));
    iron.push(new T.ConeGeometry(.32,.16,16).translate(x+1.24,y+4.89,z));
    lamps.push(new T.SphereGeometry(.14,12,7).translate(x+1.24,y+4.78,z));
    obstacles.push({x,z,r:.14});
    return new T.Vector3(x,y+6.38,z);
  }
  const poles = [[127,218],[118,193],[119,165],[114,140],[91,124],[67,113],[42,105],[18,103],[-8,95],[-33,91]].map(([x,z])=>post(x,z));
  for(let i=1;i<poles.length;i++) {
    for (const dx of [-.87,.87]) {
      const previous=poles[i-1].clone(),next=poles[i].clone();
      previous.x+=dx;next.x+=dx;
      const mid=previous.clone().lerp(next,.5);
      mid.y-=2.1;
      wires.push(new T.TubeGeometry(new T.QuadraticBezierCurve3(previous,mid,next),14,.016,4));
    }
  }

  // Fences on the uphill side of the cottages. Sample ground at both ends.
  for(const [x,z,a] of VILLAGE) {
    let prev;
    for(let i=-3;i<=3;i++){
      const px=x+i*1.63*Math.cos(a)+4.7*Math.sin(a), pz=z-i*1.63*Math.sin(a)+4.7*Math.cos(a);
      const y=ground(px,pz).y;
      const top=new T.Vector3(px,y+1.05,pz);
      timber.push(new T.BoxGeometry(.14,1.3,.14).translate(px,y+.4,pz));
      snow.push(new T.BoxGeometry(.175,.083,.175).translate(px,y+1.08,pz));
      obstacles.push({x:px,z:pz,r:.15});
      if(prev) {
        const mid=prev.clone().lerp(top,.5);
        const dir=top.clone().sub(prev);
        const q=new T.Quaternion().setFromUnitVectors(new T.Vector3(1,0,0),dir.clone().normalize());
        for (const offset of [-.18,-.57]) {
          timber.push(new T.BoxGeometry(dir.length(),.15,.071).applyQuaternion(q).translate(mid.x,mid.y+offset,mid.z));
          snow.push(new T.BoxGeometry(dir.length(),.05,.094).applyQuaternion(q).translate(mid.x,mid.y+offset+.09,mid.z));
        }
      }
      prev=top;
    }
  }
  for(const [parts,color,glow] of [[timber,0x553c30],[iron,0x2c3036],[wires,0x121921],[snow,0xe2edf6],[lamps,0xffb15a,4]]) {
    const mat=new T.MeshStandardMaterial({color,roughness:0.89});
    if(glow) {mat.emissive.set(color);mat.emissiveIntensity=glow;}
    const batch=new T.Mesh(mergeGeometries(parts),mat);
    batch.castShadow=batch.receiveShadow=true;
    scene.add(batch);
  }

  // Thin drifting chimney plumes using one point cloud for the whole valley.
  const origins=[], phase=[];
  for (const [x,z,a] of VILLAGE) for(let i=0;i<20;i++) {
    origins.push(x+2*Math.cos(a)-.7*Math.sin(a),ground(x,z).y+5.61,z-2*Math.sin(a)-.7*Math.cos(a));
    phase.push(i/20,rand());
  }
  const geometry=new T.BufferGeometry();
  geometry.setAttribute('position',new T.Float32BufferAttribute(origins,3));
  geometry.setAttribute('phase',new T.Float32BufferAttribute(phase,2));
  const uniforms={clock:{value:0},wind:{value:0},height:{value:0},day:DAY};
  const plume=new T.Points(geometry,new T.ShaderMaterial({
    transparent:true,depthWrite:false,uniforms,
    vertexShader:`attribute vec2 phase; uniform float clock,wind,height; varying float alpha;
      void main(){
        float t=fract(phase.x+clock*.16);
        vec3 p=position+vec3(t*t*(4.+wind*13.)+t*sin(phase.y*73.+clock),t*(8.-4.*wind),t*(1.+sin(phase.y*34.)));
        vec4 center=modelViewMatrix*vec4(p,1.);
        alpha=.22*(1.-t)*smoothstep(0.,.08,t)*(1.-smoothstep(45.,164.,-center.z));
        gl_Position=projectionMatrix*center;
        gl_PointSize=clamp((.8+t*4.)*height/max(1.,-center.z),1.,210.);
      }`,
    fragmentShader:`varying float alpha; uniform float day;
      void main(){
        float d=length(gl_PointCoord-.5);
        gl_FragColor=vec4(vec3(.54,.57,.61)*max(day,.09),alpha*(1.-smoothstep(.0,.5,d)));
      }`
  }));
  scene.add(plume);
  return { obstacles, update(t,wind,height) {
    uniforms.clock.value=t;uniforms.wind.value=wind;uniforms.height.value=height;
  }};
}
