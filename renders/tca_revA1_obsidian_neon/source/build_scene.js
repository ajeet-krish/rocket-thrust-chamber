// Obsidian Neon portfolio scene builder for the locked Rev A.1 TCA.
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

// ---------------------------------------------------------------- mesh objects
const _posCache = {};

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
  inp('Base Color').default_value = [s.base[0], s.base[1], s.base[2], 1];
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
  const tc = nt.nodes.new('ShaderNodeTexCoord');
  if (s.bump) {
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
  if (s.roughVar) {
    const n2 = nt.nodes.new('ShaderNodeTexNoise');
    n2.inputs.get('Scale').default_value = s.roughVar.scale;
    n2.inputs.get('Detail').default_value = 2.0;
    nt.links.new(tc.outputs.get('Object'), n2.inputs.get('Vector'));
    const mr = nt.nodes.new('ShaderNodeMapRange');
    mr.inputs.get('From Min').default_value = 0.28;
    mr.inputs.get('From Max').default_value = 0.72;
    mr.inputs.get('To Min').default_value = s.roughVar.min;
    mr.inputs.get('To Max').default_value = s.roughVar.max;
    nt.links.new(n2.outputs[0], mr.inputs.get('Value'));
    nt.links.new(mr.outputs.get('Result'), inp('Roughness'));
  }
  if (s.emission) {
    inp('Emission Color').default_value = [s.emission.color[0], s.emission.color[1], s.emission.color[2], 1];
    inp('Emission Strength').default_value = s.emission.strength;
  }
  return mat;
}

function makeWeld() {
  const mat = D.materials.new('M_Weld_HeatTint');
  mat.use_nodes = true;
  const nt = mat.node_tree;
  const bsdf = nt.nodes.get('Principled BSDF');
  bsdf.inputs.get('Metallic').default_value = 1.0;
  bsdf.inputs.get('Roughness').default_value = 0.27;
  const tc = nt.nodes.new('ShaderNodeTexCoord');
  const noise = nt.nodes.new('ShaderNodeTexNoise');
  noise.inputs.get('Scale').default_value = 42.0;
  noise.inputs.get('Detail').default_value = 3.0;
  nt.links.new(tc.outputs.get('Object'), noise.inputs.get('Vector'));
  const ramp = nt.nodes.new('ShaderNodeValToRGB');
  const el = ramp.color_ramp.elements;
  el[0].position = 0.30;
  el[0].color = [0.74, 0.43, 0.14, 1];
  el[1].position = 0.74;
  el[1].color = [0.14, 0.24, 0.60, 1];
  const mid = el.new(0.53);
  mid.color = [0.44, 0.20, 0.58, 1];
  nt.links.new(noise.outputs[0], ramp.inputs.get('Factor'));
  nt.links.new(ramp.outputs.get('Color'), bsdf.inputs.get('Base Color'));
  const n2 = nt.nodes.new('ShaderNodeTexNoise');
  n2.inputs.get('Scale').default_value = 520.0;
  n2.inputs.get('Detail').default_value = 3.0;
  nt.links.new(tc.outputs.get('Object'), n2.inputs.get('Vector'));
  const bump = nt.nodes.new('ShaderNodeBump');
  bump.inputs.get('Strength').default_value = 0.3;
  bump.inputs.get('Distance').default_value = 0.0004;
  nt.links.new(n2.outputs[0], bump.inputs.get('Height'));
  nt.links.new(bump.outputs.get('Normal'), bsdf.inputs.get('Normal'));
  return mat;
}

const MAT = {
  // Clean satin GRCop-42 copper (liner, bell interior)
  copper: makeSurface('M_GRCop42_Copper', {
    base: [0.952, 0.612, 0.478], metal: 1.0, rough: 0.26, aniso: 0.30, tangent: 'radialZ',
    bump: { scale: 1800, detail: 2, rough: 0.5, strength: 0.018, distance: 0.00015 },
  }),
  copper_cut: makeSurface('M_GRCop42_Copper_Cut', {
    base: [0.975, 0.640, 0.505], metal: 1.0, rough: 0.30, aniso: 0.20, tangent: 'radialZ',
  }),
  // Bead-blasted dark grey Inconel 625 jacket (uniform matte)
  inconel: makeSurface('M_Inconel625_BeadBlast', {
    base: [0.075, 0.080, 0.092], metal: 1.0, rough: 0.56,
    bump: { scale: 3200, detail: 2, rough: 0.5, strength: 0.05, distance: 0.00012 },
  }),
  inconel_cut: makeSurface('M_Inconel625_Cut', {
    base: [0.52, 0.545, 0.58], metal: 1.0, rough: 0.28, aniso: 0.25, tangent: 'radialZ',
  }),
  // Clean satin 316L stainless (transfer line, injector, hardware)
  steel316: makeSurface('M_316L_Transfer', {
    base: [0.62, 0.64, 0.665], metal: 1.0, rough: 0.25,
    bump: { scale: 2200, detail: 2, rough: 0.5, strength: 0.020, distance: 0.00012 },
  }),
  steel316_inj: makeSurface('M_316L_Injector', {
    base: [0.62, 0.64, 0.665], metal: 1.0, rough: 0.28, aniso: 0.32, tangent: 'radialZ',
    bump: { scale: 2400, detail: 2, rough: 0.5, strength: 0.018, distance: 0.00012 },
  }),
  steel316_cut: makeSurface('M_316L_Cut', {
    base: [0.70, 0.72, 0.75], metal: 1.0, rough: 0.30, aniso: 0.2, tangent: 'radialZ',
  }),
  // Matte black elastomer seals and P-clamp cushion
  epdm: makeSurface('M_EPDM_Seal', {
    base: [0.016, 0.016, 0.017], metal: 0.0, rough: 0.62, spec: 0.30,
  }),
  epdm_cut: makeSurface('M_EPDM_Cut', {
    base: [0.024, 0.024, 0.026], metal: 0.0, rough: 0.68, spec: 0.30,
  }),
  rubber: makeSurface('M_EPDM_PClamp_Cushion', {
    base: [0.012, 0.012, 0.012], metal: 0.0, rough: 0.78, spec: 0.22,
  }),
  // Dark satin A-286 socket-head cap screws
  bolt: makeSurface('M_A286_Bolt', {
    base: [0.30, 0.31, 0.33], metal: 1.0, rough: 0.28,
  }),
  etch: makeSurface('M_LaserEtch_FrostedLilac', {
    base: [0.80, 0.74, 1.0], metal: 0.15, rough: 0.55, spec: 0.4,
    emission: { color: [0.55, 0.36, 1.0], strength: 0.35 },
    bump: { scale: 3000, detail: 2, rough: 0.5, strength: 0.10, distance: 0.0002 },
  }),
  weld: makeWeld(),
};

// ---------------------------------------------------------------- studio cove
function makeCoveMat() {
  const mat = D.materials.new('M_Obsidian_Cyclorama');
  mat.use_nodes = true;
  const nt = mat.node_tree;
  const out = nt.nodes.get('Material Output');
  const bsdf = nt.nodes.get('Principled BSDF');
  bsdf.inputs.get('Base Color').default_value = [0.004, 0.0045, 0.007, 1];
  bsdf.inputs.get('Roughness').default_value = 0.24;
  bsdf.inputs.get('Specular IOR Level').default_value = 0.30;
  bsdf.inputs.get('Metallic').default_value = 0.0;

  const tc = nt.nodes.new('ShaderNodeTexCoord');
  const sep = nt.nodes.new('ShaderNodeSeparateXYZ');
  nt.links.new(tc.outputs.get('Object'), sep.inputs.get('Vector'));
  const comb = nt.nodes.new('ShaderNodeCombineXYZ');
  nt.links.new(sep.outputs.get('X'), comb.inputs.get('X'));
  nt.links.new(sep.outputs.get('Y'), comb.inputs.get('Y'));
  comb.inputs.get('Z').default_value = 0.0;
  const vlen = nt.nodes.new('ShaderNodeVectorMath');
  vlen.operation = 'LENGTH';
  nt.links.new(comb.outputs.get('Vector'), vlen.inputs[0]);

  // floor pool radial falloff
  const pool = nt.nodes.new('ShaderNodeMapRange');
  pool.clamp = true;
  pool.inputs.get('From Min').default_value = 0.05;
  pool.inputs.get('From Max').default_value = 0.52;
  pool.inputs.get('To Min').default_value = 1.0;
  pool.inputs.get('To Max').default_value = 0.0;
  nt.links.new(vlen.outputs.get('Value'), pool.inputs.get('Value'));
  const powr = nt.nodes.new('ShaderNodeMath');
  powr.operation = 'POWER';
  nt.links.new(pool.outputs.get('Result'), powr.inputs[0]);
  powr.inputs[1].default_value = 2.3;
  const pamp = nt.nodes.new('ShaderNodeMath');
  pamp.operation = 'MULTIPLY';
  nt.links.new(powr.outputs[0], pamp.inputs[0]);
  pamp.inputs[1].default_value = 0.42;

  const em1 = nt.nodes.new('ShaderNodeEmission');
  em1.inputs.get('Color').default_value = [0.105, 0.032, 0.62, 1];
  nt.links.new(pamp.outputs[0], em1.inputs.get('Strength'));

  // faint indigo veil on the cove wall
  const wall = nt.nodes.new('ShaderNodeMapRange');
  wall.clamp = true;
  wall.inputs.get('From Min').default_value = 0.2;
  wall.inputs.get('From Max').default_value = 2.6;
  wall.inputs.get('To Min').default_value = 0.0;
  wall.inputs.get('To Max').default_value = 1.0;
  nt.links.new(sep.outputs.get('Z'), wall.inputs.get('Value'));
  const wamp = nt.nodes.new('ShaderNodeMath');
  wamp.operation = 'MULTIPLY';
  nt.links.new(wall.outputs.get('Result'), wamp.inputs[0]);
  wamp.inputs[1].default_value = 0.10;
  const em2 = nt.nodes.new('ShaderNodeEmission');
  em2.inputs.get('Color').default_value = [0.075, 0.035, 0.34, 1];
  nt.links.new(wamp.outputs[0], em2.inputs.get('Strength'));

  const add1 = nt.nodes.new('ShaderNodeAddShader');
  nt.links.new(bsdf.outputs.get('BSDF'), add1.inputs[0]);
  nt.links.new(em1.outputs.get('Emission'), add1.inputs[1]);
  const add2 = nt.nodes.new('ShaderNodeAddShader');
  nt.links.new(add1.outputs.get('Shader'), add2.inputs[0]);
  nt.links.new(em2.outputs.get('Emission'), add2.inputs[1]);
  nt.links.new(add2.outputs.get('Shader'), out.inputs.get('Surface'));
  return mat;
}

async function buildStudio(azCam) {
  // cyclorama: 16 m wide seamless cove, wall faces away from camera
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

  // world: near-black obsidian ambient
  const world = D.worlds.new('World_Obsidian');
  C.scene.world = world;
  world.use_nodes = true;
  const bg = world.node_tree.nodes.get('Background');
  bg.inputs.get('Color').default_value = [0.0015, 0.0015, 0.003, 1];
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

function buildLights(cfg) {
  const az = cfg.azCam, f = cfg.focus, k = cfg.k ?? 1.0, e = cfg.e ?? 1.0;
  const at = f;
  // Light-linking collection: colored rims light only the engine, never the cyclorama.
  let eng = null;
  try { eng = D.collections.get('LL_Engine'); } catch (e1) { eng = null; }
  if (!eng) {
    eng = D.collections.new('LL_Engine');
    for (const ob of Array.from(C.scene.objects)) {
      if (ob.type === 'MESH' && ob.name !== 'Studio_Cyclorama') eng.objects.link(ob);
    }
  }
  const link = (ob) => { try { ob.light_linking.receiver_collection = eng; } catch (e2) {} };
  const key = addArea('L_Key_Softbox', orb(at, az + 32, 44, 2.6 * k), at, { w: 1.4, h: 2.0, power: 170 * e, color: [1.0, 0.955, 0.90], spread: 85 });
  const top = addArea('L_Top_Strip', orb(at, az + 6, 62, 2.1 * k), at, { w: 0.28, h: 2.2, power: 90 * e, color: [0.90, 0.93, 1.0], spread: 75 });
  link(key); link(top);
  addArea('L_Fill_Front', orb(at, az - 44, 8, 2.9 * k), at, { w: 2.6, h: 2.6, power: 12 * e, color: [0.82, 0.88, 1.0] });
  const rims = [
    ['L_Rim_Violet', az + 162, 20, 1.45, 0.12, 1.6, 520, [0.27, 0.125, 1.0], 120],
    ['L_Rim_Magenta', az - 162, 16, 1.45, 0.12, 1.4, 470, [1.0, 0.048, 0.338], 120],
    ['L_Rim_CopperWarm', az - 112, 6, 1.55, 0.14, 1.1, 240, [1.0, 0.46, 0.17], 120],
    ['L_Back_Low_Violet', az + 172, 2, 1.5, 0.9, 0.5, 30, [0.20, 0.09, 1.0], 120],
  ];
  for (const [name, a, el, d, w, h, p, c, sp] of rims) {
    const ob = addArea(name, orb(at, a, el, d * k), at, { w, h, power: p * e, color: c, spread: sp });
    link(ob);
  }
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
      prototype = await addMeshObject(prefix + '_00_M8', 'M8_SHCS_Bolt', MAT.bolt, { loc: [x, y, zBearing], rotZ: az, sharp: 32 });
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
  // Render-only laser etch decal: 'Ajeet Krishnasamy' wrapped on the Ø186 flange rim.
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
  sc.cycles.adaptive_threshold = 0.02;
  sc.cycles.adaptive_min_samples = 16;
  sc.cycles.use_denoising = true;
  sc.cycles.denoiser = 'OPENIMAGEDENOISE';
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
  sc.view_settings.exposure = 0.0;
  sc.view_settings.gamma = 1.0;
  sc.render.use_persistent_data = true;
}

// ---------------------------------------------------------------- scene builders
async function buildHero() {
  const azCam = -62.0;
  const bodies = [
    ['Liner_GRCop42', MAT.copper], ['Jacket_Inconel625', MAT.inconel],
    ['TransferBracket_316L', MAT.steel316], ['TransferUpperCap_316L', MAT.steel316],
    ['TransferUpperClamp_316L', MAT.steel316], ['TransferLowerCollar_316L', MAT.steel316],
    ['TransferLowerFlange_316L', MAT.steel316], ['TransferBellows_316L', MAT.steel316],
    ['TransferTubeUpper_316L', MAT.steel316], ['TransferTubeLower_316L', MAT.steel316],
    ['injector_dome', MAT.steel316_inj], ['injector_faceplate', MAT.steel316_inj],
    ['baffle_plate', MAT.steel316_inj], ['oring_upper', MAT.epdm], ['oring_lower', MAT.epdm],
  ];
  for (const [name, mat] of bodies) await addMeshObject('Hero_' + name, name, mat, { sharp: 36 });
  await addBolts(BOLT_AZ, 0.018);
  await addMeshObject('Hero_PClamp_Cushion', 'PClamp_RubberLiner', MAT.rubber, { sharp: 50 });
  await addMeshObject('Hero_WeldBeads', 'Weld_Beads', MAT.weld, { sharp: 80 });
  await addEtch(azCam, 0.0);
  await buildStudio(azCam);
  buildLights({ azCam, focus: [0.02, 0.0, -0.14], k: 1.0, e: 1.0 });
  addCamera({ target: [0.025, 0.0, -0.158], az: azCam, el: -3.0, dist: 1.95, lens: 85, fstop: 11, focusPoint: [0.01, 0, -0.12] });
}

async function buildExploded() {
  const azCam = -62.0;
  const er = [Math.cos(15 * RAD), Math.sin(15 * RAD)];
  const rad = 0.175;
  const tr = { loc: [er[0] * rad, er[1] * rad, 0.520] };
  const items = [
    ['Liner_GRCop42', MAT.copper, { loc: [0, 0, 0] }],
    ['Jacket_Inconel625', MAT.inconel, { loc: [0, 0, 0.520] }],
    ['TransferBracket_316L', MAT.steel316, tr], ['TransferUpperCap_316L', MAT.steel316, tr],
    ['TransferUpperClamp_316L', MAT.steel316, tr], ['TransferLowerCollar_316L', MAT.steel316, tr],
    ['TransferLowerFlange_316L', MAT.steel316, tr], ['TransferBellows_316L', MAT.steel316, tr],
    ['TransferTubeUpper_316L', MAT.steel316, tr], ['TransferTubeLower_316L', MAT.steel316, tr],
    ['PClamp_RubberLiner', MAT.rubber, tr],
    ['Weld_Beads', MAT.weld, tr],
    ['oring_lower', MAT.epdm, { loc: [0, 0, 0.612] }],
    ['injector_faceplate', MAT.steel316_inj, { loc: [0, 0, 0.640] }],
    ['oring_upper', MAT.epdm, { loc: [0, 0, 0.690] }],
    ['baffle_plate', MAT.steel316_inj, { loc: [0, 0, 0.712] }],
    ['injector_dome', MAT.steel316_inj, { loc: [0, 0, 0.745] }],
  ];
  for (const [name, mat, opt] of items) {
    const sharp = name === 'Weld_Beads' ? 80 : (name === 'PClamp_RubberLiner' ? 50 : 36);
    await addMeshObject('Exp_' + name, name, mat, { loc: opt.loc, sharp });
  }
  await addBolts(BOLT_AZ, 0.688, 'BoltExp');
  await addEtch(azCam, 0.640);
  await buildStudio(azCam);
  buildLights({ azCam, focus: [0.09, 0.02, 0.18], k: 1.55, e: 2.3 });
  addCamera({ target: [0.115, 0.015, 0.182], az: azCam, el: 2.5, dist: 3.55, lens: 85, fstop: 14, focusPoint: [0.02, 0, 0.15] });
}

async function buildCutaway() {
  const azCam = 116.0;
  const bodies = [
    ['CUT_Liner', MAT.copper], ['CUT_Jacket', MAT.inconel],
    ['CUT_injector_dome', MAT.steel316_inj], ['CUT_injector_faceplate', MAT.steel316_inj],
    ['CUT_baffle_plate', MAT.steel316_inj], ['CUT_oring_upper', MAT.epdm], ['CUT_oring_lower', MAT.epdm],
  ];
  const faces = [
    ['CUT_Liner_face', MAT.copper_cut], ['CUT_Jacket_face', MAT.inconel_cut],
    ['CUT_injector_dome_face', MAT.steel316_cut], ['CUT_injector_faceplate_face', MAT.steel316_cut],
    ['CUT_baffle_plate_face', MAT.steel316_cut], ['CUT_oring_upper_face', MAT.epdm_cut], ['CUT_oring_lower_face', MAT.epdm_cut],
  ];
  for (const [name, mat] of bodies) await addMeshObject('Cut_' + name, name, mat, { sharp: 36 });
  for (const [name, mat] of faces) await addMeshObject('Cut_' + name, name, mat, { sharp: 30 });
  await addBolts([210, 240, 270, 300, 330], 0.018, 'BoltCut');
  await buildStudio(azCam);
  buildLights({ azCam, focus: [0.0, -0.03, -0.14], k: 1.0, e: 1.0 });
  addCamera({ target: [-0.01, -0.03, -0.192], az: azCam, el: 3.0, dist: 1.74, lens: 85, fstop: 11, focusPoint: [0, 0, -0.15] });
}

async function buildMacro() {
  const azCam = 6.0;
  const bodies = [
    ['Liner_GRCop42', MAT.copper], ['Jacket_Inconel625', MAT.inconel],
    ['TransferBracket_316L', MAT.steel316], ['TransferUpperCap_316L', MAT.steel316],
    ['TransferUpperClamp_316L', MAT.steel316], ['TransferLowerCollar_316L', MAT.steel316],
    ['TransferLowerFlange_316L', MAT.steel316], ['TransferBellows_316L', MAT.steel316],
    ['TransferTubeUpper_316L', MAT.steel316], ['TransferTubeLower_316L', MAT.steel316],
    ['injector_dome', MAT.steel316_inj], ['injector_faceplate', MAT.steel316_inj],
    ['baffle_plate', MAT.steel316_inj], ['oring_upper', MAT.epdm], ['oring_lower', MAT.epdm],
  ];
  for (const [name, mat] of bodies) await addMeshObject('Mac_' + name, name, mat, { sharp: 36 });
  await addBolts(BOLT_AZ, 0.018, 'BoltMac');
  await addMeshObject('Mac_PClamp_Cushion', 'PClamp_RubberLiner', MAT.rubber, { sharp: 50 });
  await addMeshObject('Mac_WeldBeads', 'Weld_Beads', MAT.weld, { sharp: 80 });
  await addEtch(-14.0, 0.0);
  await buildStudio(azCam);
  buildLights({ azCam, focus: [0.09, 0.03, -0.02], k: 0.70, e: 0.50 });
  addCamera({
    target: [0.088, 0.035, -0.033], az: azCam, el: 16.5, dist: 1.06, lens: 105,
    fstop: 4.5, focusPoint: [0.145, 0.039, 0.030],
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
  frame: proj.objects ? proj.objects.map(o => o.name + ':' + (o.in_frame ? 'in' : 'OUT') + ' ' + (o.pixels ? o.pixels.map(v => Math.round(v)).join(',') : '')).slice(0, 40) : null,
};
