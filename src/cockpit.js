// What the driver sees: cabin, hands, instruments and the windshield with its wipers.
import * as T from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { buildCabin, shapeGeometry } from './cabin.js';
import { cabinU } from './cabin-material.js';
import { Driver } from './driver.js';
import { clamp, GLSL_NOISE } from './noise.js';
import { SUN } from './sky.js';

const PI = Math.PI;
/** Driver's eye in body space. The mirrors are aimed at it. */
export const EYE = new T.Vector3(-0.35, 1.402, -0.33);

function mount(parent, geo, mat, x = 0, y = 0, z = 0) {
  const part = new T.Mesh(geo, mat);
  part.position.set(x,y,z);
  parent.add(part);
  return part;
}
function block(parent, mat, x,y,z, l,h,w, bevel = 0.004) {
  return mount(parent, new RoundedBoxGeometry(l,h,w,2,bevel), mat,x,y,z);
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

export function buildCockpit(body, materials, pane, shapes, emblem) {
  const cabin = buildCabin(body, shapes, emblem), driver = new Driver(body, cabin, shapeGeometry(shapes.hand));
  const wipe = windshield(body, pane, materials.rubber), inv = new T.Matrix4();
  let wheel = 0, speed = 0, accel = 0;
  wipe(0, 0, 0, false);
  return {
    /** The cabin fills most of the view: drawn first, it hides the world behind it for free. */
    drawFirst() { for (const g of [cabin.root, driver.group]) g.traverse((o) => { if (o.isMesh && !o.material.transparent) o.renderOrder = -5; }); },
    root: cabin.root, charm: cabin.charm, materials: cabin.M,
    get lean() { return accel; },
    update(car, dt, { snow, time, inside, lights, handbrake, look = 0, night = 0, windows = [0, 0], armOut = false }) {
      cabinU.uCabNight.value = Math.max(night, snow * 0.45);
      body.updateMatrixWorld();
      cabinU.uBodyM.value.copy(body.matrixWorld); inv.copy(body.matrixWorld).invert(); cabinU.uBodyInv.value.copy(inv);
      cabinU.uSunB.value.copy(SUN).transformDirection(inv);
      driver.group.visible = inside;
      materials.glass.opacity = inside ? 0.05 : 0.66; materials.doorGlass.opacity = inside ? 0.1 : 0.66;
      wipe(dt, snow, time, inside);
      if (dt > 0) { const v = car.forwardSpeed; accel += (clamp((v - speed) / dt, -14, 14) - accel) * Math.min(1, dt * 7); speed = v; }
      wheel += (clamp(car.steer * 3.1, -1.5, 1.5) - wheel) * Math.min(1, dt * 14 + (dt === 0 ? 1 : 0));
      const st = { wheel, lights, handbrake, look, accel, armOut: armOut && windows[0] > 0.8, storm: snow > 0.08 };
      cabin.update(dt, car, st, time);
      if (inside) driver.update(dt, car, st);
    },
  };
}
