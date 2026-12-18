import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { DRACOLoader } from "three/addons/loaders/DRACOLoader.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";

(function () {
  var canvas = document.querySelector("[data-hero-canvas]");
  if (!canvas) return;

  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var statusEl = document.querySelector("[data-scene-status]");
  var modeButtons = Array.prototype.slice.call(
    document.querySelectorAll("[data-scene-mode]")
  );
  var layerTags = Array.prototype.slice.call(
    document.querySelectorAll("[data-layer-tag]")
  );

  var renderer = new THREE.WebGLRenderer({
    canvas: canvas,
    antialias: true,
    alpha: true,
    powerPreference: "high-performance",
  });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.NoToneMapping;
  renderer.toneMappingExposure = 1;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;

  var scene = new THREE.Scene();
  scene.background = new THREE.Color(0x132029);
  scene.fog = new THREE.Fog(0x132029, 52, 110);

  var camera = new THREE.PerspectiveCamera(32, 1, 0.1, 200);
  camera.position.set(12, 9, 12);

  var lookTarget = new THREE.Vector3(0, 1.2, 0);
  var baseCam = camera.position.clone();
  var yaw = 0;
  var targetYaw = 0;
  var maxYaw = 0.085;
  var fitRadius = 0;
  var fitHeight = 0;
  var fitCenter = new THREE.Vector3();
  var dayBgScratch = new THREE.Color(0x1a3144);
  var nightBgScratch = new THREE.Color(0x0c1820);

  function applyCamera() {
    var dx = baseCam.x - lookTarget.x;
    var dz = baseCam.z - lookTarget.z;
    var cos = Math.cos(yaw);
    var sin = Math.sin(yaw);
    camera.position.set(
      lookTarget.x + dx * cos - dz * sin,
      baseCam.y,
      lookTarget.z + dx * sin + dz * cos
    );
    camera.lookAt(lookTarget);
  }

  applyCamera();

  var pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;

  scene.environmentIntensity = 0.1;
  scene.add(new THREE.HemisphereLight(0xe7f2fa, 0x1a2420, 0.26));

  var keyLight = new THREE.DirectionalLight(0xfff1d6, 2.65);
  keyLight.position.set(9, 16, 5);
  keyLight.castShadow = true;
  keyLight.shadow.mapSize.set(1024, 1024);
  keyLight.shadow.camera.near = 1;
  keyLight.shadow.camera.far = 80;
  keyLight.shadow.camera.left = -22;
  keyLight.shadow.camera.right = 22;
  keyLight.shadow.camera.top = 22;
  keyLight.shadow.camera.bottom = -22;
  keyLight.shadow.bias = -0.00025;
  keyLight.shadow.radius = 2.2;
  scene.add(keyLight);

  var rim = new THREE.DirectionalLight(0x8ec8f2, 0.42);
  rim.position.set(-8, 5, -6);
  scene.add(rim);
  var fill = new THREE.DirectionalLight(0xffffff, 0.03);
  fill.position.set(0, 5, -8);
  scene.add(fill);

  var twinRoot = new THREE.Group();
  scene.add(twinRoot);

  var fxRoot = new THREE.Group();
  fxRoot.visible = false;
  scene.add(fxRoot);

  // ——— Loop FX: sun arc ———
  var sunPivot = new THREE.Group();
  sunPivot.position.set(0, 0.2, 0);
  fxRoot.add(sunPivot);

  var sunArc = new THREE.Mesh(
    new THREE.TorusGeometry(7.2, 0.018, 8, 64, Math.PI * 0.85),
    new THREE.MeshBasicMaterial({
      color: 0xf0c45a,
      transparent: true,
      opacity: 0.55,
    })
  );
  sunArc.rotation.x = Math.PI / 2.15;
  sunArc.rotation.z = -0.35;
  sunArc.position.y = 4.2;
  fxRoot.add(sunArc);

  var sunDisc = new THREE.Mesh(
    new THREE.SphereGeometry(0.28, 24, 24),
    new THREE.MeshStandardMaterial({
      color: 0xffd56a,
      emissive: 0xffb020,
      emissiveIntensity: 1.4,
      roughness: 0.35,
    })
  );
  sunPivot.add(sunDisc);
  sunDisc.position.set(7.2, 4.2, 0);

  // ——— Loop FX: wind ribbons ———
  var windGroup = new THREE.Group();
  fxRoot.add(windGroup);
  var windMats = [];
  var windCurves = [
    [
      new THREE.Vector3(-6, 1.2, -4),
      new THREE.Vector3(-2, 2.0, -1),
      new THREE.Vector3(2, 2.6, 2),
      new THREE.Vector3(6, 3.2, 5),
    ],
    [
      new THREE.Vector3(-5, 0.9, 3),
      new THREE.Vector3(-1, 1.8, 1),
      new THREE.Vector3(2, 2.4, -2),
      new THREE.Vector3(5.5, 3.0, -5),
    ],
    [
      new THREE.Vector3(-4, 2.4, -6),
      new THREE.Vector3(0, 3.2, -3),
      new THREE.Vector3(3, 3.8, 0),
      new THREE.Vector3(6, 4.2, 3),
    ],
  ];
  windCurves.forEach(function (pts, idx) {
    var curve = new THREE.CatmullRomCurve3(pts);
    var geo = new THREE.TubeGeometry(curve, 64, 0.018, 5, false);
    var mat = new THREE.MeshBasicMaterial({
      color: 0x7ed0ff,
      transparent: true,
      opacity: 0.7,
      depthWrite: false,
    });
    windMats.push(mat);
    var tube = new THREE.Mesh(geo, mat);
    tube.userData.phase = idx * 0.8;
    windGroup.add(tube);
  });

  // ——— Collect animated mesh refs from GLB ———
  var anim = {
    heat: [],
    cool: [],
    water: [],
    solar: [],
    cdt: [],
    cdtScan: null,
  };

  function collectAnimTargets(root) {
    anim.heat = [];
    anim.cool = [];
    anim.water = [];
    anim.solar = [];
    anim.cdt = [];
    anim.cdtScan = null;
    root.traverse(function (child) {
      if (!child.isMesh) return;
      var n = child.name || "";
      if (n.indexOf("HeatAnim") === 0) anim.heat.push(child);
      else if (n.indexOf("CoolAnim") === 0) anim.cool.push(child);
      else if (n.indexOf("WaterAnim") === 0) anim.water.push(child);
      else if (n.indexOf("SolarAnim") === 0) anim.solar.push(child);
      else if (n.indexOf("CDTScan") === 0) anim.cdtScan = child;
      else if (n.indexOf("CDT") === 0) anim.cdt.push(child);
    });
  }

  // Phase 1: models only — wind / heat / sun FX stay off until approved.
  var modes = {
    design: {
      fog: 0x132029,
      bg: 0x132029,
      exposure: 1,
      sunKey: 2.65,
      showWind: false,
      showSun: false,
      showHeat: false,
      showCool: false,
      showCdt: true,
      showSolar: true,
      auto: 0.28,
      tags: ["cdt", "solar"],
    },
    microclimate: {
      fog: 0x132029,
      bg: 0x132029,
      exposure: 1,
      sunKey: 2.65,
      showWind: false,
      showSun: false,
      showHeat: false,
      showCool: false,
      showCdt: true,
      showSolar: true,
      auto: 0.28,
      tags: ["cdt", "solar"],
    },
    energy: {
      fog: 0x132029,
      bg: 0x132029,
      exposure: 1,
      sunKey: 2.65,
      showWind: false,
      showSun: false,
      showHeat: false,
      showCool: false,
      showCdt: true,
      showSolar: true,
      auto: 0.28,
      tags: ["cdt", "solar"],
    },
  };
  var activeMode = "design";

  function setStatus(text) {
    if (statusEl) statusEl.textContent = text;
  }

  function setMeshGroupVisible(list, visible) {
    list.forEach(function (mesh) {
      mesh.visible = visible;
    });
  }

  function applyMode(name) {
    var cfg = modes[name] || modes.design;
    activeMode = name;
    scene.fog.color.setHex(cfg.fog);
    scene.background.setHex(cfg.bg);
    renderer.toneMappingExposure = cfg.exposure;
    keyLight.intensity = cfg.sunKey;

    windGroup.visible = cfg.showWind;
    sunArc.visible = cfg.showSun;
    sunPivot.visible = cfg.showSun;
    setMeshGroupVisible(anim.heat, cfg.showHeat);
    setMeshGroupVisible(anim.cool, cfg.showCool);
    setMeshGroupVisible(anim.cdt, cfg.showCdt);
    if (anim.cdtScan) anim.cdtScan.visible = cfg.showCdt;
    setMeshGroupVisible(anim.solar, cfg.showSolar);

    modeButtons.forEach(function (btn) {
      var on = btn.getAttribute("data-scene-mode") === name;
      btn.classList.toggle("is-active", on);
      btn.setAttribute("aria-pressed", on ? "true" : "false");
    });

    layerTags.forEach(function (tag) {
      var id = tag.getAttribute("data-layer-tag");
      var on = cfg.tags.indexOf(id) !== -1;
      tag.classList.toggle("is-on", on);
    });
  }

  modeButtons.forEach(function (btn) {
    btn.addEventListener("click", function () {
      applyMode(btn.getAttribute("data-scene-mode"));
    });
  });

  layerTags.forEach(function (tag) {
    tag.addEventListener("click", function () {
      var id = tag.getAttribute("data-layer-tag");
      if (id === "microclimate") applyMode("microclimate");
      else if (id === "energy" || id === "solar") applyMode("energy");
      else applyMode("design");
    });
  });

  function hidePedestal(root) {
    var meshes = [];
    root.traverse(function (child) {
      if (!child.isMesh) return;
      var box = new THREE.Box3().setFromObject(child);
      var size = box.getSize(new THREE.Vector3());
      meshes.push({ child: child, size: size, area: size.x * size.z });
    });
    meshes.sort(function (a, b) {
      return b.area - a.area;
    });
    if (!meshes.length) return;
    var largest = meshes[0];
    var flat =
      largest.size.y > 0 &&
      largest.size.x / largest.size.y > 4 &&
      largest.size.z / largest.size.y > 4;
    // Keep Platform — do not hide large platform; only hide accidental ground discs
    if (flat && largest.child.name.indexOf("Ground") === 0) {
      largest.child.visible = false;
    }
  }

  function frameObject(object) {
    hidePedestal(object);
    object.position.set(0, 0, 0);
    object.scale.setScalar(1);
    object.updateMatrixWorld(true);

    var box = new THREE.Box3().setFromObject(object);
    if (box.isEmpty()) return;
    var size = box.getSize(new THREE.Vector3());
    var center = box.getCenter(new THREE.Vector3());
    object.position.sub(center);
    object.updateMatrixWorld(true);

    var maxDim = Math.max(size.x, size.y, size.z) || 1;
    var fit = 11.2 / maxDim;
    object.scale.setScalar(fit);
    object.position.multiplyScalar(fit);
    object.position.x += 0.2;
    object.position.y -= 0.35;
    object.updateMatrixWorld(true);

    var fitted = new THREE.Box3().setFromObject(object);
    var fittedSize = fitted.getSize(new THREE.Vector3());
    var fittedCenter = fitted.getCenter(new THREE.Vector3());
    fitRadius = fittedSize.length() * 0.5;
    fitHeight = fittedSize.y;
    fitCenter.copy(fittedCenter);

    yaw = 0;
    targetYaw = 0;
    placeCamera();
  }

  function placeCamera() {
    if (!fitRadius) {
      applyCamera();
      return;
    }
    var vFov = THREE.MathUtils.degToRad(camera.fov);
    var hFov = 2 * Math.atan(Math.tan(vFov / 2) * Math.max(camera.aspect, 0.2));
    var wide = (canvas.clientWidth || 0) >= 981;
    var roomy = (canvas.clientWidth || 0) >= 1280;
    lookTarget.copy(fitCenter);
    lookTarget.y += fitHeight * (wide ? 0.12 : 0.02);
    var dist =
      Math.max(fitRadius / Math.sin(vFov / 2), fitRadius / Math.sin(hFov / 2)) *
      (wide ? (roomy ? 0.82 : 0.94) : 1.06);
    // Look from the solar-farm corner: panels near left, trees on the left, turbines along the back.
    var azimuth = -0.62;
    baseCam.set(
      lookTarget.x + Math.sin(azimuth) * dist * 0.98,
      lookTarget.y + dist * (wide ? 0.46 : 0.38),
      lookTarget.z + Math.cos(azimuth) * dist * 0.98
    );
    scene.fog.near = dist + 12;
    scene.fog.far = dist + 54;
    applyViewShift();
    applyCamera();
  }

  function applyViewShift() {
    var w = canvas.clientWidth || 1;
    var h = canvas.clientHeight || 1;
    if (w >= 981) {
      var shift = w >= 1280 ? 0.18 : 0.15;
      camera.setViewOffset(w, h, -Math.round(w * shift), Math.round(h * 0.05), w, h);
    } else {
      camera.setViewOffset(w, h, 0, Math.round(h * 0.06), w, h);
    }
  }

  function extractSolarPanelMesh(mesh) {
    var geo = mesh.geometry;
    var pos = geo.getAttribute("position");
    var col = geo.getAttribute("color");
    var nrm = geo.getAttribute("normal");
    if (!pos || !col || !geo.index) return null;
    var index = geo.index;
    var a = new THREE.Vector3();
    var b = new THREE.Vector3();
    var c = new THREE.Vector3();
    var ab = new THREE.Vector3();
    var ac = new THREE.Vector3();
    var faceN = new THREE.Vector3();
    var positions = [];
    var normals = [];
    var colors = [];
    var i;
    for (i = 0; i < index.count; i += 3) {
      var ia = index.getX(i);
      var ib = index.getX(i + 1);
      var ic = index.getX(i + 2);
      var ra = col.getX(ia);
      var ga = col.getY(ia);
      var ba = col.getZ(ia);
      var rb = col.getX(ib);
      var gb = col.getY(ib);
      var bb = col.getZ(ib);
      var rc = col.getX(ic);
      var gc = col.getY(ic);
      var bc = col.getZ(ic);
      var r = (ra + rb + rc) / 3;
      var g = (ga + gb + gc) / 3;
      var bl = (ba + bb + bc) / 3;
      // Dark cool glass panels (blue/violet), skip foliage and bright concrete.
      if (bl < 0.08 || bl > 0.58) continue;
      if (bl < r + 0.03) continue;
      if (g > bl + 0.03) continue;
      if (g > 0.45) continue;
      a.fromBufferAttribute(pos, ia);
      b.fromBufferAttribute(pos, ib);
      c.fromBufferAttribute(pos, ic);
      ab.subVectors(b, a);
      ac.subVectors(c, a);
      faceN.crossVectors(ab, ac);
      if (faceN.lengthSq() < 1e-10) continue;
      faceN.normalize();
      // Solar arrays face mostly upward / sunward.
      if (faceN.y < 0.18) continue;
      positions.push(a.x, a.y, a.z, b.x, b.y, b.z, c.x, c.y, c.z);
      if (nrm) {
        normals.push(
          nrm.getX(ia),
          nrm.getY(ia),
          nrm.getZ(ia),
          nrm.getX(ib),
          nrm.getY(ib),
          nrm.getZ(ib),
          nrm.getX(ic),
          nrm.getY(ic),
          nrm.getZ(ic)
        );
      } else {
        normals.push(
          faceN.x,
          faceN.y,
          faceN.z,
          faceN.x,
          faceN.y,
          faceN.z,
          faceN.x,
          faceN.y,
          faceN.z
        );
      }
      colors.push(ra, ga, ba, rb, gb, bb, rc, gc, bc);
    }
    if (positions.length < 36) return null;
    var solarGeo = new THREE.BufferGeometry();
    solarGeo.setAttribute(
      "position",
      new THREE.Float32BufferAttribute(positions, 3)
    );
    solarGeo.setAttribute(
      "normal",
      new THREE.Float32BufferAttribute(normals, 3)
    );
    solarGeo.setAttribute("color", new THREE.Float32BufferAttribute(colors, 3));
    var solarMat = new THREE.MeshPhysicalMaterial({
      color: 0xd7e6f5,
      vertexColors: true,
      metalness: 0.92,
      roughness: 0.08,
      envMapIntensity: 2.6,
      clearcoat: 0.8,
      clearcoatRoughness: 0.1,
      polygonOffset: true,
      polygonOffsetFactor: -2,
      polygonOffsetUnits: -2,
    });
    var solar = new THREE.Mesh(solarGeo, solarMat);
    solar.name = (mesh.name || "Mesh") + "_SolarReflect";
    solar.castShadow = false;
    solar.receiveShadow = true;
    solar.renderOrder = 1;
    mesh.add(solar);
    return solar;
  }

  function prepareMeshes(root) {
    root.traverse(function (child) {
      if (!child.isMesh) return;
      if ((child.name || "").indexOf("_SolarReflect") !== -1) return;
      child.castShadow = true;
      child.receiveShadow = true;
      var meshName = child.name || "";
      var mats = Array.isArray(child.material) ? child.material : [child.material];
      mats.forEach(function (mat) {
        if (!mat) return;
        mat.envMapIntensity = 0.16;
        if (child.geometry && child.geometry.getAttribute("color")) {
          mat.vertexColors = true;
          if (mat.color) mat.color.setRGB(1, 1, 1);
        } else if (mat.color && !mat.map) {
          var hsl = { h: 0, s: 0, l: 0 };
          mat.color.getHSL(hsl);
          mat.color.setHSL(
            hsl.h,
            Math.min(1, hsl.s * 1.35 + 0.05),
            Math.min(0.92, Math.max(0.04, hsl.l * 0.94))
          );
        }
        if (mat.map) {
          mat.map.colorSpace = THREE.SRGBColorSpace;
          if (mat.transparent || mat.alphaTest > 0) {
            mat.alphaTest = Math.max(mat.alphaTest || 0, 0.35);
            mat.transparent = false;
            mat.depthWrite = true;
          }
        }
        var name = mat.name || "";
        if (/Glass|Water|Solar|CDT/.test(name)) {
          mat.metalness = 0.55;
          mat.roughness = 0.2;
          mat.envMapIntensity = 0.85;
        }
        if (mat.map && mat.map.colorSpace !== THREE.SRGBColorSpace) {
          mat.map.colorSpace = THREE.SRGBColorSpace;
        }
      });
      if (
        meshName.indexOf("Buildings_") === 0 ||
        meshName.indexOf("Elements_") === 0
      ) {
        extractSolarPanelMesh(child);
      }
    });
  }

  var loader = new GLTFLoader();
  var dracoLoader = new DRACOLoader();
  dracoLoader.setDecoderPath("https://unpkg.com/three@0.170.0/examples/jsm/libs/draco/gltf/");
  loader.setDRACOLoader(dracoLoader);
  setStatus("Loading digital twin…");
  loader.load(
    "models/low-poly-city-lite.glb?v=turbineOnly",
    function (gltf) {
      while (twinRoot.children.length) twinRoot.remove(twinRoot.children[0]);
      var model = gltf.scene;
      model.userData.keepSourceColors = true;
      prepareMeshes(model);
      twinRoot.add(model);
      collectAnimTargets(twinRoot);
      frameObject(twinRoot);
      collectMotion(twinRoot);
      setupNightFX(twinRoot);
      applyMode(activeMode);
      if (statusEl) statusEl.hidden = true;
      canvas.classList.add("is-ready");
    },
    undefined,
    function () {
      setStatus("3D preview unavailable");
    }
  );

  function resize() {
    var stage = canvas.parentElement;
    var hero = stage && stage.parentElement;
    var stacked = window.matchMedia("(max-width: 980px)").matches;
    var w;
    var h;
    if (stacked && stage) {
      stage.style.width = "";
      stage.style.height = "";
      w = stage.clientWidth || window.innerWidth || 1;
      h = stage.clientHeight || Math.round(window.innerHeight * 0.52);
    } else {
      w = (hero && hero.clientWidth) || window.innerWidth || 1;
      h = (hero && hero.clientHeight) || window.innerHeight || 1;
      if (stage) {
        stage.style.width = w + "px";
        stage.style.height = h + "px";
      }
    }
    canvas.style.width = w + "px";
    canvas.style.height = h + "px";
    renderer.setSize(w, h, false);
    camera.aspect = w / Math.max(h, 1);
    camera.updateProjectionMatrix();
    placeCamera();
  }

  resize();
  window.addEventListener("resize", resize);

  var clock = new THREE.Clock();
  var rotors = [];
  var rain = null;
  var streetLamps = [];
  var lampMats = [];
  var hemi = scene.children.filter(function (child) {
    return child.isHemisphereLight;
  })[0];

  function mulberry32(seed) {
    var a = seed >>> 0;
    return function () {
      a = (a + 0x6d2b79f5) >>> 0;
      var t = a;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function clusterLampPositions(mesh, cell) {
    mesh.updateMatrixWorld(true);
    var pos = mesh.geometry.getAttribute("position");
    if (!pos) return [];
    var v = new THREE.Vector3();
    var buckets = {};
    var i;
    for (i = 0; i < pos.count; i++) {
      v.fromBufferAttribute(pos, i).applyMatrix4(mesh.matrixWorld);
      var key =
        Math.round(v.x / cell) +
        ":" +
        Math.round(v.z / cell) +
        ":" +
        Math.round(v.y / (cell * 0.5));
      if (!buckets[key]) buckets[key] = { x: 0, y: 0, z: 0, n: 0 };
      buckets[key].x += v.x;
      buckets[key].y += v.y;
      buckets[key].z += v.z;
      buckets[key].n += 1;
    }
    return Object.keys(buckets).map(function (key) {
      var b = buckets[key];
      return new THREE.Vector3(b.x / b.n, b.y / b.n, b.z / b.n);
    });
  }

  function setupNightFX(root) {
    streetLamps.forEach(function (entry) {
      scene.remove(entry.light);
      if (entry.light.dispose) entry.light.dispose();
    });
    streetLamps = [];
    lampMats = [];

    var rand = mulberry32(20261218);
    var lampMesh = null;
    root.traverse(function (child) {
      if (!child.isMesh) return;
      if ((child.name || "").indexOf("Light_Light") === 0) lampMesh = child;
    });

    if (lampMesh) {
      var mats = Array.isArray(lampMesh.material)
        ? lampMesh.material
        : [lampMesh.material];
      mats.forEach(function (mat) {
        if (!mat) return;
        var clone = mat.clone();
        clone.emissive = new THREE.Color(0xffe2a8);
        clone.emissiveIntensity = 0;
        lampMats.push(clone);
      });
      lampMesh.material = mats.length > 1 ? lampMats.slice() : lampMats[0];

      var spots = clusterLampPositions(lampMesh, 0.55);
      var order = spots
        .map(function (p) {
          return { p: p, r: rand() };
        })
        .sort(function (a, b) {
          return a.r - b.r;
        });
      var take = Math.min(36, order.length);
      var i;
      for (i = 0; i < take; i++) {
        var warm = rand() > 0.35;
        var light = new THREE.PointLight(
          warm ? 0xffd7a0 : 0xcfe6ff,
          0,
          2.4 + rand() * 1.1,
          2
        );
        light.position.copy(order[i].p);
        light.castShadow = false;
        scene.add(light);
        streetLamps.push({
          light: light,
          peak: 0.55 + rand() * 0.85,
        });
      }
    }
  }

  // Shaft = thinnest local extent of the three-blade rotor (plane normal).
  function shaftAxisFromGeometry(geometry) {
    var pos = geometry.getAttribute("position");
    if (!pos || !pos.count) return new THREE.Vector3(1, 0, 0);
    var mean = new THREE.Vector3();
    var i;
    for (i = 0; i < pos.count; i++) {
      mean.x += pos.getX(i);
      mean.y += pos.getY(i);
      mean.z += pos.getZ(i);
    }
    mean.multiplyScalar(1 / pos.count);

    var cxx = 0;
    var cxy = 0;
    var cxz = 0;
    var cyy = 0;
    var cyz = 0;
    var czz = 0;
    var x;
    var y;
    var z;
    for (i = 0; i < pos.count; i++) {
      x = pos.getX(i) - mean.x;
      y = pos.getY(i) - mean.y;
      z = pos.getZ(i) - mean.z;
      cxx += x * x;
      cxy += x * y;
      cxz += x * z;
      cyy += y * y;
      cyz += y * z;
      czz += z * z;
    }
    var inv = 1 / pos.count;
    cxx *= inv;
    cxy *= inv;
    cxz *= inv;
    cyy *= inv;
    cyz *= inv;
    czz *= inv;

    // Power iteration on (trace*I - C) → eigenvector of smallest eigenvalue.
    var tr = cxx + cyy + czz;
    var ax = new THREE.Vector3(1, 0.15, 0.07);
    var bx = new THREE.Vector3();
    for (i = 0; i < 24; i++) {
      bx.set(
        (tr - cxx) * ax.x - cxy * ax.y - cxz * ax.z,
        -cxy * ax.x + (tr - cyy) * ax.y - cyz * ax.z,
        -cxz * ax.x - cyz * ax.y + (tr - czz) * ax.z
      );
      if (bx.lengthSq() < 1e-12) break;
      ax.copy(bx).normalize();
    }
    if (ax.x < 0) ax.negate();
    return ax;
  }

  function collectMotion(root) {
    rotors = [];
    root.updateMatrixWorld(true);
    root.traverse(function (child) {
      if (!child.isMesh) return;
      var name = child.name || "";
      if (name.indexOf("TurbineRotor") === 0) {
        rotors.push({
          mesh: child,
          axis: shaftAxisFromGeometry(child.geometry),
          speed: 1.15 + (rotors.length % 4) * 0.1,
        });
      }
    });
    if (!rain) {
      var count = 700;
      var positions = new Float32Array(count * 3);
      for (var i = 0; i < count; i++) {
        positions[i * 3] = (Math.random() - 0.5) * 16;
        positions[i * 3 + 1] = Math.random() * 10;
        positions[i * 3 + 2] = (Math.random() - 0.5) * 16;
      }
      var rainGeo = new THREE.BufferGeometry();
      rainGeo.setAttribute("position", new THREE.BufferAttribute(positions, 3));
      rain = new THREE.Points(
        rainGeo,
        new THREE.PointsMaterial({
          color: 0xc5d7e6,
          size: 0.045,
          transparent: true,
          opacity: 0,
          depthWrite: false,
        })
      );
      rain.visible = false;
      scene.add(rain);
    }
  }

  function climateAt(t) {
    var cycle = (t % 36) / 36;
    var night = 0;
    if (cycle > 0.46 && cycle < 0.58) night = (cycle - 0.46) / 0.12;
    else if (cycle >= 0.58 && cycle < 0.84) night = 1;
    else if (cycle >= 0.84) night = 1 - (cycle - 0.84) / 0.16;
    var rainAmt = 0;
    if (cycle > 0.2 && cycle < 0.26) rainAmt = (cycle - 0.2) / 0.06;
    else if (cycle >= 0.26 && cycle < 0.38) rainAmt = 1;
    else if (cycle > 0.38 && cycle < 0.44) rainAmt = 1 - (cycle - 0.38) / 0.06;
    return { night: night, rain: rainAmt };
  }

  function applyClimate(t, dt) {
    var climate = reduce ? { night: 0, rain: 0 } : climateAt(t);
    var night = climate.night;
    scene.background.copy(dayBgScratch).lerp(nightBgScratch, night);
    scene.fog.color.copy(scene.background);
    // Dim the key sun hard at night so local lamps / windows read clearly.
    keyLight.intensity = 2.65 * (1 - night * 0.94);
    keyLight.color.setHex(night > 0.55 ? 0x8aa4c4 : 0xfff1d6);
    if (hemi) hemi.intensity = 0.26 * (1 - night * 0.7);
    rim.intensity = 0.42 * (1 - night * 0.35) + night * 0.18;
    scene.environmentIntensity = 0.42 * (1 - night * 0.85);

    var lampOn = Math.max(0, (night - 0.15) / 0.85);
    streetLamps.forEach(function (entry) {
      entry.light.intensity = entry.peak * lampOn;
    });
    lampMats.forEach(function (mat) {
      mat.emissiveIntensity = 1.8 * lampOn;
    });

    if (rain) {
      rain.visible = climate.rain > 0.02;
      rain.material.opacity = climate.rain * 0.7;
      rain.position.copy(fitCenter);
      if (rain.visible) {
        var attr = rain.geometry.getAttribute("position");
        for (var i = 0; i < attr.count; i++) {
          var y = attr.getY(i) - dt * (4.2 + (i % 5) * 0.35);
          if (y < -1) y = 9;
          attr.setY(i, y);
        }
        attr.needsUpdate = true;
      }
    }
  }

  function stepMotion(dt) {
    if (reduce) return;
    rotors.forEach(function (rotor) {
      rotor.mesh.rotateOnAxis(rotor.axis, rotor.speed * dt);
    });
  }

  var running = false;
  var rafId = 0;

  function tick() {
    if (!running) return;
    var dt = Math.min(clock.getDelta(), 0.05);
    var t = clock.elapsedTime;
    yaw += (targetYaw - yaw) * (reduce ? 1 : 0.07);
    stepMotion(dt);
    applyClimate(t, dt);
    applyCamera();
    renderer.render(scene, camera);
    rafId = requestAnimationFrame(tick);
  }

  function setRunning(on) {
    if (on === running) return;
    running = on;
    if (on) {
      clock.getDelta();
      rafId = requestAnimationFrame(tick);
    } else if (rafId) {
      cancelAnimationFrame(rafId);
      rafId = 0;
    }
  }

  var heroEl = canvas.closest(".hero-3d") || canvas;
  if ("IntersectionObserver" in window) {
    new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          setRunning(entry.isIntersecting);
        });
      },
      { rootMargin: "120px 0px", threshold: 0 }
    ).observe(heroEl);
  } else {
    setRunning(true);
  }

  document.addEventListener("visibilitychange", function () {
    if (document.hidden) {
      setRunning(false);
    } else if (heroEl.getBoundingClientRect().bottom > 0 && heroEl.getBoundingClientRect().top < window.innerHeight) {
      setRunning(true);
    }
  });

  if (!reduce) {
    window.addEventListener(
      "pointermove",
      function (event) {
        if (!running) return;
        var nx = (event.clientX / Math.max(window.innerWidth, 1)) * 2 - 1;
        targetYaw = THREE.MathUtils.clamp(nx, -1, 1) * maxYaw;
      },
      { passive: true }
    );
    window.addEventListener("pointerleave", function () {
      targetYaw = 0;
    });
  }
})();
