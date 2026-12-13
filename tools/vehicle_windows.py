"""How many vehicle_windows (the shatter-glass list GTA needs for breakable windows) each built .yft carries, gen8 or
gen9, read with Sollumz's szio:  blender -b --python vehicle_windows.py -- <a.yft> [<b.yft> ...]"""
import sys
from szio.gta5.assets import try_load_asset
for f in sys.argv[sys.argv.index("--") + 1:]:
    r = try_load_asset(f, return_target=True)
    if r is None:
        print(f, "-> could not load"); continue
    a, t = r
    vw = getattr(a, "vehicle_windows", None)
    print(f, t, "vehicle_windows:", None if vw is None else len(vw))
