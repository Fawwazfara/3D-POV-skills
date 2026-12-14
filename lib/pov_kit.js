/**
 * PovKit v2 — High-Craft First-Person 3D Low-Poly / Voxel POV Engine.
 * Features: 1080x1920 default, MSAA antialiasing, 2048px PCFSoftShadowMap,
 * Post-FX Shader (Bloom + Light DoF + Vignette + Film Grain), Procedural Pixel Textures,
 * and Expressive Faces (eyes, brows, mouth) for emotional close-up reaction shots.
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

  /** Procedural crisp pixel-art CanvasTexture for authentic handcrafted voxel surfaces. */
  function makePixelTexture(baseHex, variance = 16, size = 16, repeat = 1, seed = 42) {
    const c = document.createElement('canvas');
    c.width = size; c.height = size;
    const ctx = c.getContext('2d');
    const r0 = (baseHex >> 16) & 255;
    const g0 = (baseHex >> 8) & 255;
    const b0 = baseHex & 255;
    const rng = makeRng(seed);
    for (let y = 0; y < size; y++) {
      for (let x = 0; x < size; x++) {
        const d = Math.round((rng() - 0.5) * 2 * variance);
        const r = clamp(r0 + d, 0, 255);
        const g = clamp(g0 + d, 0, 255);
        const b = clamp(b0 + d, 0, 255);
        ctx.fillStyle = `rgb(${r},${g},${b})`;
        ctx.fillRect(x, y, 1, 1);
      }
    }
    const tex = new THREE.CanvasTexture(c);
    tex.magFilter = THREE.NearestFilter;
    tex.minFilter = THREE.LinearMipmapLinearFilter;
    if (repeat > 1) {
      tex.wrapS = THREE.RepeatWrapping;
      tex.wrapT = THREE.RepeatWrapping;
      tex.repeat.set(repeat, repeat);
    }
    return tex;
  }

  function createBaseStage(canvas, opts = {}) {
    const w = opts.w || 1080;
    const h = opts.h || 1920;
    const skyHex = opts.skyHex ?? 0x88b8d8;
    const fogDensity = opts.fogDensity ?? 0.008;

    const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
    renderer.setSize(w, h, false);
    renderer.setPixelRatio(1);
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.06;

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(skyHex);
    scene.fog = new THREE.FogExp2(skyHex, fogDensity);

    const camera = new THREE.PerspectiveCamera(opts.fov || 64, w / h, 0.1, 460);
    const hemi = new THREE.HemisphereLight(0xd9f0ff, 0x3b4d2b, 0.85);
    scene.add(hemi);

    const sun = new THREE.DirectionalLight(0xfff1cf, 1.35);
    sun.position.set(45, 70, -40);
    sun.castShadow = true;
    sun.shadow.mapSize.set(2048, 2048);
    sun.shadow.bias = -0.0005;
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

    const postFX = opts.postFX === false ? null : createPostFX(renderer, w, h, opts.postOpts || {});
    return { renderer, scene, camera, hemi, sun, flashPlane, blackPlane, postFX };
  }

  /** WebGL MSAA RenderTarget + Shader Post-Processor: Bloom + Light DoF + Vignette + Film Grain. */
  function createPostFX(renderer, w, h, opts = {}) {
    const rt = new THREE.WebGLRenderTarget(w, h, {
      minFilter: THREE.LinearFilter,
      magFilter: THREE.LinearFilter,
      samples: 4,
    });
    const postScene = new THREE.Scene();
    const postCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    const mat = new THREE.ShaderMaterial({
      uniforms: {
        tDiffuse: { value: rt.texture },
        uTime: { value: 0.0 },
        uRes: { value: new THREE.Vector2(w, h) },
        uBloom: { value: opts.bloom ?? 0.36 },
        uBlur: { value: opts.dof ?? 1.65 },
        uVig: { value: opts.vignette ?? 0.34 },
        uGrain: { value: opts.grain ?? 0.032 },
      },
      vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`,
      fragmentShader: `
        uniform sampler2D tDiffuse;
        uniform float uTime, uBloom, uBlur, uVig, uGrain;
        uniform vec2 uRes;
        varying vec2 vUv;
        float hash(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
        void main(){
          vec2 px = 1.0 / uRes;
          vec4 base = texture2D(tDiffuse, vUv);
          float distC = length((vUv - 0.5) * vec2(1.0, 1.35));
          // Light radial Depth-of-Field softening near edges while keeping center razor-sharp
          float blurAmt = smoothstep(0.28, 0.85, distC) * uBlur;
          vec3 blurred = (
            texture2D(tDiffuse, vUv + px * vec2(blurAmt, 0.0)).rgb +
            texture2D(tDiffuse, vUv - px * vec2(blurAmt, 0.0)).rgb +
            texture2D(tDiffuse, vUv + px * vec2(0.0, blurAmt)).rgb +
            texture2D(tDiffuse, vUv - px * vec2(0.0, blurAmt)).rgb
          ) * 0.25;
          vec3 col = mix(base.rgb, blurred, 0.45);
          // 9-tap soft bloom on bright emissives / fire / sunlight
          vec3 bSum = vec3(0.0);
          for(int x = -1; x <= 1; x++){
            for(int y = -1; y <= 1; y++){
              vec3 s = texture2D(tDiffuse, vUv + vec2(float(x), float(y)) * px * 6.0).rgb;
              float lum = dot(s, vec3(0.299, 0.587, 0.114));
              bSum += s * smoothstep(0.62, 1.0, lum);
            }
          }
          col += (bSum / 9.0) * uBloom;
          // Cinematic vignette
          float vig = smoothstep(0.98, 0.32, distC);
          col *= mix(1.0 - uVig, 1.0, vig);
          // Film grain
          float g = (hash(vUv * uRes + uTime * 37.3) - 0.5) * uGrain;
          gl_FragColor = vec4(clamp(col + g, 0.0, 1.0), 1.0);
        }
      `,
    });
    postScene.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), mat));
    return { rt, postScene, postCam, mat };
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
    const gTex = makePixelTexture(groundHex, 14, 16, 48, 101);
    const ground = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ map: gTex, roughness: 0.92, flatShading: true }));
    ground.position.z = -90; ground.receiveShadow = true; group.add(ground);

    if (trailHex !== null) {
      const tTex = makePixelTexture(trailHex, 15, 16, 24, 202);
      const trail = new THREE.Mesh(
        new THREE.PlaneGeometry(9.0, 360),
        new THREE.MeshStandardMaterial({ map: tTex, roughness: 0.95 })
      );
      trail.rotation.x = -Math.PI / 2; trail.position.set(0, 0.05, -90); trail.receiveShadow = true; group.add(trail);
    }
    return group;
  }

  function makeVoxelTree(height = 8, leafHex = 0x3d7334, trunkHex = 0x5c3e26) {
    const g = new THREE.Group();
    const trunk = new THREE.Mesh(
      new THREE.BoxGeometry(0.9, height, 0.9),
      new THREE.MeshStandardMaterial({ map: makePixelTexture(trunkHex, 16, 8, 2, 303), roughness: 0.95 })
    );
    trunk.position.y = height / 2; trunk.castShadow = true; g.add(trunk);
    const lm = new THREE.MeshStandardMaterial({ map: makePixelTexture(leafHex, 18, 8, 2, 404), roughness: 0.9 });
    for (let k = 0; k < 3; k++) {
      const sz = 4.2 - k * 1.1;
      const crown = new THREE.Mesh(new THREE.BoxGeometry(sz, 1.8, sz), lm);
      crown.position.y = height + k * 1.3; crown.castShadow = true; g.add(crown);
    }
    return g;
  }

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

  /** Attach expressive front-facing eyes, brows, and mouth so close-up reaction shots convey emotion! */
  function attachFrontFace(headGroup, zFace, scale = 1.0) {
    const face = new THREE.Group();
    face.position.set(0, 0, zFace);
    const scleraMat = new THREE.MeshBasicMaterial({ color: 0xf7f5f0 });
    const pupilMat = new THREE.MeshBasicMaterial({ color: 0x141418 });
    const browMat = new THREE.MeshBasicMaterial({ color: 0x261d19 });
    const mouthMat = new THREE.MeshBasicMaterial({ color: 0x261614 });

    const eyes = [];
    const brows = [];
    for (const sx of [-1, 1]) {
      const scl = new THREE.Mesh(new THREE.BoxGeometry(0.14 * scale, 0.12 * scale, 0.03), scleraMat);
      scl.position.set(sx * 0.14 * scale, 0.05 * scale, 0);
      const pup = new THREE.Mesh(new THREE.BoxGeometry(0.07 * scale, 0.09 * scale, 0.04), pupilMat);
      pup.position.set(sx * 0.14 * scale, 0.05 * scale, 0.005);
      const br = new THREE.Mesh(new THREE.BoxGeometry(0.16 * scale, 0.04 * scale, 0.04), browMat);
      br.position.set(sx * 0.14 * scale, 0.15 * scale, 0.01);
      face.add(scl, pup, br);
      eyes.push({ scl, pup, sx });
      brows.push({ br, sx });
    }
    const mouth = new THREE.Mesh(new THREE.BoxGeometry(0.20 * scale, 0.05 * scale, 0.04), mouthMat);
    mouth.position.set(0, -0.14 * scale, 0.01);
    face.add(mouth);
    headGroup.add(face);
    return { face, eyes, brows, mouth, scale };
  }

  function setFaceExpression(actor, expr = 'calm') {
    const f = actor && actor.faceRig;
    if (!f) return;
    const { eyes, brows, mouth } = f;
    if (expr === 'shock' || expr === 'fear') {
      eyes.forEach(e => { e.scl.scale.set(1.15, 1.35, 1); e.pup.scale.set(0.68, 0.68, 1); });
      brows.forEach(b => { b.br.position.y = 0.19 * f.scale; b.br.rotation.z = b.sx * 0.28; });
      mouth.scale.set(0.85, 2.4, 1);
    } else if (expr === 'sad') {
      eyes.forEach(e => { e.scl.scale.set(1.0, 0.85, 1); e.pup.scale.set(1.0, 0.9, 1); });
      brows.forEach(b => { b.br.position.y = 0.14 * f.scale; b.br.rotation.z = b.sx * 0.34; });
      mouth.scale.set(0.85, 0.8, 1);
    } else if (expr === 'determined') {
      eyes.forEach(e => { e.scl.scale.set(1.0, 0.78, 1); e.pup.scale.set(1.0, 1.0, 1); });
      brows.forEach(b => { b.br.position.y = 0.12 * f.scale; b.br.rotation.z = -b.sx * 0.25; });
      mouth.scale.set(0.9, 0.8, 1);
    } else {
      eyes.forEach(e => { e.scl.scale.set(1, 1, 1); e.pup.scale.set(1, 1, 1); });
      brows.forEach(b => { b.br.position.y = 0.15 * f.scale; b.br.rotation.z = 0; });
      mouth.scale.set(1, 1, 1);
    }
  }

  function makeVoxelHuman(tunicHex = 0x6b5c4d, skinHex = 0xd9b393, hairHex = 0x241d19) {
    const root = new THREE.Group();
    const tunic = new THREE.MeshStandardMaterial({ map: makePixelTexture(tunicHex, 14, 8, 1, 505), roughness: 0.9 });
    const skin = new THREE.MeshStandardMaterial({ map: makePixelTexture(skinHex, 10, 8, 1, 606), roughness: 0.85 });
    const hair = new THREE.MeshStandardMaterial({ map: makePixelTexture(hairHex, 10, 8, 1, 707), roughness: 0.95 });
    const dark = new THREE.MeshStandardMaterial({ color: 0x2a2422, roughness: 0.9 });

    const body = new THREE.Mesh(new THREE.BoxGeometry(0.85, 1.1, 0.48), tunic);
    body.position.y = 1.45; body.castShadow = true; root.add(body);

    const arms = [];
    for (const ax of [-0.58, 0.58]) {
      const arm = new THREE.Mesh(new THREE.BoxGeometry(0.28, 0.95, 0.30), tunic);
      arm.position.set(ax, 1.45, 0); arm.castShadow = true; root.add(arm); arms.push(arm);
    }

    const headPivot = new THREE.Group();
    headPivot.position.y = 2.05;
    const head = new THREE.Mesh(new THREE.BoxGeometry(0.64, 0.64, 0.64), skin);
    head.position.y = 0.34; head.castShadow = true; headPivot.add(head);
    const hairCap = new THREE.Mesh(new THREE.BoxGeometry(0.68, 0.22, 0.68), hair);
    hairCap.position.y = 0.60; headPivot.add(hairCap);
    const facePivot = new THREE.Group();
    facePivot.position.y = 0.32;
    headPivot.add(facePivot);
    const faceRig = attachFrontFace(facePivot, 0.325, 1.0);
    root.add(headPivot);

    const legs = [];
    for (const lx of [-0.22, 0.22]) {
      const leg = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.95, 0.36), dark);
      leg.position.set(lx, 0.48, 0); leg.castShadow = true; root.add(leg); legs.push(leg);
    }
    return { root, headPivot, arms, tail: null, legs, faceRig };
  }

  function makeTriceratops(colorHex = 0x6f8c56) {
    const root = new THREE.Group();
    const mat = new THREE.MeshStandardMaterial({ map: makePixelTexture(colorHex, 15, 12, 2, 808), roughness: 0.85 });
    const dark = new THREE.MeshStandardMaterial({ map: makePixelTexture(0x475c38, 12, 12, 2, 909), roughness: 0.9 });
    const hornMat = new THREE.MeshStandardMaterial({ color: 0xeae0c8, roughness: 0.6 });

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

    const facePivot = new THREE.Group();
    facePivot.position.set(0, 0.15, -0.7);
    facePivot.rotation.y = Math.PI;
    headPivot.add(facePivot);
    const faceRig = attachFrontFace(facePivot, 0.92, 1.8);
    root.add(headPivot);

    const legs = [];
    for (const [lx, lz] of [[-0.85, -1.1], [0.85, -1.1], [-0.85, 1.1], [0.85, 1.1]]) {
      const leg = new THREE.Mesh(new THREE.BoxGeometry(0.58, 1.5, 0.65), dark);
      leg.position.set(lx, 0.75, lz); leg.castShadow = true; root.add(leg); legs.push(leg);
    }
    return { root, headPivot, tail, legs, faceRig };
  }

  function makeRaptor(colorHex = 0x9b6e44) {
    const root = new THREE.Group();
    const mat = new THREE.MeshStandardMaterial({ map: makePixelTexture(colorHex, 14, 10, 1, 111), roughness: 0.85 });
    const body = new THREE.Mesh(new THREE.BoxGeometry(0.9, 0.95, 1.9), mat);
    body.position.set(0, 1.55, 0); body.castShadow = true; root.add(body);
    const headPivot = new THREE.Group();
    headPivot.position.set(0, 2.1, -0.95);
    const skull = new THREE.Mesh(new THREE.BoxGeometry(0.7, 0.65, 1.15), mat);
    skull.position.set(0, 0.2, -0.35); headPivot.add(skull);
    const facePivot = new THREE.Group();
    facePivot.position.set(0, 0.22, -0.35);
    facePivot.rotation.y = Math.PI;
    headPivot.add(facePivot);
    const faceRig = attachFrontFace(facePivot, 0.59, 1.1);
    root.add(headPivot);
    const tail = new THREE.Mesh(new THREE.BoxGeometry(0.4, 0.4, 2.4), mat);
    tail.position.set(0, 1.65, 1.9); root.add(tail);
    const legs = [];
    for (const lx of [-0.35, 0.35]) {
      const leg = new THREE.Mesh(new THREE.BoxGeometry(0.32, 1.3, 0.38), mat);
      leg.position.set(lx, 0.65, 0.1); leg.castShadow = true; root.add(leg); legs.push(leg);
    }
    return { root, headPivot, tail, legs, faceRig };
  }

  function animateLegs(actor, phase, amp) {
    actor.legs.forEach((leg, idx) => { leg.rotation.x = Math.sin(phase) * amp * ((idx % 2 === 0) ? 1 : -1); });
    if (actor.arms) actor.arms.forEach((arm, idx) => { arm.rotation.x = -Math.sin(phase) * amp * 0.7 * ((idx % 2 === 0) ? 1 : -1); });
    if (actor.tail) actor.tail.rotation.y = Math.sin(phase * 0.7) * 0.14;
  }

  function mountPovLoop(stage, dur, onFrame) {
    window.__meta = { w: stage.renderer.domElement.width, h: stage.renderer.domElement.height, dur };
    const draw = (t) => {
      const ct = clamp(t, 0, dur);
      onFrame(ct);
      if (stage.postFX) {
        stage.postFX.mat.uniforms.uTime.value = ct;
        stage.renderer.setRenderTarget(stage.postFX.rt);
        stage.renderer.render(stage.scene, stage.camera);
        stage.renderer.setRenderTarget(null);
        stage.renderer.render(stage.postFX.postScene, stage.postFX.postCam);
      } else {
        stage.renderer.render(stage.scene, stage.camera);
      }
    };
    window.__seek = draw;
    window.__renderFrameB64 = (t) => {
      draw(t);
      return stage.renderer.domElement.toDataURL('image/jpeg', 0.93).slice(23);
    };
    draw(0);
  }

  window.PovKit = {
    clamp, lerp, invLerp, smoothstep, makeRng, makePixelTexture,
    createBaseStage, createPostFX, makeValleyTerrain, makeVoxelTree,
    makeComet, makeMushroomPlume,
    makeVoxelHuman, makeTriceratops, makeRaptor,
    setFaceExpression, animateLegs, mountPovLoop,
  };
})();
