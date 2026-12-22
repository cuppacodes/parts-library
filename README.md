# parts-library

Reusable parts and custom props for GTA V / FiveM builds (vehicles and MLO interiors), made in Blender by Python
(bpy + bmesh). Each part stands on its own: a build pulls this repo in at `parts/` (a git submodule: `cuppacodes/bfkaddi`, `cuppacodes/skiver-runt`;
a plain clone in an untracked MLO build), imports the part and maps its material keys to its own materials.

| folder | part | used by |
|---|---|---|
| `engines/pd130` | 1.9 PD turbo-diesel four + 02J transaxle, ~19k tris, cover on/off | BF Kaddi |
| `engines/detroit_6071.py` | GM Detroit Diesel 6-71 two-stroke straight six, four detail levels: cast block with hand-hole covers, two-piece rocker cover, ribbed Roots blower with governor and throttle linkage, oil-bath cleaner, exhaust log with studded ports, water manifold and thermostat, fuel filters and lines, dynamo, starter, belts and twisted-blade fan; ~13k / 4k / 1.9k / 0.85k tris | Skiver Runt |
| `wheels/bf_steel.py` | BF painted steel wheel (14" look, 8 vents, 4 nuts) + drum brake, ~5.1k tris | BF Kaddi |
| `wheels/rockstar_tyre.py` | Rockstar's tyre cut off a vanilla wheel, every LOD, fitted round any rim | BF Kaddi |
| `props/cargo.py` | cargo props: 20 l jerry can + rack holder, recovery board, 750 mm road cone (~0.4-1.0k tris each) | BF Kaddi |
| `props/fittings.py` | bolt-on fittings: round driving lamp (bezel proud of the glass), hollow chrome exhaust tip with insert, 52 mm gauge | BF Kaddi |
| `props/bar.py` | built-in home bar: back bar (cabinets, stone top, splashback, two shelves) + counter with foot rail, ~166 tris; axis-aligned boxes a room build feeds into its own mesh, plus collision boxes and footprints; `counter_boxes` gives the counter alone for a bar with no back bar (imports without bpy) | walkin_aprt (MLO), vinewood pawn shop (MLO) |
| `props/shopfit.py` | shop fittings: glass showcase counter runs (aluminium-framed cases on a cabinet base, service sections for tills), wall bays and gondolas of shelving, sign boards on a wall or hung on rods, fitted kitchen runs (units, worktop, inset sink and tap, wall cupboards), a kitchen island (units both sides, worktop overhang), glazed wall bays, walk-in showers (tray, glass screen, rain head), ~240 tris a 5-module counter; boxes, collision and stock slots like `bar.py` (imports without bpy) | walkin_aprt (MLO), vinewood pawn shop (MLO) |
| `props/display_deck.py` | shop window display deck: 0.45 m ivory plinth, granite top proud on three sides, recessed bronze kick, one collision box, ~22 tris; boxes like `bar.py` (imports without bpy) | vinewood pawn shop (MLO) |
| `props/fireplace.py` | built-in fireplace: chimney breast to the ceiling, travertine surround 1.2 m, black firebox with granite back, travertine mantel, granite hearth, ~76 tris; boxes like `bar.py` (imports without bpy) | vinewood pawn shop (MLO) |
| `props/tall_units.py` | full-height kitchen cupboards: 2.2 m larders on a recessed plinth, one bar handle a door, ~100 tris for 2.6 m; boxes like `bar.py` (imports without bpy) | vinewood pawn shop (MLO) |
| `props/wardrobe.py` | open wardrobe: 0.6 m deep ivory carcass, bronze hanging rail, shelf, shoe shelf, ~1 m bays, ~58 tris for 2 m; boxes like `bar.py` (imports without bpy) | vinewood pawn shop (MLO) |
| `props/pool.py` | raised pool basin: 0.25 m wall ring, travertine coping, tiled inside, basin floor and two corner steps, a flat double-faced water plane (visual only, no collision), ~92 tris for 7.7 x 5.2 m; boxes like `bar.py` (imports without bpy) | vinewood pawn shop (MLO) |
| `props/rounded_median.py` | round-ended planter with a road grade callback, stone cap, trim and inset soil | exterior streetscapes |
| `props/planter.py` | built-in planter: 0.6 m ivory box, travertine cap ring, soil top 0.08 m below the cap, ~60 tris; boxes like `bar.py` (imports without bpy) | vinewood pawn shop (MLO) |
| `props/fire_pit.py` | built-in fire pit: travertine square 0.45 m, granite top ring 0.3 m, sunken soil bed, ~66 tris; boxes like `bar.py` (imports without bpy) | vinewood pawn shop (MLO) |
| `props/pergola.py` | bronze pergola: 0.15 m square posts, two beams 0.12 x 0.25 m at 2.7 m, slats every 0.4 m, ~336 tris for 7.8 x 3.5 m; posts can be named per build to clear a door or a glass wall (imports without bpy) | vinewood pawn shop (MLO) |
| `props/bunting.py` | hanging paper flags, adjustable sag and curled hems, double-sided UV quads, 20 tris per flag (imports without bpy) | restaurant interiors |
| `props/koi.py` | small garden-pond koi (0.26 m): lofted oval body, two-lobed tail, dorsal and pectoral fins (double-sided), ~228 tris, plus its own skin textures drawn in Pillow (kohaku white with red patches, ogon orange); plain data, nose +y, a script swims it (imports without bpy) | vinewood pawn shop (MLO) |
| `props/stone_lantern.py` | Japanese garden stone lantern (kasuga style, 1.28 m): hexagonal foot, collared shaft, open fire box with six lit paper panes, hipped roof with upturned corners, jewel finial; flat-shaded, 702 tris; plain data plus collision boxes and a light point (imports without bpy) | vinewood pawn shop (MLO) |
| `lib/pipe_router.py` | A* pipe/hose router through a box (an engine bay) round BVH obstacles and earlier runs; `setup(ground, lo, hi)` first | BF Kaddi |
| `lib/geo.py` | bmesh Builder (boxes, cylinders, tubes, revolves, sheets, plates, bolts; world-scaled UVs, light-id vertex alpha, `xform` placement) + shape helpers | Skiver Runt |
| `tools/yft_stats.py` | bones, models, collisions, windows and tris per LOD of a built .yft (Sollumz) | BF Kaddi |
| `tools/vehicle_windows.py` | count a built .yft's vehicle_windows (breakable glass), gen8 or gen9 | BF Kaddi |
| `tools/lodpairs.py` | LOD n vs n+1 side by side at the switch distances, from preview renders | BF Kaddi |
| `tools/contact_sheet.py` | labelled grid of the preview renders in a folder (regex, columns, tile width) | walkin_aprt (MLO) |
| `tools/sign_tex.py` | sign artwork from text (title + smaller lines, border, two colours) at a board's aspect, saved as a DXT1 .dds with mipmaps for a texture dictionary; Pillow's bundled CC0 font. The words live in the build, not here | walkin_aprt (MLO) |
| `tools/prop_lineup.py` | prop lineup: each exported vanilla model (Sollumz XML) in a three-quarter view on a 1 m grid, diffuse textures from its folder or a shared one, LODs hidden | walkin_aprt (MLO) |

## Rules

- Procedural or our own work only: no bought, downloaded or ripped meshes and textures in here.
- Rockstar's data never goes in git. Parts that build on it (`rockstar_tyre`) read the car's own local dumps.
- Swappable stock parts are Rockstar's (the game's own tyres, mod-shop wheels, steering wheels, knobs...): reuse
  them, don't model them. Model what the game doesn't have, and put anything another car or interior could use here.
- No maker badges or lettering.
- Each part documents its frame (origin, axes, true metres), material keys and tri budget, and has a self-check
  (`blender -b --python <part>`) that builds it and asserts its envelope.

## Licence

The code is licensed under the GNU GPL v3 (see `LICENSE`). The reference photos in `engines/*/refs/` are Wikimedia
Commons files under their own licences, credited in each `refs/README.md`.
