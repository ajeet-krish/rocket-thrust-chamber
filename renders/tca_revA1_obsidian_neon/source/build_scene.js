// LPBF Gunmetal + Stealth-Red scene builder for the locked Rev A.1 TCA.
// Run through Baku: ba --session tca_render script build_scene.js --params '{"scene":"hero"}'
// Reads derived triangle buffers from ./mesh (built by scripts/prep_tca_render_meshes.py).

const P = (typeof params !== 'undefined' && params) ? params : {};
const SCENE = P.scene || 'hero';
const SAVE = P.save || '';
const RAD = Math.PI / 180;
const FLOOR_Z = -0.4881064; // nozzle exit plane rests on the studio floor

C.scene.name = 'TCA_' + SCENE;
const coll = C.scene.collection;

// ---------------------------------------------------------------- utilities
const MESH = {};
for (const m of JSON.parse(fs.read('mesh/manifest.json'))) MESH[m.name] = m;

function orb(target, azDeg, elDeg, dist) {
  const a = azDeg * RAD, e = elDeg * RAD;
  return [
    target[0] + dist * Math.cos(e) * Math.cos(a),
    target[1] + dist * Math.cos(e) * Math.sin(a),
    target[2] + dist * Math.sin(e),
  ];
}

function aim(ob, loc, target) {
  ob.location = loc;
  const d = new Vector(target).sub(new Vector(loc));
  ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler();
}

function tryset(ob, key, val) {
  try { ob[key] = val; } catch (e) { /* optional property */ }
}

function hexlin(h) {
  const n = parseInt(h.slice(1), 16);
  const raw = [(n >> 16) & 255, (n >> 8) & 255, n & 255].map(v => v / 255);
  return raw.map(v => (v <= 0.04045) ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4));
}

// Color temperatures (linear RGB): 5500K neutral white, 6500K cool white, 3800K warm.
const K5500 = [1.0, 0.948, 0.882];
const K6500 = [0.86, 0.92, 1.0];
const K3800 = [1.0, 0.725, 0.505];

// ---------------------------------------------------------------- mesh objects
async function addMeshObject(objName, meshName, mat, opt = {}) {
  const e = MESH[meshName];
  if (!e) throw new Error('unknown mesh ' + meshName);
  const me = D.meshes.new(objName);
  const ob = D.objects.new(objName, me);
  coll.objects.link(ob);
  const b = fs.read_bytes('mesh/' + e.file);
  const pos = new Float32Array(b.buffer, b.byteOffset, e.n_verts * 3);
  const idx = new Uint32Array(b.buffer, b.byteOffset + e.n_verts * 12, e.n_tris * 3);
  const sizes = new Int32Array(e.n_tris);
  sizes.fill(3);
  await ba.bulk.mesh_upload({
    object: ob.name, positions: pos, face_vertices: idx, face_sizes: sizes, smooth: true,
  });
  me.materials.append(mat);
  me.set_sharp_from_angle({ angle: (opt.sharp ?? 38) * RAD });
  if (opt.loc) ob.location = opt.loc;
  if (opt.rotZ) ob.rotation_euler[2] = opt.rotZ;
  return ob;
}

// ---------------------------------------------------------------- materials
function makeSurface(name, s) {
  const mat = D.materials.new(name);
  mat.use_nodes = true;
  const nt = mat.node_tree;
  const bsdf = nt.nodes.get('Principled BSDF');
  const inp = (n) => bsdf.inputs.get(n);
  const base = hexlin(s.hex);
  inp('Base Color').default_value = [base[0], base[1], base[2], 1];
  inp('Metallic').default_value = s.metal ?? 1.0;
  inp('Roughness').default_value = s.rough ?? 0.4;
  inp('Specular IOR Level').default_value = s.spec ?? 0.5;
  if (s.aniso) {
    inp('Anisotropic').default_value = s.aniso;
    inp('Anisotropic Rotation').default_value = s.anisoRot ?? 0.0;
    if (s.tangent === 'radialZ') {
      const t = nt.nodes.new('ShaderNodeTangent');
      tryset(t, 'direction_type', 'RADIAL');
      tryset(t, 'axis', 'Z');
      nt.links.new(t.outputs.get('Tangent'), inp('Tangent'));
    }
  }
  if (s.bump) {
    const tc = nt.nodes.new('ShaderNodeTexCoord');
    const n = nt.nodes.new('ShaderNodeTexNoise');
    n.inputs.get('Scale').default_value = s.bump.scale;
    n.inputs.get('Detail').default_value = s.bump.detail ?? 3;
    n.inputs.get('Roughness').default_value = s.bump.rough ?? 0.55;
    nt.links.new(tc.outputs.get('Object'), n.inputs.get('Vector'));
    const bump = nt.nodes.new('ShaderNodeBump');
    bump.inputs.get('Strength').default_value = s.bump.strength;
    bump.inputs.get('Distance').default_value = s.bump.distance ?? 0.0004;
    nt.links.new(n.outputs[0], bump.inputs.get('Height'));
    nt.links.new(bump.outputs.get('Normal'), inp('Normal'));
  }
  return mat;
}

// TIG weld heat tint on the two collar beads: amber core, straw, faint violet edges.
function makeWeldMat() {
  const mat = D.materials.new('M_TIG_Weld_HeatTint');
  mat.use_nodes = true;
  const nt = mat.node_tree;
  const bsdf = nt.nodes.get('Principled BSDF');
  bsdf.inputs.get('Metallic').default_value = 1.0;
  bsdf.inputs.get('Roughness').default_value = 0.24;
  const geo = nt.nodes.new('ShaderNodeNewGeometry');
  const sep = nt.nodes.new('ShaderNodeSeparateXYZ');
  nt.links.new(geo.outputs.get('Position'), sep.inputs.get('Vector'));
  const z = sep.outputs.get('Z');
  const mk = (op, b) => {
    const m = nt.nodes.new('ShaderNodeMath');
    m.operation = op;
    nt.links.new(z, m.inputs[0]);
    m.inputs[1].default_value = b;
    return m;
  };
  const d1 = mk('SUBTRACT', 0.03970);
  const d2 = mk('SUBTRACT', 0.08530);
  const a1 = nt.nodes.new('ShaderNodeMath'); a1.operation = 'ABSOLUTE'; nt.links.new(d1.outputs[0], a1.inputs[0]);
  const a2 = nt.nodes.new('ShaderNodeMath'); a2.operation = 'ABSOLUTE'; nt.links.new(d2.outputs[0], a2.inputs[0]);
  const mn = nt.nodes.new('ShaderNodeMath'); mn.operation = 'MINIMUM'; nt.links.new(a1.outputs[0], mn.inputs[0]); nt.links.new(a2.outputs[0], mn.inputs[1]);
  const mr = nt.nodes.new('ShaderNodeMapRange');
  mr.clamp = true;
  mr.inputs.get('From Min').default_value = 0.0;
  mr.inputs.get('From Max').default_value = 0.0016;
  mr.inputs.get('To Min').default_value = 0.0;
  mr.inputs.get('To Max').default_value = 1.0;
  nt.links.new(mn.outputs[0], mr.inputs.get('Value'));
  const ramp = nt.nodes.new('ShaderNodeValToRGB');
  const el = ramp.color_ramp.elements;
  const cAmber = hexlin('#b86b3a'), cStraw = hexlin('#d4b475'), cViolet = hexlin('#5a4b78');
  el[0].position = 0.0; el[0].color = [cAmber[0], cAmber[1], cAmber[2], 1];
  el[1].position = 1.0; el[1].color = [cViolet[0], cViolet[1], cViolet[2], 1];
  const eMid = el.new(0.40); eMid.color = [cStraw[0], cStraw[1], cStraw[2], 1];
  nt.links.new(mr.outputs.get('Result'), ramp.inputs.get('Factor'));
  nt.links.new(ramp.outputs.get('Color'), bsdf.inputs.get('Base Color'));
  return mat;
}

const MAT = {
  // GRCop-42 internal liner: deep aerospace rose-copper
  copper: makeSurface('M_GRCop42_SatinCopper', {
    hex: '#c46d45', metal: 0.96, rough: 0.25, aniso: 0.22, tangent: 'radialZ',
  }),
  copper_cut: makeSurface('M_GRCop42_Cut', {
    hex: '#cf7a52', metal: 0.96, rough: 0.27, aniso: 0.18, tangent: 'radialZ',
  }),
  // Inconel 625 jacket: raw LPBF gunmetal + CNC-machined interfaces
  inconel: makeSurface('M_Inconel625_LPBF_Gunmetal', {
    hex: '#363b42', metal: 0.85, rough: 0.55,
    bump: { scale: 800, detail: 3, rough: 0.60, strength: 0.04, distance: 0.0005 },
  }),
  inconel_machined: makeSurface('M_Inconel625_CNC_Machined', {
    hex: '#b8c0c8', metal: 0.92, rough: 0.22,
  }),
  inconel_cut: makeSurface('M_Inconel625_Cut', {
    hex: '#b8c0c8', metal: 0.92, rough: 0.28,
  }),
  // 316L polished stainless (transfer tubes, reducer cap, lower flange, baffle)
  steel: makeSurface('M_316L_Polished', {
    hex: '#d6dce2', metal: 0.96, rough: 0.16,
  }),
  // Injector dome / faceplate: slight brushed anisotropy
  steel_aniso: makeSurface('M_316L_Polished_Brushed', {
    hex: '#d6dce2', metal: 0.96, rough: 0.16, aniso: 0.25, tangent: 'radialZ',
  }),
  steel316_cut: makeSurface('M_316L_Cut', {
    hex: '#d6dce2', metal: 0.96, rough: 0.20,
  }),
  // Bellows: mirror-bright stainless
  bellows: makeSurface('M_316L_Bellows', {
    hex: '#e2e7ed', metal: 0.98, rough: 0.10,
  }),
  // Stealth-red anodized accent hardware (clamp rings, union collar, P-clamp ring)
  crimson: makeSurface('M_Anodized_Crimson_StealthRed', {
    hex: '#9e1318', metal: 0.85, rough: 0.26,
  }),
  // Matte charcoal elastomer (P-clamp cushion) and EPDM seals
  elastomer: makeSurface('M_EPDM_Charcoal_Cushion', {
    hex: '#1c1f24', metal: 0.0, rough: 0.82, spec: 0.30,
  }),
  epdm: makeSurface('M_EPDM_Seal', {
    hex: '#16181c', metal: 0.0, rough: 0.70, spec: 0.30,
  }),
  epdm_cut: makeSurface('M_EPDM_Cut', {
    hex: '#1c1f24', metal: 0.0, rough: 0.75, spec: 0.30,
  }),
  // Black-oxide hardware
  black_oxide: makeSurface('M_BlackOxide_Steel', {
    hex: '#1c1f24', metal: 0.82, rough: 0.42,
  }),
  black_oxide_arm: makeSurface('M_BlackOxide_BracketArm', {
    hex: '#20242a', metal: 0.80, rough: 0.42,
  }),
  // Fiber-laser annealed part marking: dark flush etch
  etch: makeSurface('M_LaserAnneal_Marking', {
    hex: '#262a30', metal: 0.65, rough: 0.32,
    bump: { scale: 4000, detail: 2, rough: 0.5, strength: 0.02, distance: 0.0002 },
  }),
  weld: makeWeldMat(),
};

// ---------------------------------------------------------------- studio cove
function makeCoveMat() {
  const mat = D.materials.new('M_Graphite_Cyclorama');
  mat.use_nodes = true;
  const nt = mat.node_tree;
  const bsdf = nt.nodes.get('Principled BSDF');
  const base = hexlin('#111419');
  bsdf.inputs.get('Base Color').default_value = [base[0], base[1], base[2], 1];
  bsdf.inputs.get('Roughness').default_value = 0.58;
  bsdf.inputs.get('Specular IOR Level').default_value = 0.18;
  bsdf.inputs.get('Metallic').default_value = 0.0;
  return mat;
}

async function buildStudio(azCam) {
  // 32 m wide seamless cyclorama, graphite cove wall faces away from camera
  const R = 1.6, W = 16.0;
  const prof = [];
  for (let i = 0; i <= 8; i++) prof.push([-11.0 + 12.6 * i / 8, 0.0]);
  for (let i = 1; i <= 28; i++) {
    const t = -Math.PI / 2 + (Math.PI / 2) * i / 28;
    prof.push([R + R * Math.cos(t), R + R * Math.sin(t)]);
  }
  for (let i = 1; i <= 6; i++) prof.push([2 * R, R + (12.0 - R) * i / 6]);
  const nx = 16, np = prof.length;
  const pts = [], faces = [];
  for (let ix = 0; ix <= nx; ix++) {
    const x = -W + 2 * W * ix / nx;
    for (const [y, z] of prof) pts.push([x, y, z]);
  }
  for (let ix = 0; ix < nx; ix++) {
    for (let ip = 0; ip < np - 1; ip++) {
      const a = ix * np + ip, b = (ix + 1) * np + ip, c = a + 1, d = b + 1;
      faces.push(a, c, b, b, c, d);
    }
  }
  const me = D.meshes.new('Studio_Cyclorama');
  const ob = D.objects.new('Studio_Cyclorama', me);
  coll.objects.link(ob);
  const pos = new Float32Array(pts.length * 3);
  for (let i = 0; i < pts.length; i++) { pos[i * 3] = pts[i][0]; pos[i * 3 + 1] = pts[i][1]; pos[i * 3 + 2] = pts[i][2]; }
  const idx = new Uint32Array(faces);
  const sizes = new Int32Array(faces.length / 3);
  sizes.fill(3);
  await ba.bulk.mesh_upload({ object: ob.name, positions: pos, face_vertices: idx, face_sizes: sizes, smooth: true });
  me.materials.append(makeCoveMat());
  me.set_sharp_from_angle({ angle: 70 * RAD });
  ob.location = [0, 0, FLOOR_Z];
  ob.rotation_euler[2] = (azCam + 90.0) * RAD;

  // world: near-black neutral ambient
  const world = D.worlds.new('World_Studio');
  C.scene.world = world;
  world.use_nodes = true;
  const bg = world.node_tree.nodes.get('Background');
  bg.inputs.get('Color').default_value = [0.0025, 0.0027, 0.003, 1];
  bg.inputs.get('Strength').default_value = 1.0;
  return ob;
}

function addArea(name, loc, target, opt) {
  const ld = D.lights.new(name, 'AREA');
  ld.shape = 'RECTANGLE';
  ld.size = opt.w;
  ld.size_y = opt.h;
  ld.energy = opt.power;
  ld.color = [opt.color[0], opt.color[1], opt.color[2]];
  if (opt.spread) { try { ld.spread = opt.spread * RAD; } catch (e) {} }
  const ob = D.objects.new(name, ld);
  coll.objects.link(ob);
  aim(ob, loc, target);
  return ob;
}

let SCENE_EXPOSURE = 0.0;

function buildLights(cfg) {
  const az = cfg.azCam, at = cfg.focus, k = cfg.k ?? 1.0, e = cfg.e ?? 1.0;
  const keyMul = cfg.keyMul ?? 1.0;
  const keyW = cfg.keyW ?? 3.0, keyH = cfg.keyH ?? 4.0;
  const keyAz = cfg.keyAz ?? 30.0, keyEl = cfg.keyEl ?? 42.0, keyDist = cfg.keyDist ?? 2.6;
  const keySpread = cfg.keySpread ?? 170;
  const topMul = cfg.topMul ?? 1.0, fillMul = cfg.fillMul ?? 1.0;
  const rimMul = cfg.rimMul ?? 1.0, warmMul = cfg.warmMul ?? 1.0;
  SCENE_EXPOSURE = cfg.exposure ?? 0.0;
  // Engine-only receiver collection keeps the edge and warm rims off the cyclorama.
  let eng = null;
  try { eng = D.collections.get('LL_Engine'); } catch (e1) { eng = null; }
  if (!eng) {
    eng = D.collections.new('LL_Engine');
    for (const ob of Array.from(C.scene.objects)) {
      if (ob.type === 'MESH' && ob.name !== 'Studio_Cyclorama') eng.objects.link(ob);
    }
  }
  const link = (ob) => { try { ob.light_linking.receiver_collection = eng; } catch (e2) {} };

  // Neutral-white 5500K large softbox key: low peak radiance keeps polished highlights unclipped
  addArea('L_Key_Softbox', orb(at, az + keyAz, keyEl, keyDist * k), at,
    { w: keyW * k, h: keyH * k, power: 300 * e * keyMul, color: K5500, spread: keySpread });
  // Soft overhead strip for top form and background falloff
  addArea('L_Top_Strip', orb(at, az + 4, 62, 2.1 * k), at,
    { w: 0.50 * k, h: 2.2 * Math.min(k, 1.6), power: 26 * e * topMul, color: K5500, spread: 170 });
  // Low neutral front fill (lights engine and cyclorama)
  addArea('L_Fill_Front', orb(at, az - 42, 6, 3.0 * k), at,
    { w: 3.0 * k, h: 3.0 * k, power: 30 * e * fillMul, color: [0.90, 0.94, 1.0], spread: 175 });
  // Crisp cool-white 6500K edge rims on the stainless and Inconel profile
  link(addArea('L_EdgeRim_Cool_L', orb(at, az + 152, 24, 1.65 * k), at,
    { w: 0.55 * k, h: 1.8 * k, power: 30 * e * rimMul, color: K6500, spread: 165 }));
  link(addArea('L_EdgeRim_Cool_R', orb(at, az - 150, 18, 1.65 * k), at,
    { w: 0.55 * k, h: 1.6 * k, power: 26 * e * rimMul, color: K6500, spread: 165 }));
  // Restrained warm 3800K fill rim for the GRCop-42 copper and TIG heat tint
  link(addArea('L_WarmRim_Fill', orb(at, az - 106, 2, 1.7 * k), at,
    { w: 0.80 * k, h: 1.05 * k, power: 22 * e * warmMul, color: K3800, spread: 160 }));
}

// ---------------------------------------------------------------- erupt props
const BOLT_AZ = [];
for (let k = 0; k < 12; k++) BOLT_AZ.push(k * 30.0);

async function addBolts(azList, zBearing, prefix = 'Bolt') {
  let prototype = null;
  const out = [];
  for (let i = 0; i < azList.length; i++) {
    const az = azList[i] * RAD;
    const x = 0.081 * Math.cos(az), y = 0.081 * Math.sin(az);
    if (!prototype) {
      prototype = await addMeshObject(prefix + '_00_M8', 'M8_SHCS_Bolt', MAT.black_oxide, { loc: [x, y, zBearing], rotZ: az, sharp: 32 });
      out.push(prototype);
    } else {
      const ob = D.objects.new(prefix + '_' + String(i).padStart(2, '0') + '_M8', prototype.data);
      coll.objects.link(ob);
      ob.location = [x, y, zBearing];
      ob.rotation_euler[2] = az;
      out.push(ob);
    }
  }
  return out;
}

async function addEtch(azCenterDeg, zCenter) {
  // Fiber-laser annealed part marking: 'Ajeet Krishnasamy' flush on the Ø186 flange rim.
  return await addMeshObject('FlangeEtch_Ajeet', 'Etch_Flange_Ajeet', MAT.etch, {
    loc: [0, 0, zCenter], rotZ: azCenterDeg * RAD, sharp: 60,
  });
}

// ---------------------------------------------------------------- camera
function addCamera(spec) {
  const cd = D.cameras.new('Camera');
  cd.lens = spec.lens;
  cd.sensor_fit = 'VERTICAL';
  cd.sensor_height = 36.0;
  cd.clip_start = 0.02;
  cd.clip_end = 80.0;
  const cam = D.objects.new('Camera', cd);
  coll.objects.link(cam);
  const loc = spec.loc || orb(spec.target, spec.az, spec.el, spec.dist);
  aim(cam, loc, spec.target);
  if (spec.fstop) {
    cd.dof.use_dof = true;
    cd.dof.aperture_fstop = spec.fstop;
    cd.dof.aperture_blades = 9;
    if (spec.focusPoint) {
      const d = new Vector(spec.focusPoint).sub(new Vector(loc));
      cd.dof.focus_distance = d.length;
    } else {
      cd.dof.focus_distance = spec.dist;
    }
  } else {
    cd.dof.use_dof = false;
  }
  C.scene.camera = cam;
  return cam;
}

// ---------------------------------------------------------------- render config
function setupRender() {
  const sc = C.scene;
  sc.render.engine = 'CYCLES';
  sc.cycles.device = 'GPU';
  sc.cycles.samples = 256;
  sc.cycles.use_adaptive_sampling = true;
  sc.cycles.adaptive_threshold = 0.015;
  sc.cycles.adaptive_min_samples = 24;
  sc.cycles.use_denoising = true;
  sc.cycles.denoiser = 'OPENIMAGEDENOISE';
  tryset(sc.cycles, 'denoising_input_passes', 'RGB_ALBEDO_NORMAL');
  tryset(sc.cycles, 'denoising_prefilter', 'ACCURATE');
  sc.cycles.max_bounces = 8;
  sc.cycles.diffuse_bounces = 4;
  sc.cycles.glossy_bounces = 6;
  sc.cycles.transmission_bounces = 6;
  sc.cycles.transparent_max_bounces = 8;
  sc.cycles.sample_clamp_indirect = 3.0;
  sc.cycles.caustics_reflective = false;
  sc.cycles.caustics_refractive = false;
  sc.render.resolution_x = 2400;
  sc.render.resolution_y = 3000;
  sc.render.resolution_percentage = 100;
  sc.render.image_settings.file_format = 'PNG';
  sc.render.image_settings.color_mode = 'RGB';
  sc.render.image_settings.color_depth = '8';
  sc.render.image_settings.compression = 20;
  sc.render.film_transparent = false;
  sc.render.filter_size = 1.5;
  sc.view_settings.view_transform = 'AgX';
  sc.view_settings.look = 'AgX - Medium High Contrast';
  sc.view_settings.exposure = SCENE_EXPOSURE;
  sc.view_settings.gamma = 1.0;
  sc.render.use_persistent_data = true;
}

// ---------------------------------------------------------------- scene builders
const FULL_BODIES = [
  ['Liner_GRCop42', 'copper'],
  ['Jacket_Inconel625', 'inconel'],
  ['Jacket_CNC_Machined', 'inconel_machined'],
  ['TransferBracket_Ring', 'crimson'],
  ['TransferBracket_ArmShoe', 'black_oxide_arm'],
  ['TransferUpperCap_316L', 'steel'],
  ['TransferUpperClamp_316L', 'crimson'],
  ['TransferLowerCollar_316L', 'crimson'],
  ['TransferLowerFlange_316L', 'steel'],
  ['TransferBellows_316L', 'bellows'],
  ['TransferTubeUpper_316L', 'steel'],
  ['TransferTubeLower_316L', 'steel'],
  ['injector_dome', 'steel_aniso'],
  ['injector_faceplate', 'steel_aniso'],
  ['baffle_plate', 'steel'],
  ['oring_upper', 'epdm'],
  ['oring_lower', 'epdm'],
];

async function buildHero() {
  const azCam = -62.0;
  for (const [name, m] of FULL_BODIES) await addMeshObject('Hero_' + name, name, MAT[m], { sharp: 36 });
  await addBolts(BOLT_AZ, 0.018);
  await addMeshObject('Hero_PClamp_Cushion', 'PClamp_RubberLiner', MAT.elastomer, { sharp: 50 });
  await addMeshObject('Hero_WeldBeads', 'Weld_Beads', MAT.weld, { sharp: 80 });
  await addEtch(azCam, 0.0);
  await buildStudio(azCam);
  buildLights({ azCam, focus: [0.02, 0.0, -0.14], k: 1.0, e: 1.0, exposure: -0.55, rimMul: 0.60, warmMul: 0.65, topMul: 0.82 });
  addCamera({ target: [0.025, 0.0, -0.158], az: azCam, el: -3.0, dist: 1.95, lens: 85, fstop: 11, focusPoint: [0.01, 0, -0.12] });
}

async function buildExploded() {
  const azCam = -62.0;
  const er = [Math.cos(15 * RAD), Math.sin(15 * RAD)];
  const rad = 0.175;
  const tr = { loc: [er[0] * rad, er[1] * rad, 0.520] };
  const items = [
    ['Liner_GRCop42', 'copper', { loc: [0, 0, 0] }],
    ['Jacket_Inconel625', 'inconel', { loc: [0, 0, 0.520] }],
    ['Jacket_CNC_Machined', 'inconel_machined', { loc: [0, 0, 0.520] }],
    ['TransferBracket_Ring', 'crimson', tr],
    ['TransferBracket_ArmShoe', 'black_oxide_arm', tr],
    ['TransferUpperCap_316L', 'steel', tr],
    ['TransferUpperClamp_316L', 'crimson', tr],
    ['TransferLowerCollar_316L', 'crimson', tr],
    ['TransferLowerFlange_316L', 'steel', tr],
    ['TransferBellows_316L', 'bellows', tr],
    ['TransferTubeUpper_316L', 'steel', tr],
    ['TransferTubeLower_316L', 'steel', tr],
    ['PClamp_RubberLiner', 'elastomer', tr],
    ['Weld_Beads', 'weld', tr],
    ['oring_lower', 'epdm', { loc: [0, 0, 0.612] }],
    ['injector_faceplate', 'steel_aniso', { loc: [0, 0, 0.640] }],
    ['oring_upper', 'epdm', { loc: [0, 0, 0.690] }],
    ['baffle_plate', 'steel', { loc: [0, 0, 0.712] }],
    ['injector_dome', 'steel_aniso', { loc: [0, 0, 0.745] }],
  ];
  for (const [name, m, opt] of items) {
    const sharp = name === 'Weld_Beads' ? 80 : (name === 'PClamp_RubberLiner' ? 50 : 36);
    await addMeshObject('Exp_' + name, name, MAT[m], { loc: opt.loc, sharp });
  }
  await addBolts(BOLT_AZ, 0.688, 'BoltExp');
  await addEtch(azCam, 0.640);
  await buildStudio(azCam);
  buildLights({ azCam, focus: [0.09, 0.02, 0.18], k: 1.55, e: 2.6, exposure: -0.45, rimMul: 0.80 });
  addCamera({ target: [0.115, 0.015, 0.182], az: azCam, el: 2.5, dist: 3.55, lens: 85, fstop: 14, focusPoint: [0.02, 0, 0.15] });
}

async function buildCutaway() {
  const azCam = 116.0;
  const bodies = [
    ['CUT_Liner', 'copper'], ['CUT_Jacket', 'inconel'], ['CUT_Jacket_CNC', 'inconel_machined'],
    ['CUT_injector_dome', 'steel'], ['CUT_injector_faceplate', 'steel_aniso'],
    ['CUT_baffle_plate', 'steel'], ['CUT_oring_upper', 'epdm'], ['CUT_oring_lower', 'epdm'],
  ];
  const faces = [
    ['CUT_Liner_face', 'copper_cut'], ['CUT_Jacket_face', 'inconel_cut'],
    ['CUT_injector_dome_face', 'steel316_cut'], ['CUT_injector_faceplate_face', 'steel316_cut'],
    ['CUT_baffle_plate_face', 'steel316_cut'], ['CUT_oring_upper_face', 'epdm_cut'], ['CUT_oring_lower_face', 'epdm_cut'],
  ];
  for (const [name, m] of bodies) await addMeshObject('Cut_' + name, name, MAT[m], { sharp: 36 });
  for (const [name, m] of faces) await addMeshObject('Cut_' + name, name, MAT[m], { sharp: 30 });
  await addBolts([210, 240, 270, 300, 330], 0.018, 'BoltCut');
  await buildStudio(azCam);
  // Larger, softer key at lower power so the convergent copper throat keeps rich shading.
  buildLights({ azCam, focus: [0.0, -0.03, -0.14], k: 1.0, e: 1.0, keyMul: 0.75, keyW: 3.4, keyH: 4.0, keyAz: 28, keyEl: 36, keyDist: 2.7, rimMul: 0.70, warmMul: 0.35, exposure: 0.0 });
  addCamera({ target: [-0.01, -0.03, -0.192], az: azCam, el: 3.0, dist: 1.74, lens: 85, fstop: 11, focusPoint: [0, 0, -0.15] });
}

async function buildMacro() {
  const azCam = 6.0;
  for (const [name, m] of FULL_BODIES) await addMeshObject('Mac_' + name, name, MAT[m], { sharp: 36 });
  await addBolts(BOLT_AZ, 0.018, 'BoltMac');
  await addMeshObject('Mac_PClamp_Cushion', 'PClamp_RubberLiner', MAT.elastomer, { sharp: 50 });
  await addMeshObject('Mac_WeldBeads', 'Weld_Beads', MAT.weld, { sharp: 80 });
  await addEtch(-14.0, 0.0);
  await buildStudio(azCam);
  // Key down ~35 percent; no shallow DoF so bellows, clamp, engraving and reducer stay sharp.
  buildLights({ azCam, focus: [0.09, 0.03, -0.02], k: 0.70, e: 0.42, keyMul: 0.61, rimMul: 0.33, warmMul: 0.33, topMul: 0.80, exposure: -0.18 });
  addCamera({
    target: [0.088, 0.035, -0.033], az: azCam, el: 16.5, dist: 1.06, lens: 105,
  });
}

// ---------------------------------------------------------------- run
const t0 = Date.now();
if (SCENE === 'hero') await buildHero();
else if (SCENE === 'exploded') await buildExploded();
else if (SCENE === 'cutaway') await buildCutaway();
else if (SCENE === 'macro') await buildMacro();
else throw new Error('unknown scene ' + SCENE);

setupRender();
C.view_layer.update();
if (SAVE) {
  const res = await ba.session.save({ path: SAVE });
  var saved = res;
}
const proj = await ba.camera.project({ occlusion: false });
return {
  scene: SCENE,
  objects: C.scene.objects.length,
  cameras: D.cameras.length,
  ms: Date.now() - t0,
  saved: typeof saved !== 'undefined' ? saved : null,
  frame: proj.objects ? proj.objects.map(o => o.name + ':' + (o.in_frame ? 'in' : 'OUT') + ' ' + (o.pixels ? o.pixels.map(v => Math.round(v)).join(',') : '')).slice(0, 60) : null,
};
