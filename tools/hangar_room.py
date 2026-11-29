"""GoF3's Hades hangar (hangar/geometry/hangar_01) as one baked .glb for the remake's mod interiors (interiors.json "model"),
the Manticore's own hangar: GoF3's whole hangar hall as its scene (hangar_01.ae4scene) places it, around the round launch pad
the remake shows the player's ship on (spot B, ShipSelectionB_*: the raised pad with the orange ring, its pieces' own frame
the room's origin). (Until 2026-11-28 only spot B's pieces went in, unplaced: past them the room was open, and the hangar
flights left through the gap; ShipSelectionB_decals_000, which the scene places apart, hung outside the room.) The hall
(PIECES): spot A ~100 units ahead (ShipSelectionA_*: GoF3's ship-selection view, its catwalks, control desks, lamps and
mirrored halves; ShipSelectionA_midground turned 180 degrees), the mission-control corner and the parked trading ship.

Each piece's .ae4model names its light map (RGB the baked lighting, A its occlusion; light_map(): the materials' own T7 is
the hall's ShipSelectionA_Background one for all of them) and lists its sections' materials by an 8-byte id (after the
model's id table and the LOD's meshgroup id: [count u32][id u64]...): GoF3's resource id of the material's path
(ae4_ids.resolve), the material's textures (T1, T2...) by the same ids. (Until 2026-11-02 a table guessed from UV islands
stood in, and seven of its ten ids were wrong: the ground, floors and walls showed the cables texture's coloured balls,
the cables the wall's.) Every light map's pieces are baked onto their UV1 unwrap together: one atlas and material each.

GoF3's hangar shader (the 01..09_hangar materials' .ae4shader, ae4_shaders.text) lights a texel only by its light maps:
  light    = mix(T7 light map, T6 showroom light map, custom_LightMapFade_Value)
  colour   = diffuse x light x (1 - e) + e x diffuse + light x specular x occlusion
with diffuse = T<Diffuse_TextureSlot>.rgb x Diffuse_Color, e (the emissive mask: monitors, lamps) = T<Emissive_TextureSlot>.a
when that slot is set, specular = T<Specular_TextureSlot> (.rgb for channel 0, else .b: the normal map's) x Specular_Color
(its fresnel boost, the rim and the scene's own lights left out: they depend on the view). The fade is 0 in the ship
hangar: VfxController's constructor zeroes it and its target (+0x110 / +0x114), and switchHangarLightMap, the only thing
that sets the target, has no caller in libgofm.so (2026-11-02), so the regular light map lights the room. Baked:
  emission = that colour x GLOW         (the room looks as in GoF3 whatever the remake lights; GLOW makes up for its tone map)
  colour   = diffuse x BASE             (a little response to the remake's key light)
Some of the materials discard by the texture's alpha (cutout(): the cables, 05_hangar_cables_001, whose holes over the
launch pad's rim show the orange ring beneath; the railings): their sections get an alpha-masked material of their own
(the opacity baked too); CullMode 0 ones are double-sided.
The sections without a light map go in as materials of their own on their UV0 (2026-11-02: the room looked bare without
them), by their material's values: unlit ones (Emissive_Unlit: 06_hangar_light_effects, the light strips and lamps, and
the pad's orange ring: GoF3 draws them as their texture x custom_Diffuse_Color, which nothing in the hangar sets, so the
material's Diffuse_Color) as emission-only materials at GLOW, lifted LIFT off the surface they lie on (GoF3 draws them over
it; at the same depth the remake's draw order decided, and the ring went missing); alpha-blended ones (BlendMode 5:
16_hangar_decals_000, the wall signs) as blended lit ones; the rest (the monitors' screens and additive overlays, the
blinking lights) as GoF3's GLSL draws them (gof3_map_scene.look: the remake's GoF2/ModUnlit). GoF3's ship ignition light
(hangar_ship_ignition_light_body) and the pulse (17_hangar_pulse_000) stay out: the ignition's idle animation
(hangar_ship_light_idle_anim) holds its alpha at 0, it shows only while a ship launches, as the pulse.

The hall moves: its drones, the cart and the mission-control turbine (ANIMATED: their GoF3 clips in one looped glTF clip,
animation()); and sparks fly (SPARKS, particles(): GoF3's Fork Particle Studio effects at the scene's hangar_vfx_* nodes,
for the remake's room "particles").

convert(assets, out_glb, size) -> {"min", "max", "triangles"} in glTF space (Y up, 1 unit = 1 GoF3 unit; spot B's pad at
the origin, spot A toward +z). particles(assets, out_dir, k) -> interiors.json "particles" (room metres)."""
import glob, os, struct, sys
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np
from PIL import Image
import ae4_ids, ae4_material, ae4_meshgroup, ae4_texture, structures
from ae4unpack import unpack

SCENE = "hangar/geometry/hangar_01/hangar_01.ae4scene"
# The hall's static pieces, placed by the scene's nodes (each piece's own light map named in its .ae4model): spot A, the
# ship-selection view around the scene's origin (the playership's raised pad, GoF3's HangarCam looks at it), its hall
# (background, midground, foreground, their mirrored halves, the control desks, lights), spot B (the launch pad ~100 units
# behind it, ShipSelectionB_*), the mission-control corner and the parked trading ship. Left out: what moves or is an effect
# (drones, holograms, the mission givers, steam, the smoke and light-beam cylinders, the launch pulse and ignition).
PIECES = (["ShipSelectionA_background", "ShipSelectionA_Mirrored_Background", "ShipSelectionA_Mirrored_Background_top",
           "ShipSelectionA_midground", "ShipSelectionA_mirrored_Midground", "ShipSelectionA_foreground",
           "ShipSelectionA_mirrored_foreground"] + [f"ShipSelectionA_foreground_control_00{i}" for i in range(1, 8)] +
          ["ShipSelectionA_light", "ShipSelectionA_light_blinking", "ShipSelectionA_transport_000", "Decals_01",
           "hangar_tradingship_00",
           "ShipSelectionB_floor", "ShipSelectionB_floor_001", "ShipSelectionB_floor_002", "ShipSelectionB_ground",
           "ShipSelectionB_left_001", "ShipSelectionB_front", "ShipSelectionB_front_001", "ShipSelectionB_engine",
           "ShipSelectionB_mirrored_background", "ShipSelectionB_crates_001", "ShipSelectionB_crates_002",
           "ShipSelectionB_crates_003", "ShipSelectionB_light", "ShipSelectionB_decals_000",
           "MissionControl", "MissionControl_Emissive", "MissionControl_stairs_000", "MissionControl_stairs_001",
           "MissionControl_stairs_002", "MissionControl_wall_left", "MissionSelection_back", "MissionSelection_table_top",
           "MissionSelection_table_low", "MissionSelection_monitor_left_01", "MissionSelection_monitor_left_002",
           "MissionControlTurbine", "hangar_drone", "hangar_drone_b"])
# The hall's moving pieces and their GoF3 clips (looped; the scene's other clips move its cameras, holograms and gacha
# crates): the drone shuttling along the launch pad's bay and the cart it tows across the hall (46.7 s), the drone flying
# its round over spot A (90 s), the mission-control turbine (100 s). (hangar_drone001 and its clip aren't in the scene.)
ANIMATED = {"hangar_drone": "ShipSelectionA_transport_000_anim", "ShipSelectionA_transport_000": "ShipSelectionA_transport_000_anim",
            "hangar_drone_b": "ShipSelectionA_transport_drone_anim", "MissionControlTurbine": "MS_holo_FX_anim"}
LOOP = 180.0   # seconds: the remake plays a model's first glTF clip, so every piece's clip loops within one of this length
               # (each a whole number of times, sped up or slowed down by at most ~10 %)
ORIGIN = "ShipSelectionB_floor"   # the room's origin: spot B's pad (its pieces' own frame), where the remake shows the ship
# The hall's air, as GoF3's effect shaders draw it (gof3_map_scene.look: additive, scrolling, flow-mapped, faded edge-on and
# by their vertex colours): the warm smoke over the launch pad (Cylinder001), the orange steam round the big circle's rim
# (yellow_steam), the blue steam and the ceiling's light beams over spot A (blue_steam, Cylinder002: "hololights"). GoF3's
# hangar camera has no distance fog (CameraComponent's fog density 0; nothing in the hangar sets it): this is its haze.
EFFECTS = ["Cylinder001", "yellow_steam", "blue_steam", "Cylinder002"]
# The additive layers' colour (the material's DiffuseColor x Opacity, gof3_map_scene.look) times this, capped at 1: GoF3's
# effect shaders multiply by custom_DiffuseColor, a per-instance uniform the engine may set (and by a pulse and the
# camera's fog colour), so the material files don't settle how bright GoF3 draws them; at their values (and even at the
# room's GLOW) the smoke and steam all but vanished in the remake's tone-mapped hangar. Matched by eye to GoF3's hangar
# (a reference video, 2026-11-28: the orange steam glowing along the big circle's rim, the smoke over the pad, in the
# room toned as the video's).
EFFECT_BOOST = 2.0
# the baked atlas's size per light map (GoF3's are 2048): spot B's, round the camera, sharper
ATLAS = {"ShipSelectionB_light_ao": 4096}
LIFT = 0.03   # GoF3 units the unlit glows (the pad's orange ring, the light strips) stand off the surface they lie on: GoF3
              # draws them over it (depth test LEQUAL, after the lit room); the same depth in the remake fights
GLOW = 0.7    # the baked light (emission) and the lamps; matched to GoF3's hangar (a reference video, 2026-11-28: the wall
BASE = 0.3    # behind the pad, luminance and colour) with the remake's overhead key light (capitals.py) lighting BASE of the
              # diffuse, as GoF3's own lights add to its light maps; until then 2.2 / 0.15 drew it twice as bright and orange
TEX = 1024                    # each material's textures sampled at this size


def section_materials(model_path):
    """The material ids of a model's first LOD, one per meshgroup section."""
    d = unpack(open(model_path, "rb").read())
    n = struct.unpack_from("<I", d, 8)[0]
    o = 12 + 8 * n + 4 + 8                       # the id table, the LOD count, the LOD's meshgroup id
    k = struct.unpack_from("<I", d, o)[0]; o += 4
    return [d[o + 8 * i:o + 8 * i + 8].hex() for i in range(k)]


def raster(sections, textures, size):
    """Each section's UV0 texture (h, w, c) onto its UV1 unwrap: (size, size, c), mask."""
    col = np.zeros((size, size, textures[0].shape[2]), np.float32); mask = np.zeros((size, size), bool)
    for s, tex in zip(sections, textures):
        uv1 = np.asarray(s["a_texCoord1"], np.float64) * size
        uv0 = np.asarray(s["a_texCoord0"], np.float64)
        idx = np.asarray(s["indices"], np.int64).reshape(-1, 3)
        for a, b, c in idx:
            P = uv1[[a, b, c]]
            x0, y0 = np.floor(P.min(0)).astype(int); x1, y1 = np.ceil(P.max(0)).astype(int)
            x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, size), min(y1, size)
            if x1 <= x0 or y1 <= y0: continue
            gx, gy = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
            d = (P[1, 1] - P[2, 1]) * (P[0, 0] - P[2, 0]) + (P[2, 0] - P[1, 0]) * (P[0, 1] - P[2, 1])
            if abs(d) < 1e-12: continue
            l0 = ((P[1, 1] - P[2, 1]) * (gx - P[2, 0]) + (P[2, 0] - P[1, 0]) * (gy - P[2, 1])) / d
            l1 = ((P[2, 1] - P[0, 1]) * (gx - P[2, 0]) + (P[0, 0] - P[2, 0]) * (gy - P[2, 1])) / d
            l2 = 1 - l0 - l1
            e = -0.5 / max(abs(d), 1.0)
            inside = (l0 >= e) & (l1 >= e) & (l2 >= e)
            if not inside.any(): continue
            w = np.stack([l0[inside], l1[inside], l2[inside]], 1)
            px = structures._sample(tex, w @ uv0[[a, b, c]])
            yy, xx = gy[inside].astype(int), gx[inside].astype(int)
            col[yy, xx] = px; mask[yy, xx] = True
    return col, mask


def material(assets, mid, cache={}):
    """(name, values, {slot number: texture file}) of a material id (ae4_ids), (None, {}, {}) when it doesn't resolve."""
    if mid not in cache:
        f = ae4_ids.resolve(assets, mid)
        if not f: cache[mid] = (None, {}, {})
        else:
            v, slots = ae4_material.read(f)
            files = {int(k[1:]): ae4_ids.resolve(assets, h) for k, h in slots.items() if k[1:].isdigit()}
            cache[mid] = (os.path.basename(f)[:-len(".ae4material")], v, {k: t for k, t in files.items() if t})
    return cache[mid]


def cutout(assets, mid):
    """Whether GoF3's shader of a material discards by the texture's alpha (OPACITY: "if (opacityTexel < 0.5) discard"; the
    cables' 05_hangar_cables_001, whose rim over the launch pad shows the orange ring through its holes)."""
    import gof3_map_scene
    path = ae4_ids.resolve(assets, mid)
    try: frag, _ = gof3_map_scene._glsl(path, assets, False)
    except Exception: return False
    return "discard" in frag.split("//OPACITY")[-1].split("//LIGHTMAP")[0]


def surface(v, files, load, cut=False):
    """A lit material's texels for the bake (TEX, TEX, 8): diffuse RGB, the emissive mask, specular RGB (see the header), the
    opacity (the texture's alpha; 1 for the materials without a cutout, cutout())."""
    diffuse = load(files[int(v.get("Diffuse_TextureSlot", 1))])
    out = np.zeros((TEX, TEX, 8), np.float32)
    out[..., 7] = diffuse[..., 3] if cut else 1.0
    out[..., :3] = diffuse[..., :3] * np.asarray(v.get("Diffuse_Color", (1, 1, 1, 1))[:3], np.float32)
    em = int(v.get("Emissive_TextureSlot", 0) or 0)
    if em and em in files: out[..., 3] = load(files[em])[..., 3]
    sp = int(v.get("Specular_TextureSlot", 0) or 0)
    spec = load(files[sp]) if sp in files else np.ones((TEX, TEX, 4), np.float32)
    spec = spec[..., :3] if int(v.get("Specular_Channel", 0) or 0) == 0 else spec[..., 2:3]
    out[..., 4:7] = spec * np.asarray(v.get("Specular_Color", (1, 1, 1, 1))[:3], np.float32)
    return out


def light_map(assets, model_path, mids):
    """A piece's light map: the one its .ae4model names (GoF3 sets it per model; the materials' T7 is the hall's
    ShipSelectionA_Background one for all of them), else its first lit material's T7. None without one."""
    d = unpack(open(model_path, "rb").read())
    idx = ae4_ids.index(assets)
    for o in range(len(d) - 7):
        f = idx.get(int.from_bytes(d[o:o + 8], "little"))
        if f and "_light_ao" in f and "showroom" not in f: return f
    for mid in mids:
        _, _, files = material(assets, mid)
        if 7 in files: return files[7]
    return None


def placed(s, M):
    """A section with its positions and normals through the node's world matrix M."""
    out = dict(s)
    R = M[:3, :3]
    out["a_position"] = (np.asarray(s["a_position"], np.float64) @ R.T + M[:3, 3]).tolist()
    if "a_normal" in s:
        n = np.asarray(s["a_normal"], np.float64) @ R.T
        out["a_normal"] = (n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)).tolist()
    return out


def scene_nodes(assets):
    """{name: matrix} of the hangar scene's nodes in the room's frame (glTF space, Y up; ORIGIN's node at the origin)."""
    import gof3_map_scene
    nodes = gof3_map_scene.read_nodes(os.path.join(assets, SCENE))
    W = structures.world_matrices(nodes)
    by = {n["name"]: W[i] for i, n in nodes.items()}
    o = np.linalg.inv(by[ORIGIN])
    return {k: o @ m for k, m in by.items()}


# GoF3's welding sparks (Fork Particle Studio effects, romfs particles/; the scene's empty hangar_vfx_* nodes say where): the
# red sparks at the walls and gantries (hangar_red_sparks: a fountain of sparks falling back, a flash, a puff of smoke) and
# the bursts off the ship wheels (hangar_shipwheel_sparks: sparks thrown down and out, a flash). For the remake's room
# "particles" (Modding.ForkParticles). A burst-only emitter (rate 0) fires when GoF3's code says, which isn't in the files:
# here every SPARK_EVERY seconds (each spot its own, its emitters together), SPARK_COUNT particles a burst.
SPARKS = {"hangar_red_sparks": ["hangar_vfx_sparks_000", "hangar_vfx_sparks_002", "hangar_vfx_sparks_003", "hangar_vfx_sparks_004"],
          "hangar_shipwheel_sparks": [f"hangar_vfx_shipwheel_sparks_00{i}" for i in range(4)]}
SPARK_EVERY = [3.0, 4.5, 6.0, 7.5]
SPARK_COUNT = {"falling": [20, 45], "glow": [1, 1]}


def particles(assets, out_dir, k, log=print):
    """interiors.json "particles" for the hall's sparks (SPARKS): [{"at": [x, y, z], "emitters": [...]}] in the room's metres
    (k metres a GoF3 unit; x mirrored, as the markers: glTFast mirrors the model's), their textures written to the mod's
    fx/particles/. Each emitter as fork_psb reads it, its sizes the raw ones (fork_psb's "flags2" isn't a flag here)."""
    import fork_psb
    src = os.path.join(os.path.dirname(os.path.abspath(assets)), "particles")
    where = scene_nodes(assets)
    spots, textures = [], {}
    def texture(name):
        if name not in textures:
            f = next(iter(sorted(glob.glob(os.path.join(src, name + ".*ae4texture")))), None)
            rel = f"fx/particles/{name}.png" if f else None
            if f and not os.path.exists(os.path.join(out_dir, rel)):
                os.makedirs(os.path.join(out_dir, "fx/particles"), exist_ok=True)
                ae4_texture.decode(f).convert("RGBA").save(os.path.join(out_dir, rel))
            textures[name] = rel
        return textures[name]
    for effect, nodes in SPARKS.items():
        ems = fork_psb.read(os.path.join(src, effect + ".psb"))
        for i, node in enumerate(nodes):
            if node not in where: log(f"hangar room: {node} not in the scene"); continue
            M = where[node]
            out = []
            for e in ems:
                tex = e.get("texture") and texture(e["texture"])
                if not tex: continue
                up = M[:3, :3] @ np.asarray(e["rows"][1], np.float64)
                up = up / max(np.linalg.norm(up), 1e-9)
                em = {"texture": tex, "life": e["life"], "colors": [round(v, 4) for c in e["colors"] for v in c],
                      "colorTimes": e["colorTimes"], "sizeMidTime": e["sizeMidTime"], "rate": e["rate"], "max": int(e["max"]),
                      "sizeStart": [round(v * k, 4) for v in e["sizeRaw"][0]], "sizeMid": [round(v * k, 4) for v in e["sizeRaw"][1]],
                      "sizeEnd": [round(v * k, 4) for v in e["sizeRaw"][2]], "spread": e["spread"]}
                if max(e["speed"]) > 0: em["speed"] = [round(v * k, 3) for v in e["speed"]]
                if e["gravity"]: em["gravity"] = round(e["gravity"] * k, 3)
                if abs(up[1] - 1) > 1e-4: em["axis"] = [round(-up[0], 4), round(up[1], 4), round(up[2], 4)]
                if e["rate"] <= 0:
                    em["burstEvery"] = [SPARK_EVERY[i % len(SPARK_EVERY)]] * 2
                    em["burstCount"] = SPARK_COUNT.get(e["name"], [10, 20])
                out.append(em)
            p = M[:3, 3]
            spots.append({"at": [round(-p[0] * k, 2), round(p[1] * k, 2), round(p[2] * k, 2)], "emitters": out})
    log(f"hangar room: {len(spots)} spark spots, {sum(len(s['emitters']) for s in spots)} emitters")
    return spots


def animation(assets, piece, log=print):
    """A moving piece's clip (ANIMATED) in the room's frame, looped a whole number of times within LOOP seconds: {"times"
    (s), "translation", "rotation" (glTF x, y, z, w), "scale"}. Its keys as GoF3 stores them (ae4_animation: per channel,
    sampled at every key time of any of them); the channels a clip lacks hold the scene node's own values."""
    import ae4_animation, gof3_map_scene
    geo = os.path.dirname(os.path.join(assets, SCENE))
    ch = ae4_animation.read(f"{geo}/{ANIMATED[piece]}.ae4animation")[piece]
    node = next(n for n in gof3_map_scene.read_nodes(os.path.join(assets, SCENE)).values() if n["name"] == piece)
    origin = next(n for n in gof3_map_scene.read_nodes(os.path.join(assets, SCENE)).values() if n["name"] == ORIGIN)
    assert np.allclose(origin["rot"], (0, 0, 0, 1), atol=1e-4), "the room's origin turned"
    T = max(k[-1][0] for k in ch.values() if k)
    keys = sorted({t for k in ch.values() for t, _ in k if 0 <= t <= T})
    loops = max(1, round(LOOP * 1000 / T)); speed = LOOP * 1000 / (loops * T)
    def at(c, t, rest): v = ae4_animation.sample(ch.get(c), t); return rest if v is None else float(v)
    out = {"times": [], "translation": [], "rotation": [], "scale": []}
    for i in range(loops):
        for t in keys:
            if i and t == keys[0] and keys[-1] == T: continue   # (the previous loop's last key)
            tr = [at("translation." + c, t, node["pos"][j]) - origin["pos"][j] for j, c in enumerate("xyz")]
            q = np.asarray([at("rotation." + c, t, node["rot"][j]) for j, c in enumerate("xyzw")]); q /= np.linalg.norm(q)
            sc = [at("scale." + c, t, node["scale"][j]) for j, c in enumerate("xyz")]
            out["times"].append((i * T + t) * speed / 1000); out["translation"].append(tr)
            out["rotation"].append(q.tolist()); out["scale"].append(sc)
    log(f"hangar room: {piece} moves ({ANIMATED[piece]}: {T / 1000:.1f} s x {loops} in {LOOP:.0f} s, {len(out['times'])} keys)")
    return out


def convert(assets, out_glb, size=4096, log=print):
    import gof3_map_scene
    geo = os.path.dirname(os.path.join(assets, SCENE))
    where = scene_nodes(assets)
    cache = {}
    def load(path):
        if path not in cache:
            im = ae4_texture.resized(ae4_texture.decode(path).convert("RGBA"), (TEX, TEX))
            cache[path] = np.asarray(im, np.float32) / 255
        return cache[path]
    groups, unknown, surfaces, cuts = {}, set(), {}, {}   # groups: {light map: ([section], [surface])}
    own = {}   # the sections without a light map by material: {name: (kind, values, texture, [section], material path)}
    for p in PIECES:
        if p not in where: log(f"hangar room: {p} not in the scene"); continue
        model = f"{geo}/{p}.ae4model"
        mids = section_materials(model)
        lm = light_map(assets, model, mids)
        for mid, s in zip(mids, ae4_meshgroup.read_all(f"{geo}/{p}.ae4meshgroup")):
            name, v, files = material(assets, mid)
            if name is None: unknown.add(mid); continue
            t = files.get(int(v.get("Diffuse_TextureSlot", 1)))
            # a moving piece keeps its own frame: its node carries the clip (animations())
            s = dict(s) if p in ANIMATED else placed(s, where[p])
            s["node"] = p if p in ANIMATED else None
            if t and lm and "a_texCoord1" in s and np.abs(np.asarray(s["a_texCoord1"])).max():
                if name not in surfaces:
                    cuts[name] = cutout(assets, mid)
                    surfaces[name] = surface(v, files, load, cuts[name])
                s["cut"] = cuts[name]; s["double"] = int(v.get("CullMode", 2) or 0) == 0
                g = groups.setdefault(lm, ([], [])); g[0].append(s); g[1].append(surfaces[name]); continue
            blend = int(v.get("BlendMode", 0) or 0)
            # the hangar shader's own unlit pieces (lamps, light strips) and blended decals by their texture; the rest
            # (the monitors' screens, their additive overlays, the blinking lights: the effect shaders) as GoF3's GLSL
            # draws them (gof3_map_scene.look)
            kind = ("light" if t and v.get("Emissive_Unlit") else "decal" if t and blend in (1, 5) else "look")
            if kind == "light" and "a_normal" in s:
                s["a_position"] = (np.asarray(s["a_position"]) + LIFT * np.asarray(s["a_normal"])).tolist()
            own.setdefault((name, s["node"] or ""), (kind, v, t, [], ae4_ids.resolve(assets, mid)))[3].append(s)
    if unknown: log(f"hangar room: left out: {sorted(unknown)}")
    meshes, materials, images = [], [], []
    tris = 0
    for lm, (sections, textures) in sorted(groups.items()):
        key = os.path.basename(lm).split(".")[0]
        n = ATLAS.get(key, 2048) * size // 4096
        texel, mask = raster(sections, textures, n)
        light = structures._tex(lm, (n, n))
        l3, ao = light[..., :3], light[..., 3:]
        d, e, sp, op = texel[..., :3], texel[..., 3:4], texel[..., 4:7], texel[..., 7:8]
        glow = (d * l3 * (1 - e) + e * d + l3 * sp * ao) * GLOW
        del texel, light, l3, ao, sp, e
        col = structures._dilate(np.concatenate([d * BASE, glow, op], 2), mask, max(4, n // 256))
        del d, glow, op
        k = len(images)
        images += [(structures._jpeg(col[..., :3]), "image/jpeg", f"{key}_colour", False),
                   (structures._jpeg(col[..., 3:6]), "image/jpeg", f"{key}_emission", False)]
        # the sections by how GoF3 draws them: solid; the cutouts (alpha-masked: the colour with the opacity, at half the
        # size, a PNG: it adds only BASE of the look, the emission keeps the full size); and either without culling
        kinds = {}
        for sec in sections: kinds.setdefault((sec["cut"], sec["double"], sec["node"] or ""), []).append(sec)
        if any(c for c, _, _ in kinds):
            half = Image.fromarray((np.clip(col[..., [0, 1, 2, 6]], 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").resize((n // 2, n // 2), Image.LANCZOS)
            images.append((structures._png(np.asarray(half, np.float32) / 255, "RGBA"), "image/png", f"{key}_cutout", False))
        del col
        mat_of = {}
        for (cut, double, node), secs in sorted(kinds.items()):
            if (cut, double) in mat_of:
                mi = mat_of[(cut, double)]
            else:
                m = {"name": f"hangar_{key}" + ("_cutout" if cut else "") + ("_2s" if double else ""),
                     "pbrMetallicRoughness": {"baseColorTexture": {"index": k + 2 if cut else k}, "metallicFactor": 0.0,
                                              "roughnessFactor": 1.0},
                     "emissiveTexture": {"index": k + 1}, "emissiveFactor": [1.0, 1.0, 1.0]}
                if cut: m["alphaMode"] = "MASK"; m["alphaCutoff"] = 0.5
                if double: m["doubleSided"] = True
                materials.append(m); mi = mat_of[(cut, double)] = len(materials) - 1
            pos, nrm, uv, idx = [], [], [], []
            for sec in secs:
                b = len(pos)
                pos += sec["a_position"]; nrm += sec["a_normal"]
                uv += [tuple(t) for t in sec["a_texCoord1"]]; idx += [q + b for q in sec["indices"]]
            meshes.append({"name": materials[mi]["name"] + (f"@{node}" if node else ""), "node": node or None,
                           "primitives": [{"positions": pos, "normals": nrm, "uvs": uv, "indices": idx, "material": mi}]})
            tris += len(idx) // 3
        log(f"hangar room: {key} {sum(len(x['indices']) for x in sections) // 3} triangles, atlas {n}"
            + (f", cutouts {sum(len(x['indices']) for x in sections if x['cut']) // 3}" if any(c for c, _, _ in kinds) else ""))
    def add_mesh(name, secs, material_index, node=None):
        p_, n_, u_, i_ = [], [], [], []
        for sec in secs:
            b = len(p_)
            p_ += sec["a_position"]
            n_ += sec["a_normal"] if "a_normal" in sec else [[0.0, 1.0, 0.0]] * len(sec["a_position"])
            u_ += [tuple(x) for x in sec["a_texCoord0"]]; i_ += [k + b for k in sec["indices"]]
        meshes.append({"name": name + (f"@{node}" if node else ""), "node": node,
                       "primitives": [{"positions": p_, "normals": n_, "uvs": u_, "indices": i_, "material": material_index}]})
        return len(i_) // 3
    def glowing(colour, blend):
        """An additive layer's colour x EFFECT_BOOST, capped at 1 (see EFFECT_BOOST)."""
        return [round(min(1.0, c * EFFECT_BOOST), 4) for c in colour]

    def look_material(name, path, vertex_colours):
        """A material drawn as GoF3's GLSL draws it (extras "unlit", the remake's GoF2/ModUnlit), with its texture and flow
        map. Without the unlit look (a remake before it) an effect draws nothing (transparent black), a screen black with
        its texture as the emission."""
        u, tex, flow = gof3_map_scene.look(path, assets, vertex_colours)
        if not vertex_colours: u.pop("vertexColors", None)
        if u["blend"] in ("add", "addAlpha"): u["color"] = glowing(u["color"], u["blend"])
        m = {"name": f"gof3hangar[{name}]", "extras": {"unlit": u},
             "pbrMetallicRoughness": {"baseColorFactor": [0, 0, 0, 1], "metallicFactor": 0, "roughnessFactor": 1}}
        effect = u["blend"] != "opaque"
        if effect: m["alphaMode"] = "BLEND"; m["pbrMetallicRoughness"]["baseColorFactor"] = [0, 0, 0, 0]
        if u.get("cull") == "none": m["doubleSided"] = True
        f = tex and tex[0] and ae4_ids.resolve(assets, tex[0])
        if f:
            b, mime = gof3_map_scene._image(f, tex[1], assets)
            images.append((b, mime, f"{name}_{tex[1]}", True))
            m["pbrMetallicRoughness"]["baseColorTexture"] = {"index": len(images) - 1}
            if not effect: m["emissiveTexture"] = {"index": len(images) - 1}; m["emissiveFactor"] = [1.0, 1.0, 1.0]
        f = flow and ae4_ids.resolve(assets, flow)
        if f:
            b, mime = gof3_map_scene._image(f, "rgb", assets)
            images.append((b, mime, f"{name}_flow", True))
            u["flow"]["texture"] = {"index": len(images) - 1}
        else: u.pop("flow", None)
        materials.append(m)
        return len(materials) - 1
    for (name, node), (kind, v, t, secs, path) in sorted(own.items()):
        k = len(images)
        if kind == "look":    # GoF3's look as the remake's unlit GoF2/ModUnlit draws it (gof3_map_scene.look)
            look_material(name, path, False)
        else:
            img = np.asarray(ae4_texture.decode(t).convert("RGBA"), np.float32) / 255
            img[..., :3] *= np.asarray(v.get("Diffuse_Color", (1, 1, 1, 1))[:3], np.float32)
            if kind == "light":   # unlit: its texture as the emission over black, at GLOW as the room (the remake reads
                                  # the factor unclamped: no clipping toward white, as GLOW baked into the texture would)
                images.append((structures._jpeg(img[..., :3]), "image/jpeg", name, True))
                materials.append({"name": name, "pbrMetallicRoughness": {"baseColorFactor": [0, 0, 0, 1], "metallicFactor": 0,
                                  "roughnessFactor": 1}, "emissiveTexture": {"index": k}, "emissiveFactor": [GLOW] * 3})
            else:                 # alpha-blended, lit
                images.append((structures._png(img, "RGBA"), "image/png", name, True))
                materials.append({"name": name, "alphaMode": "BLEND", "doubleSided": True,
                                  "pbrMetallicRoughness": {"baseColorTexture": {"index": k}, "metallicFactor": 0,
                                                           "roughnessFactor": 0.7}})
        log(f"hangar room: {kind} {name}{'@' + node if node else ''} {add_mesh(name, secs, len(materials) - 1, node or None)} triangles")
    for p in EFFECTS:
        if p not in where: log(f"hangar room: {p} not in the scene"); continue
        for mid, sec in zip(section_materials(f"{geo}/{p}.ae4model"), ae4_meshgroup.read_all(f"{geo}/{p}.ae4meshgroup")):
            name, _, _ = material(assets, mid)
            if name is None: continue
            sec = placed(sec, where[p])
            vc = "a_vtxColor" in sec
            k = look_material(f"{p}_{name}", ae4_ids.resolve(assets, mid), vc)
            prim = {"positions": sec["a_position"], "normals": sec["a_normal"], "uvs": [tuple(x) for x in sec["a_texCoord0"]],
                    "indices": list(sec["indices"]), "material": k}
            if vc: prim["colors"] = np.asarray(sec["a_vtxColor"], np.float32).tolist()
            meshes.append({"name": p, "primitives": [prim]})
            log(f"hangar room: effect {p} ({name}) {len(sec['indices']) // 3} triangles")
    # the moving pieces: each mesh's node (the writer's: the root, then one per mesh) carries its piece's clip
    anims, clips = [], {}
    for i, m in enumerate(meshes):
        if m.get("node"):
            if m["node"] not in clips: clips[m["node"]] = animation(assets, m["node"], log)
            anims.append(dict(clips[m["node"]], node=i + 1))
    structures.write_glb_parts(out_glb, meshes, materials, images, generator="gof3_ships_importer hangar_room.py",
                               animations=anims or None)
    P = np.concatenate([np.asarray(m["primitives"][0]["positions"]) for m in meshes if m["name"].startswith("hangar_") and not m.get("node")])
    return {"min": P.min(0).tolist(), "max": P.max(0).tolist(), "triangles": tris}


if __name__ == "__main__":
    import json
    print(json.dumps(convert(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 4096)))
