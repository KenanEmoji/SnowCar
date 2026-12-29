import assert from 'node:assert/strict';
import { test } from 'node:test';
import * as T from 'three';
import { Car } from '../src/physics.js';
import { ground, Obstacles, SPAWN, VILLAGE } from '../src/world.js';
import { HOUSES, houseObstacles } from '../src/houses.js';
import { buildSettlement } from '../src/settlement.js';
import { Navigation } from '../src/navigation.js';

test('fences, poles and village leave an open run to the ice', () => {
  for (const [x,z] of VILLAGE) assert.equal(ground(x,z).ice,false);
  const {obstacles} = buildSettlement(new T.Scene());
  const car = new Car(new Obstacles([...houseObstacles(),...obstacles]));
  car.place(SPAWN.x,SPAWN.z,SPAWN.heading);
  for(let i=0;i<1200;i++){
    car.step(1/120,{throttle:1, brake:0, steer:0, handbrake:false});
    assert.equal(car.hit,0);
  }
  assert.ok(car.z<0);
});

test('houses are varied, stand clear of the road and never float', () => {
  assert.ok(new Set(HOUSES.map(h=>h.type)).size>=6);
  assert.equal(new Set(HOUSES.map(h=>h.type+h.wall+h.roof)).size,HOUSES.length);
  for(const h of HOUSES) for(const x of [-h.L/2,h.L/2]) for(const z of [-h.D/2,h.D/2]) {
    const g=ground(...h.at(x,z));
    assert.ok(g.y<h.y && g.y>h.y-h.sink-.1, `${h.type} ${g.y} ${h.y} ${h.sink}`);
    assert.ok(g.q.dist>7, `${h.type} stands ${g.q.dist} m from the road`);
  }
});

test('map flight covers the driveable area in portrait and landscape, and returns to the original view', () => {
  const car={x:125,y:4,z:185};
  for (const aspect of [0.46,1.78,2.35]){
    const camera=new T.PerspectiveCamera(70,aspect,.15,5000);
    const nav=Object.assign(Object.create(Navigation.prototype),{
      camera,t:0,open:true,zoom:1,center:new T.Vector3(),map:{style:{}},chart(){}
    });
    function step(){
      camera.position.set(125,7,193);
      camera.lookAt(car.x,car.y,car.z);
      camera.fov=70;camera.near=.15;
      nav.fly(1/60,car,false);
      assert.ok(camera.position.toArray().every(Number.isFinite));
    }
    for(let i=0;i<90;i++) step();
    assert.equal(nav.t,1);
    for(const x of [-720,720]) for(const z of [-720,720]){
      const p=new T.Vector3(x,ground(x,z).y,z).project(camera);
      assert.ok(Math.abs(p.x)<1 && Math.abs(p.y)<1);
    }
    nav.open=false;
    for(let i=0;i<90;i++) step();
    assert.equal(nav.busy,false);
    assert.ok(camera.position.distanceTo(new T.Vector3(125,7,193)) < 1e-5);
    assert.equal(camera.fov,70);
  }
});
