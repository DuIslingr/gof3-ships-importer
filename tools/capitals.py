"""GoF3's capital ships and the Hades (as the Manticore, a mobile station) for the GoF3 Ships mod.

The capital ships (structures/<race>/geometry/props/largeships/000-002: per race a battleship, a freighter and a frigate; and
eight of GoF3's other large ships, 003-009, its levels' props: CAPITALS, their light maps LIGHT_FROM / FLAT)
are baked by structures.convert into structures/<race>_<n>.glb and written as ships.json ships the remake flies in its traffic
("traffic": { "capital": ... }, Modding.ModCapitalShips): the battleships and frigates parked in the orbits' capital ship
special with their turret helpers armed (npcTurrets, at most MAX_TURRETS: the multiplayer copies carry 8), the freighters
cruising among the orbits' freighters. Never sold. At GoF3's own scale (K), so the Nemesis is 4.4 km long.

The Hades (structures/terran/geometry/props/hades) becomes the Manticore, stations.json's mobile station (Modding.
MobileStations): no planet, it roams every system (two hours in each, a Terran ship wherever it is, GoF3's capital ship engines lit at its stern)
and is docked at where it is, its system the one of the orbit it is in, into
its own hangar (interiors.json), no Space Lounge ("bar": "none"): GoF3's own Hades hangar (hangar_room: the ShipSelectionB
room, GoF3's lighting baked in, at GoF3's scale like the ships). At HADES_SCALE of GoF3's (12.6 km would reach past the flight level's 15 km far plane).

build(out_dir, assets) -> (ships, stations, interiors): the ships.json, stations.json and interiors.json entries."""
import math, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np
import structures, hangar_room, ae4_meshgroup, ae4_scene, ae4_material, nozzle_outline, engine_meshes

K = 1231.49 / 23.02                       # game units per GoF3 unit (build_gof3_mod.K)
MAX_TURRETS = 8
MAX_ENGINES = 16                          # every nozzle lit (the Vossk battleship has 13, its freighter 14)
MESH_GLOW = 1.0                           # GoF3's engines' brightness in the remake (engineFx "meshGlow")
NOZZLE = 2.09                             # an engine helper's scale x this = its nozzle's radius (GoF3 units: the large
                                          # engine's body, which GoF3 sizes to the nozzle)
TURRET = {0: 48, 1: 49, 2: 48}            # the Hammerhead D2A2, the Vossk L'ksaar
ENGINE_COLOUR = {0: [1.0, 0.55, 0.22], 1: [0.55, 1.0, 0.2], 2: [0.22, 0.6, 1.0]}
RACE = {"terran": 0, "vossk": 1, "nivelian": 2}
CAPITALS = [   # race, model number, role, name, description
    ("terran", "000", "freighter", "Morpheus", "A Terran heavy freighter: the convoys' workhorse between the Terran systems."),
    ("terran", "001", "battleship", "Nemesis", "The Terran fleet's battleship, four kilometres of armour and gun turrets."),
    ("terran", "002", "frigate", "Proteus", "A Terran frigate, the battleships' escort and the patrols' flagship."),
    ("vossk", "000", "battleship", "Tiamat", "The Vossk Empire's battleship, bristling with turrets from bow to stern."),
    ("vossk", "001", "freighter", "Ashnan", "A Vossk freighter, carrying the Empire's goods and its armies' supplies."),
    ("vossk", "002", "frigate", "Absu", "A Vossk frigate, an engineers' ship that keeps the battle fleet flying."),
    ("nivelian", "000", "battleship", "Garuda", "The Nivelian battleship, the pride of the Nivelian fleet."),
    ("nivelian", "001", "freighter", "Varuna", "A Nivelian freighter, plying the trade routes of the Nivelian systems."),
    ("nivelian", "002", "frigate", "Agni", "A Nivelian frigate, fast for its size and heavily armed."),
    # GoF3's other large ships (props of its levels: convoys, fleets, backdrops; no names in its data, so named here after each
    # race's: Terran Greek, Vossk Mesopotamian, Nivelian Hindu). Left out, other ships' hulls again (their own meshes, the
    # same UV1 unwrap: lit by the other's light map they look the same): terran 005 (the Morpheus'), 006 (the Nemesis'),
    # 007 (the Proteus'), vossk 003 (the Tiamat's), nivelian 003 (the Garuda's, in four parts). Terran 003 stays: the
    # Morpheus' hull too, but its vertex colours darken it to a grey livery of its own.
    ("terran", "003", "freighter", "Hypnos", "A Terran freighter on the Morpheus' hull, in a dark grey livery."),
    ("terran", "004", "freighter", "Hermes", "A fast Terran transport, the convoys' courier between the systems."),
    ("terran", "008", "battleship", "Typhon", "The largest Terran warship, over eight kilometres from bow to stern."),
    ("terran", "009", "battleship", "Hyperion", "A Terran battlecruiser, built for speed as much as for its guns."),
    ("vossk", "004", "battleship", "Ereshkigal", "A Vossk dreadnought, six kilometres of the Empire's might."),
    ("vossk", "005", "frigate", "Nergal", "A Vossk frigate, a raider that hunts at the edges of the Empire."),
    ("nivelian", "004", "battleship", "Surya", "The great Nivelian carrier, six kilometres long."),
    ("nivelian", "005", "frigate", "Vayu", "A Nivelian frigate, swift and lightly armoured."),
]
# The light maps of the models without their own: most name the one they reuse in their .ae4model (structures.model_light_map,
# which convert reads by itself: terran 008 / 009 the 001's / 002's, vossk 004 / 005 the 000's / 002's, nivelian 005 the 002's,
# GoF3's own, found 2026-11-12; until then these were lit flat); terran 003 names none but reuses the 000's hull and unwrap;
# the Surya (nivelian 004) names none at all: flat (structures.FLAT_LIGHT; the race's default would light it half as bright
# again as its siblings)
LIGHT_FROM = {("terran", "003"): "structure_terran_largeship_000"}
FLAT = {("nivelian", "004")}
HADES_SCALE = 0.5
MANTICORE_SYSTEM = 14                     # its home, Magnetar (Dis, where every multiplayer pilot starts)
# It roams every system ("route": "any"), two hours in each before it moves on, so a pilot who leaves it can come back to it
# soon, its orbits there half an hour each; a Terran ship wherever it is ("race"); the star map marks where it is.
MANTICORE_STAY = 30
MANTICORE_SYSTEM_MINUTES = 120
ROOM_SCALE = K * 0.05                     # metres per GoF3 unit: the hangar at the ships' scale
# The Hades hangar's markers in GoF3 units (glTF space: hangar_room's frame, spot B's pad at the origin, GoF3's hall around it
# with spot A ~100 units ahead, +z): the pad's deck, the camera in front of the pad looking past it (the ship right of
# centre, like the game's hangars), the lit bay left of the pad (the right one holds GoF3's parked trading ship,
# hangar_tradingship_00). No "gate": GoF3's hall is closed (its transports and drones are animations, no ships fly
# through), so the remake runs no hangar flights here.
HANGAR_MARKERS_GOF3 = {"pad": [0, -5, 0], "camera": [12, 13, 42], "camera_target": [-4, 0, 0],
                       "parked_1": [-150, -4, 5], "light": [0, 80, 0]}
# The room's own light: the key light straight down from above the pad (the "light" marker), lighting hangar_room's BASE of the
# diffuse as GoF3's hangar lights add to its light maps (the floor brighter than the walls, the orange of the light maps
# tempered); with hangar_room.GLOW matched to GoF3's hangar (a reference video, 2026-11-28).
HANGAR_LIGHT = {"ambient": [0.1, 0.095, 0.09], "lightIntensity": 0.9}


def game(p, scale=1.0):
    """glTF space (the nose -z, GoF3 units) -> position_engine (+x the pilot's left, +z the nose), game units."""
    return [round(-p[0] * K * scale), round(p[1] * K * scale), round(-p[2] * K * scale)]


def astern(h):
    """An engine helper blowing astern (the effect is drawn backward from it; the Agni's nose thruster faces forward)."""
    return len(h) < 4 or h[3][2] > 0.5


def exhausts(glb, engines, scale, origin=(0.0, 0.0, 0.0)):
    """The exhaust mounts (slotType 3) of 'engines' [(name, helper)]: at the helper (position_engine from 'origin', x 'scale'),
    GoF3's engine effect at its helper's scale (fxScale) and its nozzle's shape measured on the hull ('outline', game units
    around the mount, position_engine's axes; nozzle_outline), 'glowSize' its extents (a round one without an outline)."""
    P, I = nozzle_outline.read_glb(glb)
    shapes = nozzle_outline.measure(P, I, [(h[0], h[1]) for _, h in engines], lambda s: NOZZLE * s)
    out = []
    for (_, h), shape in zip(engines, shapes):
        m = {"slotType": 3, "position_engine": game(np.asarray(h[0]) - np.asarray(origin), scale), "fxScale": round(h[1] * scale, 3)}
        r = round(h[1] * NOZZLE * K * scale)
        m["glowSize"] = [r, r, r * 3]
        if shape:
            pts = [(-x * K * scale, y * K * scale) for x, y in shape]          # glTF x -> position_engine's -x
            m["outline"] = [round(v, 1) for p in pts for v in p]
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            hw, hh = (max(xs) - min(xs)) / 2, (max(ys) - min(ys)) / 2
            m["glowSize"] = [round(hw), round(hh), round(max(hw, hh) * 3)]
        out.append(m)
    return out


def spread(items, n):
    """At most 'n' of 'items' spread evenly along the hull (sorted by z)."""
    items = sorted(items, key=lambda h: h[1][0][2])
    if len(items) <= n: return items
    return [items[round(i * (len(items) - 1) / (n - 1))] for i in range(n)]


def large_engine_fx(out_dir, assets, race, merged=None):
    """ships.json "engineFx" for GoF3's capital ship engine as GoF3 draws it (engine_meshes: vfx/engines/large/
    vfx_enigne_large_<race>: the glowing nozzle body, the hot core reaching behind it and the flat flare across the nozzle,
    each with its own mesh, textures and shader options; the remake's EngineFx draws them at each engine helper, sized by
    its "fxScale", the helper's scale)."""
    merged = merged or os.environ.get("GOF3_MERGED") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "romfs_merged")
    rel = engine_meshes.build(out_dir, assets, merged, f"vfx/engines/large/vfx_enigne_large_{race}.ae4scene", f"engine_large_{race}")
    return {"meshes": rel, "meshScale": round(K, 3), "meshGlow": MESH_GLOW} if rel else None


def build(out_dir, assets, log=print):
    os.makedirs(os.path.join(out_dir, "structures"), exist_ok=True)
    ships = []
    for race, n, role, name, desc in CAPITALS:
        model_dir = f"{assets}/structures/{race}/geometry/props/largeships/{n}"
        glb = f"structures/{race}_{n}.glb"
        light = (f"{assets}/structures/{race}/materials/multi/{LIGHT_FROM[(race, n)]}_light_ao.tga.ae4texture"
                 if (race, n) in LIGHT_FROM else structures.FLAT_LIGHT if (race, n) in FLAT else None)
        if not os.path.isdir(model_dir): log(f"capital {name}: no model ({model_dir})"); continue
        info = structures.convert(model_dir, f"structure_{race}_largeship_{n}", race, os.path.join(out_dir, glb), 2048, assets,
                                  light=light, log=log)
        size = np.asarray(info["max"]) - np.asarray(info["min"])
        length = float(size[2] * K)
        helpers = list(info["helpers"].items())
        turrets = spread([h for h in helpers if "_turret_" in h[0]], MAX_TURRETS)
        engines = spread([h for h in helpers if "engine" in h[0] and "_engines" not in h[0] and astern(h[1])], MAX_ENGINES)
        mounts = []
        for hname, h in turrets:
            m = {"slotType": 2, "position_engine": game(h[0])}
            up = h[2] if len(h) > 2 else None
            if up is not None:
                u = [-up[0], up[1], -up[2]]
                if u[1] < -0.7: m["upsideDown"] = True
                elif u[1] < 0.7: m["turretUp"] = [round(v, 3) for v in u]
            mounts.append(m)
        mounts += exhausts(os.path.join(out_dir, glb), engines, 1.0)
        rid = RACE[race]
        parked = role != "freighter"
        ships.append({
            "id": f"capital_{race}_{n}", "name": name, "description": desc, "race": rid,
            "armor": 20000 if parked else 4000, "cargo": 0, "handling": 10, "price": 0,
            "slots": {"primary": 0, "secondary": 0, "turret": len(turrets), "equipment": 0},
            "model": glb, "modelLength": round(length), "modelYaw": 180,
            "engineGlowRadius": 300, "engineGlowColor": ENGINE_COLOUR[rid], "engineFx": large_engine_fx(out_dir, assets, race),
            "mounts": mounts, "npcTurrets": [TURRET[rid]] * len(turrets),
            "traffic": {"capital": "battleship" if parked else "freighter"},
            "explosionScale": round(min(20.0, max(4.0, length * 0.05 / 250.0)), 1),
        })
        log(f"capital {name}: {round(length * 0.05)} m, {len(turrets)} turrets, {len(engines)} engines, {info['triangles']} triangles")

    # the Manticore: GoF3's Hades as a mobile station
    hades_dir = f"{assets}/structures/terran/geometry/props/hades"
    info = structures.convert(hades_dir, "structure_terran_hades_000", "terran", os.path.join(out_dir, "structures/hades.glb"), 4096, assets)
    size = np.asarray(info["max"]) - np.asarray(info["min"])
    centre = (np.asarray(info["max"]) + np.asarray(info["min"])) / 2   # the remake centres a station's model on its bounds
    engines = exhausts(os.path.join(out_dir, "structures/hades.glb"),
                       [(k, h) for k, h in sorted(info["helpers"].items()) if "_engine_" in k and astern(h)], HADES_SCALE, centre)
    for m in engines: del m["slotType"]                                        # (the station's "engines": exhausts by definition)
    stations = [{
        "id": "manticore", "system": MANTICORE_SYSTEM, "name": "Manticore", "techLevel": 10, "planet": 0, "looksLike": 70,
        "model": "structures/hades.glb", "modelSize": round(float(size.max()) * K * HADES_SCALE), "modelYaw": 180,
        "interior": "terran", "hangar": "manticore_hangar", "bar": "none",   # (no Space Lounge aboard)
        "mobile": {"route": "any", "stayMinutes": MANTICORE_STAY, "systemMinutes": MANTICORE_SYSTEM_MINUTES, "speed": 0.15,
                   "race": "terran", "engines": engines, "engineColor": ENGINE_COLOUR[0],
                   "engineFx": large_engine_fx(out_dir, assets, "terran")},
    }]
    room = hangar_room.convert(assets, os.path.join(out_dir, "structures/manticore_hangar.glb"), 4096, log)
    log(f"Manticore hangar: {room['triangles']} triangles")
    # Room metres, Unity's frame (glTFast mirrors x).
    markers = {k: [round(-v[0] * ROOM_SCALE, 2), round(v[1] * ROOM_SCALE, 2), round(v[2] * ROOM_SCALE, 2)]
               for k, v in HANGAR_MARKERS_GOF3.items()}
    interiors = [
        {"id": "manticore_hangar", "type": "hangar", "model": "structures/manticore_hangar.glb", "scale": round(ROOM_SCALE, 4),
         **HANGAR_LIGHT, "flights": False, "markers": markers,
         "particles": hangar_room.particles(assets, out_dir, ROOM_SCALE, log)},
    ]
    log(f"Manticore: {round(float(size.max()) * K * HADES_SCALE * 0.05)} m, {len(engines)} engines, roaming every system")
    return ships, stations, interiors


if __name__ == "__main__":
    import json
    out, assets = sys.argv[1], sys.argv[2]
    ships, stations, interiors = build(out, assets)
    json.dump({"ships": ships, "stations": stations, "interiors": interiors}, open(os.path.join(out, "capitals.json"), "w"), indent=1)
