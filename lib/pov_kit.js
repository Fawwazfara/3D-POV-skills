/**
 * PovKit — Reusable Three.js First-Person 3D Low-Poly / Voxel POV World & Effects Toolkit.
 * Designed for deterministic headless WebGL rendering (720x1280 -> Lanczos 1080x1920).
 */
(() => {
  const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
  const lerp = (a, b, u) => a + (b - a) * u;
  const invLerp = (a, b, x) => clamp((x - a) / (b - a || 1e-6));
  const smoothstep = (e0, e1, x) => { const u = invLerp(e0, e1, x); return u * u * (3 - 2 * u); };

  function makeRng(seed = 66000000) {
    let a = seed >>> 0;
    return () => {
      a |= 0; a = (a + 0x6D2B79F5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function createBaseStage(canvas, opts = {}) {
    const w = opts.w || 720;
    const h = opts.h || 1280;
    const skyHex = opts.skyHex ?? 0x88b8d8;
    const fogDensity = opts.fogDensity ?? 0.008;

    const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, preserveDrawingBuffer: true });
    renderer.setSize(w, h, false);
    renderer.setPixelRatio(1);
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.BasicShadowMap;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.08;

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(skyHex);
    scene.fog = new THREE.FogExp2(skyHex, fogDensity);

    const camera = new THREE.PerspectiveCamera(opts.fov || 66, w / h, 0.1, 460);
    const hemi = new THREE.HemisphereLight(0xd9f0ff, 0x3b4d2b, 0.85);
    scene.add(hemi);

    const sun = new THREE.DirectionalLight(0xfff1cf, 1.35);
    sun.position.set(45, 70, -40);
    sun.castShadow = true;
    sun.shadow.mapSize.set(512, 512);
    sun.shadow.camera.near = 10; sun.shadow.camera.far = 260;
    const d = 80;
    sun.shadow.camera.left = -d; sun.shadow.camera.right = d;
    sun.shadow.camera.top = d; sun.shadow.camera.bottom = -d;
    scene.add(sun);

    const flashPlane = new THREE.Mesh(
      new THREE.PlaneGeometry(8, 8),
      new THREE.MeshBasicMaterial({ color: 0xfff9eb, transparent: true, opacity: 0, depthTest: false, fog: false })
    );
    flashPlane.position.z = -0.35;
    flashPlane.renderOrder = 999;
    camera.add(flashPlane);

    const blackPlane = new THREE.Mesh(
      new THREE.PlaneGeometry(8, 8),
      new THREE.MeshBasicMaterial({ color: 0x050406, transparent: true, opacity: 0, depthTest: false, fog: false })
    );
    blackPlane.position.z = -0.32;
    blackPlane.renderOrder = 998;
    camera.add(blackPlane);
    scene.add(camera);

    return { renderer, scene, camera, hemi, sun, flashPlane, blackPlane };
  }

  function makeValleyTerrain(opts = {}) {
    const { groundHex = 0x3f6b36, trailHex = 0x6f5a3e, corridorWidth = 10 } = opts;
    const group = new THREE.Group();
    const geo = new THREE.PlaneGeometry(320, 440, 44, 60);
    geo.rotateX(-Math.PI / 2);
    const pos = geo.attributes.position;
    for (let i = 0; i < pos.count; i++) {
      const x = pos.getX(i), z = pos.getZ(i);
      const v = Math.max(0, (Math.abs(x) - corridorWidth) * 0.18);
      pos.setY(i, Math.sin(x * 0.05) * Math.cos(z * 0.04) * 3.6 + v * v * 0.45);
    }
    geo.computeVertexNormals();
    const ground = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: groundHex, roughness: 0.92, flatShading: true }));
    ground.position.z = -90;
    ground.receiveShadow = true;
    group.add(ground);

    if (trailHex !== null) {
      const trail = new THREE.Mesh(
        new THREE.PlaneGeometry(9.0, 360),
        new THREE.MeshStandardMaterial({ color: trailHex, roughness: 0.95 })
      );
      trail.rotation.x = -Math.PI / 2;
      trail.position.set(0, 0.05, -90);
      trail.receiveShadow = true;
      group.add(trail);
    }
    return group;
  }

  function makeVoxelTree(height = 8, leafHex = 0x3d7334, trunkHex = 0x5c3e26) {
    const g = new THREE.Group();
    const trunk = new THREE.Mesh(new THREE.BoxGeometry(0.9, height, 0.9), new THREE.MeshStandardMaterial({ color: trunkHex, roughness: 0.95 }));
    trunk.position.y = height / 2; trunk.castShadow = true; g.add(trunk);
    const lm = new THREE.MeshStandardMaterial({ color: leafHex, roughness: 0.9 });
    for (let k = 0; k < 3; k++) {
      const sz = 4.2 - k * 1.1;
      const crown = new THREE.Mesh(new THREE.BoxGeometry(sz, 1.8, sz), lm);
      crown.position.y = height + k * 1.3; crown.castShadow = true; g.add(crown);
    }
    return g;
  }

  // Always fog: false so sky hazards (comets, meteors, lightning, sun) glow vividly through fog!
  function makeComet(coreRadius = 3.2, tailLen = 65) {
    const g = new THREE.Group();
    const core = new THREE.Mesh(new THREE.IcosahedronGeometry(coreRadius, 1), new THREE.MeshBasicMaterial({ color: 0xffffff, fog: false }));
    const halo = new THREE.Mesh(new THREE.IcosahedronGeometry(coreRadius * 1.7, 1), new THREE.MeshBasicMaterial({ color: 0xff881a, transparent: true, opacity: 0.85, fog: false }));
    const tailInner = new THREE.Mesh(new THREE.ConeGeometry(coreRadius * 1.45, tailLen, 8), new THREE.MeshBasicMaterial({ color: 0xffd27a, transparent: true, opacity: 0.82, fog: false }));
    tailInner.position.set(0, tailLen * 0.5, 0);
    const tailOuter = new THREE.Mesh(new THREE.ConeGeometry(coreRadius * 2.4, tailLen * 1.35, 8), new THREE.MeshBasicMaterial({ color: 0xff4d00, transparent: true, opacity: 0.45, fog: false }));
    tailOuter.position.set(0, tailLen * 0.65, 0);
    g.add(core, halo, tailInner, tailOuter);
    return g;
  }

  function makeMushroomPlume() {
    const g = new THREE.Group();
    const base = new THREE.Mesh(new THREE.SphereGeometry(22, 12, 10), new THREE.MeshBasicMaterial({ color: 0xfff0b3, transparent: true, opacity: 0.92, fog: false }));
    base.position.y = 8;
    const stem = new THREE.Mesh(new THREE.CylinderGeometry(8, 17, 68, 10), new THREE.MeshBasicMaterial({ color: 0xff5a12, transparent: true, opacity: 0.9, fog: false }));
    stem.position.y = 34;
    const cap = new THREE.Mesh(new THREE.IcosahedronGeometry(28, 2), new THREE.MeshBasicMaterial({ color: 0xffaa2b, transparent: true, opacity: 0.95, fog: false }));
    cap.position.y = 70;
    g.add(base, stem, cap);
    return g;
  }

  function makeTriceratops(colorHex = 0x6f8c56) {
    const root = new THREE.Group();
    const mat = new THREE.MeshStandardMaterial({ color: colorHex, roughness: 0.85 });
    const dark = new THREE.MeshStandardMaterial({ color: 0x475c38, roughness: 0.9 });
    const hornMat = new THREE.MeshStandardMaterial({ color: 0xeae0c8, roughness: 0.6 });
    const eyeMat = new THREE.MeshBasicMaterial({ color: 0x111111 });

    const body = new THREE.Mesh(new THREE.BoxGeometry(2.1, 1.8, 3.6), mat);
    body.position.set(0, 2.0, 0); body.castShadow = true; root.add(body);
    const tail = new THREE.Mesh(new THREE.BoxGeometry(0.9, 0.8, 2.2), dark);
    tail.position.set(0, 1.8, 2.5); root.add(tail);

    const headPivot = new THREE.Group();
    headPivot.position.set(0, 2.2, -1.8);
    const skull = new THREE.Mesh(new THREE.BoxGeometry(1.5, 1.3, 1.8), mat);
    skull.position.set(0, 0, -0.7); headPivot.add(skull);
    const frill = new THREE.Mesh(new THREE.BoxGeometry(2.4, 2.1, 0.35), dark);
    frill.position.set(0, 0.55, 0.1); frill.rotation.x = -0.22; headPivot.add(frill);
    for (const hx of [-0.55, 0.55]) {
      const h = new THREE.Mesh(new THREE.BoxGeometry(0.22, 0.22, 1.25), hornMat);
      h.position.set(hx, 0.55, -1.4); h.rotation.x = -0.15; headPivot.add(h);
    }
    const noseHorn = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.55, 0.2), hornMat);
    noseHorn.position.set(0, 0.72, -1.35); headPivot.add(noseHorn);
    for (const ex of [-0.76, 0.76]) {
      const e = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.22, 0.22), eyeMat);
      e.position.set(ex, 0.2, -0.75); headPivot.add(e);
    }
    root.add(headPivot);

    const legs = [];
    for (const [lx, lz] of [[-0.85, -1.1], [0.85, -1.1], [-0.85, 1.1], [0.85, 1.1]]) {
      const leg = new THREE.Mesh(new THREE.BoxGeometry(0.58, 1.5, 0.65), dark);
      leg.position.set(lx, 0.75, lz); leg.castShadow = true; root.add(leg); legs.push(leg);
    }
    return { root, headPivot, tail, legs };
  }

  function makeRaptor(colorHex = 0x9b6e44) {
    const root = new THREE.Group();
    const mat = new THREE.MeshStandardMaterial({ color: colorHex, roughness: 0.85 });
    const eyeMat = new THREE.MeshBasicMaterial({ color: 0x111111 });
    const body = new THREE.Mesh(new THREE.BoxGeometry(0.9, 0.95, 1.9), mat);
    body.position.set(0, 1.55, 0); body.castShadow = true; root.add(body);
    const headPivot = new THREE.Group();
    headPivot.position.set(0, 2.1, -0.95);
    const skull = new THREE.Mesh(new THREE.BoxGeometry(0.7, 0.65, 1.15), mat);
    skull.position.set(0, 0.2, -0.35); headPivot.add(skull);
    for (const ex of [-0.36, 0.36]) {
      const e = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.16, 0.16), eyeMat);
      e.position.set(ex, 0.32, -0.45); headPivot.add(e);
    }
    root.add(headPivot);
    const tail = new THREE.Mesh(new THREE.BoxGeometry(0.4, 0.4, 2.4), mat);
    tail.position.set(0, 1.65, 1.9); root.add(tail);
    const legs = [];
    for (const lx of [-0.35, 0.35]) {
      const leg = new THREE.Mesh(new THREE.BoxGeometry(0.32, 1.3, 0.38), mat);
      leg.position.set(lx, 0.65, 0.1); root.add(leg); legs.push(leg);
    }
    return { root, headPivot, tail, legs };
  }

  function makeVoxelHuman(tunicHex = 0x6b5c4d, skinHex = 0xd9b393) {
    const root = new THREE.Group();
    const tunic = new THREE.MeshStandardMaterial({ color: tunicHex, roughness: 0.9 });
    const skin = new THREE.MeshStandardMaterial({ color: skinHex, roughness: 0.85 });
    const dark = new THREE.MeshStandardMaterial({ color: 0x2a2422, roughness: 0.9 });
    const body = new THREE.Mesh(new THREE.BoxGeometry(0.85, 1.1, 0.48), tunic);
    body.position.y = 1.45; body.castShadow = true; root.add(body);
    const headPivot = new THREE.Group();
    headPivot.position.y = 2.05;
    const head = new THREE.Mesh(new THREE.BoxGeometry(0.62, 0.62, 0.62), skin);
    head.position.y = 0.32; headPivot.add(head);
    root.add(headPivot);
    const legs = [];
    for (const lx of [-0.22, 0.22]) {
      const leg = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.95, 0.36), dark);
      leg.position.set(lx, 0.48, 0); root.add(leg); legs.push(leg);
    }
    return { root, headPivot, tail: null, legs };
  }

  function animateLegs(actor, phase, amp) {
    actor.legs.forEach((leg, idx) => { leg.rotation.x = Math.sin(phase) * amp * ((idx % 2 === 0) ? 1 : -1); });
    if (actor.tail) actor.tail.rotation.y = Math.sin(phase * 0.7) * 0.14;
  }

  function mountPovLoop(stage, dur, onFrame) {
    window.__meta = { w: stage.renderer.domElement.width, h: stage.renderer.domElement.height, dur };
    window.__seek = (t) => { onFrame(clamp(t, 0, dur)); stage.renderer.render(stage.scene, stage.camera); };
    window.__renderFrameB64 = (t) => {
      onFrame(clamp(t, 0, dur));
      stage.renderer.render(stage.scene, stage.camera);
      return stage.renderer.domElement.toDataURL('image/jpeg', 0.93).slice(23);
    };
    window.__seek(0);
  }

  window.PovKit = {
    clamp, lerp, invLerp, smoothstep, makeRng,
    createBaseStage, makeValleyTerrain, makeVoxelTree,
    makeComet, makeMushroomPlume,
    makeTriceratops, makeRaptor, makeVoxelHuman,
    animateLegs, mountPovLoop,
  };
})();

