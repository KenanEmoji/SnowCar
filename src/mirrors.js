import * as T from 'three';

// One rear-facing render feeds all three mirrors. Side panes crop the outer
// fields of view. Keep this cheaper than a second full-resolution render.
export function createMirrors(niva) {
  const target=new T.WebGLRenderTarget(512,128,{type:T.HalfFloatType});
  const rear=new T.PerspectiveCamera(30,4,0.15,1200);
  const panes=new T.Group();
  niva.body.add(panes);
  function mirror(x,y,z,w,h,angle,offset,width) {
    const geometry=new T.PlaneGeometry(w,h).rotateY(-Math.PI/2);
    const uv=geometry.attributes.uv;
    for(let i=0;i<uv.count;i++) uv.setX(i,1-offset-uv.getX(i)*width);
    const pane=new T.Mesh(geometry,new T.MeshBasicMaterial({map:target.texture,color:0xb5c3d4,fog:false}));
    pane.position.set(x,y,z);
    pane.rotation.y=angle;
    panes.add(pane);
  }
  mirror(0.148,1.52,0,0.184,0.043,0,0.146,0.708);
  for(const side of [-1,1]) mirror(0.285,1.238,side*0.90,0.157,0.107,0.12*side,side<0?0:0.64,0.36);
  let last=-1;
  const look=new T.Vector3();
  return (renderer,scene,inside,clock)=>{
    panes.visible=inside;
    if(!inside) { last=-1; return; }
    if(clock>=last && clock-last<0.05) return;
    last=clock;
    const frame=niva.body.matrixWorld;
    rear.position.set(-1.85,1.47,0).applyMatrix4(frame);
    rear.up.set(0,1,0).transformDirection(frame);
    rear.lookAt(look.set(-14,0.34,0).applyMatrix4(frame));
    const prev=renderer.getRenderTarget(), shadow=renderer.shadowMap.autoUpdate;
    niva.group.visible=false;
    renderer.shadowMap.autoUpdate=false;
    renderer.setRenderTarget(target);
    renderer.clear();
    renderer.render(scene,rear);
    renderer.setRenderTarget(prev);
    renderer.shadowMap.autoUpdate=shadow;
    niva.group.visible=true;
  };
}
