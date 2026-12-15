// 3D views over the glTF files of the build. Loaded on first use.
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";

// The direction of the still pictures, so nothing jumps when the 3D view opens.
const FROM = new THREE.Vector3(-0.55, 0.48, 0.75).normalize();
const still = matchMedia("(prefers-reduced-motion: reduce)");
const load = (url) => new GLTFLoader().loadAsync(url).then((g) => g.scene);

function stage(host) {
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  const scene = new THREE.Scene();
  scene.add(new THREE.HemisphereLight(0xffffff, 0x8a8f99, 2.4));
  const sun = new THREE.DirectionalLight(0xffffff, 1.7);
  scene.add(sun);
  const camera = new THREE.PerspectiveCamera(26, 1, 0.001, 100);
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enablePan = false;
  controls.enableZoom = false;
  const after = [];
  const draw = () => {
    sun.position.copy(camera.position).add(new THREE.Vector3(0.5, 1, 0));
    renderer.render(scene, camera);
    for (const f of after) f();
  };
  const frame = (box, from = FROM) => {
    // Fit the eight corners of the box, so wide scenes fill a wide picture.
    const ball = box.getBoundingSphere(new THREE.Sphere());
    const right = new THREE.Vector3(0, 1, 0).cross(from).normalize();
    const up = from.clone().cross(right);
    const tan = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) * 0.92;
    let distance = 0;
    for (let i = 0; i < 8; i++) {
      const c = new THREE.Vector3(i & 1 ? box.max.x : box.min.x, i & 2 ? box.max.y : box.min.y, i & 4 ? box.max.z : box.min.z).sub(ball.center);
      distance = Math.max(distance, c.dot(from) + Math.max(Math.abs(c.dot(up)) / tan, Math.abs(c.dot(right)) / (tan * camera.aspect)));
    }
    camera.near = distance / 100;
    camera.far = distance * 10;
    camera.position.copy(ball.center).addScaledVector(from, distance);
    camera.updateProjectionMatrix();
    controls.target.copy(ball.center);
    controls.update();
  };
  const fit = () => {
    const { clientWidth: w, clientHeight: h } = host;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    draw();
  };
  fit();
  controls.addEventListener("change", draw);
  const show = () => {
    host.querySelector("img")?.remove();
    renderer.domElement.setAttribute("aria-hidden", "true");
    host.prepend(renderer.domElement);
    new ResizeObserver(fit).observe(host);
    fit();
  };
  return { scene, camera, controls, draw, frame, show, after, host };
}

/** Run f(0..1) over some time, or jump to the end when motion is unwanted. */
function play(ms, f, done = () => {}) {
  if (still.matches) return f(1), done();
  const start = performance.now();
  const step = (now) => {
    const t = Math.min(1, (now - start) / ms);
    f(t);
    t < 1 ? requestAnimationFrame(step) : done();
  };
  requestAnimationFrame(step);
}

export async function objectViewer(figure, data) {
  const host = figure.querySelector("[data-host]");
  const s = stage(host);
  const model = await load(data.model);
  s.scene.add(model);
  s.show();
  const size = new THREE.Box3().setFromObject(model).getSize(new THREE.Vector3()).length();
  const parts = data.nodes.map((n) => ({ node: model.getObjectByName(n.node), by: new THREE.Vector3(...n.explode) })).filter((p) => p.node);
  for (const p of parts) p.home = p.node.position.clone();
  // Leave room for the pieces from the start, or they would leave the picture.
  const refit = () => s.frame(new THREE.Box3().setFromObject(model), s.camera.position.clone().sub(s.controls.target).normalize());
  s.frame(new THREE.Box3().setFromObject(model));

  const gizmos = new THREE.Group();
  const labels = host.querySelector(".labels");
  const marks = data.ports.map((p) => {
    const at = new THREE.Vector3(...p.origin);
    const z = new THREE.Vector3(...p.z);
    gizmos.add(new THREE.ArrowHelper(z, at, size * 0.13, p.open ? 0x8b9099 : 0x2177d9, size * 0.035, size * 0.022));
    gizmos.add(new THREE.ArrowHelper(new THREE.Vector3(...p.x), at, size * 0.07, 0xf2711c, size * 0.02, size * 0.014));
    const tag = document.createElement("span");
    tag.textContent = p.name;
    if (p.open) tag.className = "open";
    labels.append(tag);
    return { tag, tip: at.clone().addScaledVector(z, size * 0.13) };
  });
  gizmos.traverse((o) => { if (o.material) { o.material.depthTest = false; o.renderOrder = 2; } });
  gizmos.visible = false;
  labels.hidden = true;
  s.scene.add(gizmos);
  s.after.push(() => {
    if (!gizmos.visible) return;
    const taken = [];
    for (const { tag, tip } of marks) {
      const p = tip.clone().project(s.camera);
      const x = ((p.x + 1) / 2) * host.clientWidth;
      let y = ((1 - p.y) / 2) * host.clientHeight;
      while (taken.some(([a, b]) => Math.abs(a - x) < 90 && Math.abs(b - y) < 17)) y += 17;
      taken.push([x, y]);
      const edge = tag.offsetWidth / 2 + 4;
      tag.style.left = `${Math.min(host.clientWidth - edge, Math.max(edge, x))}px`;
      tag.style.top = `${Math.max(26, y)}px`;
    }
  });
  s.draw();
  return {
    explode(t) {
      for (const p of parts) p.node.position.copy(p.home).addScaledVector(p.by, t);
      refit();
      s.draw();
    },
    ports(on) {
      gizmos.visible = on;
      labels.hidden = !on;
      s.draw();
    },
    turn() {
      const start = s.camera.position.clone().sub(s.controls.target);
      const up = new THREE.Vector3(0, 1, 0);
      const by = still.matches ? Math.PI / 2 : Math.PI * 2;
      play(6000, (t) => {
        s.camera.position.copy(s.controls.target).add(start.clone().applyAxisAngle(up, by * t));
        s.controls.update();
        s.draw();
      });
    },
  };
}

/** The object on the left, the robot on the right; the piece crosses and the adapter closes the gap. */
export async function transplantViewer(figure, data) {
  const s = stage(figure.querySelector("[data-host]"));
  const [object, adapter, robot] = await Promise.all([data.object, data.adapter, data.robot].map(load));
  const union = new THREE.Box3().setFromObject(object).union(new THREE.Box3().setFromObject(robot));
  const span = union.getSize(new THREE.Vector3()).length();
  const across = new THREE.Vector3(0.806, 0, 0.591);
  const ghost = object.clone(true);
  ghost.traverse((o) => {
    if (o.isMesh) o.material = new THREE.MeshBasicMaterial({ color: 0x8b9099, transparent: true, opacity: 0.22, depthWrite: false });
  });
  const left = across.clone().multiplyScalar(-0.95 * span);
  ghost.position.copy(left);
  // Pieces the role does not use stay behind with the object.
  for (const name of data.leave) {
    const node = object.getObjectByName(name);
    if (node) node.visible = false;
  }
  s.scene.add(ghost, object, adapter, robot);
  const way = new THREE.Vector3(...data.toward);
  const pieces = adapter.children.map((c) => ({ node: c, home: c.position.clone() }));
  s.show();
  const lift = new THREE.Vector3(0, 0.22 * span, 0);
  const ease = (t) => t * t * (3 - 2 * t);
  const part = (t, a, b) => ease(Math.min(1, Math.max(0, (t - a) / (b - a))));
  const all = new THREE.Box3().setFromObject(ghost).union(union);
  // As the gap closes, the camera moves in on the joint, or the adapter would be a speck.
  const joint = new THREE.Box3().setFromObject(adapter);
  joint.expandByVector(joint.getSize(new THREE.Vector3()).multiplyScalar(1.5));
  const near = (k) => new THREE.Box3(all.min.clone().lerp(joint.min, k), all.max.clone().lerp(joint.max, k));
  let last = 0;
  const at = (t) => {
    last = t;
    s.frame(near(part(t, 0.45, 0.8)));
    const cross = part(t, 0, 0.6);
    const close = 1 - part(t, 0.62, 1);
    object.position.copy(left).multiplyScalar(1 - cross).addScaledVector(lift, Math.sin(Math.PI * cross) * 0.5);
    object.position.addScaledVector(way, -0.3 * span * close * cross);
    adapter.visible = t > 0.3;
    const grow = part(t, 0.3, 0.6);
    adapter.scale.setScalar(1);
    for (const [i, p] of pieces.entries()) p.node.position.copy(p.home).addScaledVector(way, -0.3 * span * close * (i ? 1.5 : 0.5));
    adapter.traverse((o) => { if (o.isMesh) { o.material.transparent = grow < 1; o.material.opacity = grow; } });
    // Let the fitted adapter show through the robot side.
    const fade = 1 - 0.65 * part(t, 0.8, 1);
    robot.traverse((o) => { if (o.isMesh) { o.material.transparent = fade < 1; o.material.opacity = fade; o.material.depthWrite = fade === 1; } });
    s.draw();
  };
  const frame = () => at(last);
  frame();
  new ResizeObserver(frame).observe(s.host);
  return { at, play: (onStep, done) => play(5200, (t) => { at(t); onStep(t); }, done) };
}
