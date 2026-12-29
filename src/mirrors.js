// True mirrors: each pane is rendered from the driver's reflected eye, so it shows exactly what a real one would.
import * as THREE from 'three';
import { fx } from './fx.js';
import { SIDE_MIRROR } from './cabin-shapes.js';
import { box, cyl, Kit } from './parts.js';

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);

/** Flat pane with rounded corners, uv 0..1, facing +z. */
function pane(w, h, r, bulge = 0) {
  const s = new THREE.Shape(), a = w / 2, b = h / 2;
  s.moveTo(-a + r, -b); s.lineTo(a - r, -b); s.quadraticCurveTo(a, -b, a, -b + r); s.lineTo(a - bulge, b - r); s.quadraticCurveTo(a - bulge, b, a - bulge - r, b);
  s.lineTo(-a + bulge + r, b); s.quadraticCurveTo(-a + bulge, b, -a + bulge, b - r); s.lineTo(-a, -b + r); s.quadraticCurveTo(-a, -b, -a + r, -b);
  const g = new THREE.ShapeGeometry(s, 10), p = g.attributes.position, uv = g.attributes.uv;
  for (let i = 0; i < p.count; i++) uv.setXY(i, 0.5 - p.getX(i) / w, p.getY(i) / h + 0.5); // seen from behind the glass, so left and right swap
  return { g, s };
}

export function createMirrors(niva, eyeLocal) {
  const mats = niva.cockpit.materials, list = [];
  const add = ({ centre, target, w, h, r, curve, px, bulge = 0, parent }) => {
    const rt = new THREE.WebGLRenderTarget(px, Math.round((px * h) / w), { type: THREE.HalfFloatType, samples: 4 });
    const mat = new THREE.MeshBasicMaterial({ map: rt.texture, fog: false, color: 0xdfe5ea });
    mat.onBeforeCompile = (s) => { // darker, slightly blue towards the bevelled edge
      s.fragmentShader = s.fragmentShader.replace('#include <map_fragment>', '#include <map_fragment>\nvec2 e = abs(vMapUv - 0.5) * 2.0; float rim = max(e.x, e.y); diffuseColor.rgb *= mix(vec3(1.0), vec3(0.62, 0.70, 0.78), smoothstep(0.93, 1.0, rim));');
    };
    const shape = pane(w, h, r, bulge), mesh = new THREE.Mesh(shape.g, mat);
    // the pane normal halves the angle between the eye and what it should show
    const n = eyeLocal.clone().sub(centre).normalize().add(target.clone().sub(centre).normalize()).normalize();
    mesh.position.copy(centre); mesh.quaternion.setFromRotationMatrix(new THREE.Matrix4().lookAt(n, V(), V(0, 1, 0)));
    parent.add(mesh);
    list.push({ mesh, rt, w, h, curve, shape: shape.s, cam: new THREE.PerspectiveCamera(), sphere: new THREE.Sphere(V(), w) });
    return mesh;
  };

  // interior mirror: rounded housing on a stalk from the header
  const inside = add({ centre: V(0.095, 1.508, 0.0), target: V(-6, 1.3, 0.0), w: 0.236, h: 0.062, r: 0.019, curve: 0.8, px: 768, bulge: 0.006, parent: niva.cockpit.root });
  {
    const k = new Kit({ ao: true }), g = new THREE.Group(); g.position.copy(inside.position); g.quaternion.copy(inside.quaternion);
    const grown = pane(0.249, 0.075, 0.026, 0.006).s;
    k.add(mats.hard, new THREE.ExtrudeGeometry(grown, { depth: 0.013, bevelEnabled: true, bevelSize: 0.0035, bevelThickness: 0.0035, bevelSegments: 4, curveSegments: 14 }), 0, 0, -0.0175);
    k.add(mats.hard, box(0.05, 0.034, 0.02, 0.009, 3), 0, 0.004, -0.024); k.add(mats.rubber, box(0.03, 0.008, 0.012, 0.003), 0, -0.043, -0.008);
    k.build(g, false); niva.cockpit.root.add(g);
    const stalk = new Kit({ ao: true }); stalk.add(mats.hard, cyl(0.0065, 0.1, 16), 0.114, 1.553, 0, 0, 0, 0.12); stalk.add(mats.hard, box(0.05, 0.014, 0.045, 0.006, 3), 0.11, 1.602, 0, 0, 0, -0.42); stalk.build(niva.cockpit.root, false);
    niva.cockpit.charm.position.copy(inside.position).add(V(0.006, -0.036, 0));
  }
  // door mirrors: convex glass, so the virtual eye sits closer and the view widens
  for (const s of [-1, 1]) {
    const m = add({ centre: V(SIDE_MIRROR.x + 0.008, SIDE_MIRROR.y, s * SIDE_MIRROR.z), target: V(-9, 1.12, s * 2.1), w: SIDE_MIRROR.w, h: SIDE_MIRROR.h, r: 0.032, curve: 0.5, px: 448, parent: niva.body });
    // keep the glass inside its fixed pocket: only part of the aim is a visible tilt
    list.at(-1).aim = m.quaternion.clone();
    m.quaternion.slerp(new THREE.Quaternion().setFromAxisAngle(V(0, 1, 0), -Math.PI / 2), 0.78);
  }

  const eye = V(), c = V(), n = V(), r = V(), u = V(), q = new THREE.Quaternion(), rot = new THREE.Quaternion(), view = new THREE.Matrix4(), frustum = new THREE.Frustum(), pv = new THREE.Matrix4();
  let turn = 0, wait = 0;
  return {
    /** Refreshes one visible pane per call. `eyeWorld` is null outside the cabin. */
    update(renderer, scene, camera, seated) {
      frustum.setFromProjectionMatrix(pv.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse.copy(camera.matrixWorld).invert()));
      if (++wait % (seated ? 2 : 6)) return; // a whole extra scene: every other frame inside, rarely from outside
      const near = camera.position.distanceTo(niva.group.position) < 9;
      const visible = list.filter((m, i) => { m.mesh.getWorldPosition(m.sphere.center); return (seated || (i > 0 && near)) && frustum.intersectsSphere(m.sphere); });
      if (!visible.length) return;
      const m = visible[turn++ % visible.length];
      if (seated) eye.copy(eyeLocal).applyMatrix4(niva.body.matrixWorld); else eye.copy(camera.position);
      m.mesh.updateWorldMatrix(true, false); m.mesh.getWorldPosition(c);
      if (m.aim) { niva.body.getWorldQuaternion(rot); q.multiplyQuaternions(rot, m.aim); } else m.mesh.getWorldQuaternion(q);
      n.set(0, 0, 1).applyQuaternion(q); r.set(1, 0, 0).applyQuaternion(q); u.set(0, 1, 0).applyQuaternion(q);
      eye.sub(c).multiplyScalar(m.curve); if (eye.dot(n) < 0.05) return;
      eye.addScaledVector(n, -2 * eye.dot(n)); // reflected eye, relative to the pane
      const d = -eye.dot(n), x = -eye.dot(r), y = -eye.dot(u), k = m.cam;
      k.position.copy(eye).add(c);
      // camera looks out through the pane; its right hand is the pane's -x
      k.quaternion.setFromRotationMatrix(view.makeBasis(r.clone().negate(), u, n.clone().negate())); k.updateMatrixWorld(true);
      const z = d * 1.02;
      k.projectionMatrix.makePerspective((-x - m.w / 2) * 1.02, (-x + m.w / 2) * 1.02, (y + m.h / 2) * 1.02, (y - m.h / 2) * 1.02, z, 1600);
      k.projectionMatrixInverse.copy(k.projectionMatrix).invert();
      const old = renderer.getRenderTarget(), auto = renderer.shadowMap.autoUpdate, lake = fx.reflect.value, panes = list.map((l) => l.mesh.visible);
      fx.reflect.value = 0; renderer.shadowMap.autoUpdate = false; for (const l of list) l.mesh.visible = false; niva.housings.visible = false;
      renderer.setRenderTarget(m.rt); renderer.clear(); renderer.render(scene, k); renderer.setRenderTarget(old);
      fx.reflect.value = lake; renderer.shadowMap.autoUpdate = auto; niva.housings.visible = true; list.forEach((l, i) => { l.mesh.visible = panes[i]; });
    },
  };
}
