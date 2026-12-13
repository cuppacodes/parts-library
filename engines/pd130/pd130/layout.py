"""Shared engine-local numbers (metres): see README for the frame."""

BORES = (-0.132, -0.044, 0.044, 0.132)  # 88 mm bore spacing, x of each cylinder
DECK = 0.22  # block deck height above the crank axis
HEAD_TOP = 0.35

ANCHORS = {  # where body-side parts connect (pipe ends / flanges), engine-local
    "ds_left": (-0.585, -0.19, -0.12),  # driveshaft flange at the gearbox end, faces -X
    "ds_right": (-0.205, -0.19, -0.12),  # driveshaft flange on the other side of the diff, faces +X
    "downpipe_end": (-0.17, -0.29, -0.15),  # exhaust outlet flange behind the sump, faces back (-Y) and down
    "ic_out": (-0.262, 0.215, -0.10),  # turbo -> intercooler pipe end, faces down
    "ic_in": (-0.205, 0.215, -0.12),  # intercooler -> intake pipe end, faces down
    "air_in": (0.42, -0.20, 0.22),  # turbo inlet hose end, faces +X
    "mount_r": (0.42, 0.0, 0.30),  # engine mount body-side face, faces +X
    "rad_top": (-0.265, 0.265, 0.30),  # upper coolant hose stub end, faces +Y
    "rad_bottom": (-0.15, 0.265, 0.06),  # lower coolant hose stub end, faces +Y
}
