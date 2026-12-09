"""Keyframed exercise motions (side view faces right; y grows downward; floor at 236).
seq = [(key, seconds to reach it, easing)]; the first entry is where the loop starts.
Timing follows normal strength tempo: controlled lowering (~1.2 s), short pause, faster lift."""
import math
from render import add, sub, mul, ang_dir, ANK_Y, FLOOR

A = (104, ANK_Y)          # front ankle, planted
STAND = dict(hip=(100, 136), torso=2, ank=A)
HANG = dict(arm=(178, 176))

def bar_on_back(j):       # high-bar squat: bar sits on the upper back, just behind the neck
    ax = j["tdir"]; back = (-(-ax[1]), -ax[0]) if False else (ax[1], -ax[0])
    if back[0] > 0: back = mul(back, -1)
    return add(add(j["sh"], mul(back, 9)), mul(ax, -3))

def walk_keys(stride=24, lift=10, lean=4, arms=False, run=False):
    """Gait cycle in place: 4 keyframes per step, legs swap each half."""
    keys = []
    for i in range(8):
        ph = i / 8 * 2 * math.pi
        hip_y = 137 - (3 if run else 2) * math.cos(2 * ph) - (6 if run else 0)
        def foot(p):
            x = 102 + stride * math.sin(p)
            y = ANK_Y - (lift * math.cos(p) if math.cos(p) > 0 else 0)  # lifted while swinging forward
            return (x, y)
        f1 = foot(ph); f2 = foot(ph + math.pi)
        k = dict(hip=(100, hip_y), torso=lean, ank=f1, ank2=f2)
        if run:
            sw = 38 * math.sin(ph)
            k["arm"] = (180 - sw, 95 - sw); k["arm2"] = (180 + sw, 95 + sw)
        elif arms:
            sw = 6 * math.sin(ph)
            k["arm"] = (178 + sw, 177 + sw); k["arm2"] = (178 - sw, 177 - sw)
        keys.append(k)
    return keys

MOVES = {
    # Back squat: hips back and down, knees track over toes, torso ~40°, thighs to parallel.
    "squat": dict(
        grip=30,
        eq={"plate": bar_on_back},
        keys=[dict(hip=(100, 136), torso=8, ank=A, hand=(98, 84), elbow_pref=(0, 1), head_tilt=-6),
              dict(hip=(70, 181), torso=42, ank=A, hand=(104, 141), elbow_pref=(0, 1), head_tilt=-30)],
        seq=[(0, 0, "inout"), (0, 0.35, "lin"), (1, 1.25, "inout"), (1, 0.15, "lin"), (0, 0.9, "inout")],
    ),
    # Conventional deadlift: bar over mid-foot, straight arms, hips and shoulders rise together.
    "hinge": dict(
        grip=24,
        eq={"plate": "hand"},
        keys=[dict(hip=(88, 186), torso=50, ank=A, hand=(122, 214), elbow_pref=(1, 1), head_tilt=-35),
              dict(hip=(100, 136), torso=1, ank=A, hand=(106, 152), elbow_pref=(1, 1))],
        seq=[(0, 0, "inout"), (0, 0.3, "lin"), (1, 1.0, "inout"), (1, 0.35, "lin"), (0, 1.15, "inout")],
        still=14,
    ),
    # Reverse lunge with dumbbells (as in the reference clip): step back, back knee toward the floor.
    "lunge": dict(
        eq={"db": True, "db2": True},
        keys=[dict(STAND, ank=(110, ANK_Y), ank2=(98, ANK_Y), hand=(104, 150), hand2=(98, 150)),
              dict(hip=(86, 150), torso=4, ank=(110, ANK_Y), ank2=(56, 216), toe2=(70, 234), knee2_pref=(0, 1), hand=(92, 166), hand2=(86, 166)),
              dict(hip=(70, 180), torso=5, ank=(110, ANK_Y), ank2=(24, 214), toe2=(40, 234), knee2_pref=(0, 1), hand=(78, 200), hand2=(72, 200))],
        seq=[(0, 0, "inout"), (0, 0.3, "lin"), (1, 0.55, "inout"), (2, 0.55, "out"), (2, 0.15, "lin"), (1, 0.5, "in"), (0, 0.55, "inout")],
        still=22,
    ),
    # Bench press: lowers to the lower chest, elbows ~50°, presses back over the shoulders.
    "horizontal_press": dict(
        grip=30,
        eq={"bench": True, "plate": "hand"}, face_up=True,
        keys=[dict(hip=(64, 186), torso=90, ank=(36, ANK_Y), knee_pref=(0, -1), toe=(52, 234), hand=(120, 124), elbow_pref=(0, 1), head_tilt=8),
              dict(hip=(64, 186), torso=90, ank=(36, ANK_Y), knee_pref=(0, -1), toe=(52, 234), hand=(110, 164), elbow_pref=(0, 1), head_tilt=8)],
        seq=[(0, 0, "inout"), (0, 0.3, "lin"), (1, 1.2, "inout"), (1, 0.15, "lin"), (0, 0.85, "inout")],
    ),
    # Standing overhead press: bar from the front rack, head moves back, then locks out over mid-foot.
    "vertical_press": dict(
        grip=23,
        eq={"plate": "hand"},
        keys=[dict(hip=(100, 136), torso=-2, ank=A, hand=(118, 84), elbow_pref=(1, 1)),
              dict(hip=(101, 136), torso=-5, ank=A, hand=(112, 50), elbow_pref=(1, 1), head_tilt=-12),
              dict(hip=(100, 136), torso=1, ank=A, hand=(104, 21), elbow_pref=(1, 0))],
        seq=[(0, 0, "inout"), (0, 0.3, "lin"), (1, 0.45, "in"), (2, 0.45, "out"), (2, 0.3, "lin"), (1, 0.55, "in"), (0, 0.55, "out")],
        still=17,
    ),
    # Push-up: rigid plank, chest to just above the floor, elbows ~45°.
    "push_up": dict(
        grip=22,
        face_down=True,
        keys=[dict(line=((46, 226), 21.5), torso=0, hand=(180, 231), elbow_pref=(-1, 0), toe=(36, 234)),
              dict(line=((46, 226), 6.5), torso=0, hand=(180, 231), elbow_pref=(-1, -1), toe=(36, 234))],
        seq=[(0, 0, "inout"), (0, 0.3, "lin"), (1, 1.1, "inout"), (1, 0.12, "lin"), (0, 0.8, "inout")],
    ),
    # Barbell row: hinged ~55°, pulls the bar to the lower ribs, elbows travel back.
    "horizontal_pull": dict(
        grip=24,
        eq={"plate": "hand"},
        keys=[dict(hip=(80, 152), torso=58, ank=A, hand=(126, 192), elbow_pref=(1, 1), head_tilt=-30),
              dict(hip=(80, 152), torso=56, ank=A, hand=(112, 150), elbow_pref=(-1, -1), head_tilt=-30)],
        seq=[(0, 0, "inout"), (0, 0.3, "lin"), (1, 0.7, "out"), (1, 0.25, "lin"), (0, 1.0, "inout")],
    ),
    # Pull-up (as in the reference clip): dead hang to chin over the bar, slight lean back at the top.
    "vertical_pull": dict(
        grip=30,
        eq={"pullbar": True}, floor=False,
        keys=[dict(sh=(100, 95), torso=-4, hand=(106, 34), elbow_pref=(1, 0), legs=(172, 232), legs2=(178, 238)),
              dict(sh=(97, 45), torso=-14, hand=(106, 34), elbow_pref=(1, 1), legs=(164, 228), legs2=(170, 234), head_tilt=12)],
        seq=[(0, 0, "inout"), (0, 0.3, "lin"), (1, 0.95, "inout"), (1, 0.2, "lin"), (0, 1.2, "inout")],
    ),
    # Biceps curl: upper arm stays at the side, forearm rises to the shoulder.
    "curl": dict(
        eq={"db": True, "db2": True},
        keys=[dict(STAND, arm=(178, 176), arm2=(178, 176)),
              dict(STAND, arm=(172, 28), arm2=(172, 28))],
        seq=[(0, 0, "inout"), (0, 0.25, "lin"), (1, 0.8, "inout"), (1, 0.2, "lin"), (0, 1.1, "inout")],
    ),
    # Overhead triceps extension: elbows point up, the dumbbell lowers behind the head.
    "triceps": dict(
        eq={"db": True},
        keys=[dict(STAND, arm=(-8, -4), arm2=(-12, -6)),
              dict(STAND, arm=(-8, -150), arm2=(-12, -152))],
        seq=[(0, 0, "inout"), (0, 0.25, "lin"), (1, 1.0, "inout"), (1, 0.15, "lin"), (0, 0.8, "inout")],
    ),
    # Lateral raise (front view): arms rise to shoulder height with soft elbows.
    "lateral_raise": dict(
        view="front",
        keys=[dict(hip_y=136, spread=2, arm=8, bend=6, db=True), dict(hip_y=136, spread=2, arm=86, bend=12, db=True)],
        seq=[(0, 0, "inout"), (0, 0.3, "lin"), (1, 0.8, "inout"), (1, 0.2, "lin"), (0, 1.1, "inout")],
    ),
    # Standing calf raise: rise onto the balls of the feet, pause, lower slowly.
    "calf": dict(
        keys=[dict(STAND, arm=(178, 176), toe=(124, 234)),
              dict(hip=(101, 122), torso=2, ank=(106, ANK_Y - 13), toe=(124, 234), arm=(178, 176))],
        seq=[(0, 0, "inout"), (0, 0.3, "lin"), (1, 0.55, "out"), (1, 0.4, "lin"), (0, 0.9, "inout")],
    ),
    # Forearm plank: a held position with slow breathing.
    "core": dict(
        grip=10,
        face_down=True,
        keys=[dict(line=((40, 228), 13.0), torso=0, hand=(214, 231), elbow_pref=(0, 1), toe=(30, 234)),
              dict(line=((40, 228), 13.8), torso=0, hand=(214, 231), elbow_pref=(0, 1), toe=(30, 234))],
        seq=[(0, 0, "inout"), (1, 1.6, "inout"), (0, 1.6, "inout")],
    ),
    # Farmer's carry: upright walk with a dumbbell in each hand.
    "carry": dict(eq={"db": True, "db2": True}, keys=walk_keys(stride=22, lift=9, lean=2, arms=True),
                  seq=[(i, 0.15, "lin") for i in range(8)]),
    # Running: forward lean, knee drive, arms swing at ~90°.
    "cardio": dict(keys=walk_keys(stride=30, lift=24, lean=9, run=True), seq=[(i, 0.09, "lin") for i in range(8)]),
    # Mobility: reach overhead, then hinge into a forward fold.
    "mobility": dict(
        grip=12,
        keys=[dict(STAND, arm=(178, 176), arm2=(178, 176)),
              dict(hip=(100, 134), torso=-4, ank=A, arm=(-4, -2), arm2=(-8, -6), head_tilt=-15),
              dict(hip=(86, 140), torso=118, ank=A, hand=(126, 214), hand2=(122, 214), elbow_pref=(1, 0))],
        seq=[(0, 0, "inout"), (0, 0.3, "lin"), (1, 0.8, "inout"), (1, 0.4, "lin"), (2, 1.1, "inout"), (2, 0.6, "lin"), (0, 1.0, "inout")],
        still=30,
    ),
    # General warm-up: jumping jacks (front view).
    "general": dict(
        view="front",
        keys=[dict(hip_y=136, spread=2, arm=6, bend=4), dict(hip_y=128, spread=14, arm=100, bend=6, lift=-8),
              dict(hip_y=134, spread=26, arm=168, bend=4)],
        seq=[(0, 0, "inout"), (1, 0.18, "out"), (2, 0.18, "in"), (2, 0.08, "lin"), (1, 0.18, "out"), (0, 0.18, "in"), (0, 0.08, "lin")],
    ),
}
