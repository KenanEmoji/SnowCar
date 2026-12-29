import * as T from 'three';
import { rng, lerp } from './noise.js';
import { DAY } from './sky.js';

// A world-space, camera-centered volume. Each quad spans the projected path
// of the snowflake during a short exposure, including the velocity of the car.
export function buildStorm(scene) {
  const count = 19700, random = rng(2105);
  const geo = new T.InstancedBufferGeometry();
  geo.setAttribute('position',new T.Float32BufferAttribute([-1,-1,0, 1,-1,0, -1,1,0, 1,1,0],3));
  geo.setIndex([0,1,2,2,1,3]);
  geo.setAttribute('seed',new T.InstancedBufferAttribute(Float32Array.from({length:count*4},random),4));
  geo.instanceCount = count;
  const uniforms = { clock:{value:0}, velocity:{value:new T.Vector3()}, amount:{value:0}, eye:{value:0}, day:DAY };
  const snow = new T.Mesh(geo,new T.ShaderMaterial({
    uniforms, transparent:true, depthWrite:false, side:T.DoubleSide, forceSinglePass:true,
    vertexShader:`attribute vec4 seed;
      uniform float clock, amount, eye;
      uniform vec3 velocity;
      varying vec2 uvFlake;
      varying float alpha;
      void main(){
        vec3 box=vec3(40.,18.,40.);
        float gust=sin(clock*1.8+seed.x*4.);
        vec3 wind=vec3(10.+seed.y*5.,-2.-seed.x*4.,3.+2.*seed.w);
        vec3 p=seed.xyz*box + wind*clock + vec3(1.8*gust,0.45*cos(clock*2.+seed.z*40.),gust);
        p=mod(p-cameraPosition+box*.5,box)-box*.5;
        vec3 center=mat3(viewMatrix)*p;
        vec3 path=mat3(viewMatrix)*(wind-velocity);
        vec2 motion=path.xy-path.z*center.xy/min(-.2,center.z);
        vec2 dir=normalize(motion+vec2(.001));
        float dist=length(p);
        float size=.006+.023*seed.w*seed.w+.0009*dist;
        center.xy+=dir*position.y*(size+min(.24,length(motion)*.004))+
                   vec2(-dir.y,dir.x)*position.x*size;
        alpha=amount*(1.-smoothstep(10.,20.,dist))*smoothstep(.22+eye,.9+eye,dist);
        uvFlake=position.xy;
        gl_Position=projectionMatrix*vec4(center,1.);
      }`,
    fragmentShader:`varying vec2 uvFlake; varying float alpha; uniform float day;
      void main(){
        gl_FragColor=vec4(vec3(1.24,1.38,1.55)*max(day,.13),alpha*(1.-smoothstep(.0,1.,dot(uvFlake,uvFlake)))*.8);
      }`
  }));
  snow.frustumCulled=false;
  snow.renderOrder=10;
  scene.add(snow);
  const color = new T.Color(0.45,0.56,0.7), night = new T.Color(0.034,0.043,0.062);
  let power=0;
  return (dt,clock,target,sky,car,inside,flight,open=0)=>{
    power = lerp(power,target,1-Math.exp(-dt*2.2));
    const strength = power*(1-flight);
    const gusts = 0.92 + 0.08*Math.sin(clock*1.8) + 0.065*Math.cos(clock*0.62);
    uniforms.amount.value = Math.min(1,strength*gusts);
    uniforms.eye.value = inside ? 0.9 - 0.62*open : 0; // flakes blow in through an open window
    uniforms.velocity.value.set(car.vx,car.vy,car.vz);
    uniforms.clock.value = clock;
    snow.visible = strength > 0.005;
    // at night the fog colour already holds the scene; by day the storm fades the sunset out of it
    const dark = sky.night;
    if (dark < 0.5) scene.fog.near *= 1-strength;
    scene.fog.far = lerp(scene.fog.far * Math.exp(-strength*2.32*gusts),9800,flight);
    if (dark < 0.5) scene.fog.color.setRGB(.7,.73,.76).lerp(color,strength);
    else scene.fog.color.lerp(night,strength);
    sky.sun.intensity *= 1-strength*0.89;
    sky.dome.material.uniforms.uStorm.value = strength;
    scene.environmentIntensity *= 1-strength*0.37;
    return strength;
  };
}
