"""Bike and rider in numbers: X right, Y forward, Z up, metres; the origin lies on the ground between the wheels. The same numbers are written into rider.json for src/game/rig.ts."""
import numpy as np
norm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
def rx(a): c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def ry(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rz(a): c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def about(a, t): x, y, z = norm(np.asarray(a, float)); K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]]); return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K
def align(a, b): c = np.cross(a, b); s = np.linalg.norm(c); return np.eye(3) if s < 1e-9 else about(c, np.arctan2(s, a @ b))
# --- the bike: 63 degrees of head angle, 200 mm of travel at both ends, wheels of 29 inches
RW = .368; REAR = np.array([0, -.628, RW]); FRONT = np.array([0, .642, RW]); BB = np.array([0, -.182, .348]); HA = np.radians(63.); FORK = np.array([0, -np.cos(HA), np.sin(HA)]); OFFS = np.array([0, np.sin(HA), np.cos(HA)]) * .046; STEER = FRONT - OFFS   # a point on the axis of the steering
on = lambda d: STEER + FORK * d
HEAD0, HEAD1 = on(.585), on(.695); BARC = on(.775) + np.array([0, .046, .006]); PIVOT = np.array([0, -.150, .450]); CRANK = .165; SADDLE = np.array([0, -.395, .835])
GRIP = {'l': np.array([-.335, BARC[1] - .038, BARC[2] + .034]), 'r': np.array([.335, BARC[1] - .038, BARC[2] + .034])}
PEDX = .128; PEDAL = {'l': BB + [-PEDX, CRANK, 0], 'r': BB + [PEDX, -CRANK, 0]}   # cranks level, left foot first
# --- the attack position: how far each part of the trunk leans forward (rad)
POSE = {'hip': np.array([0, -.40, 1.0]), 'pelvis': np.radians(33), 'spine_01': np.radians(41), 'spine_02': np.radians(48), 'spine_03': np.radians(50), 'neck_01': np.radians(27), 'head': np.radians(6), 'shrug': np.radians(10), 'lift': np.radians(4)}
def hand_axes(s):   # x to the right, y towards the knuckles, z the back of the hand
    sx = -1 if s == 'l' else 1; x = norm(np.array([1., -sx * .10, -sx * .06 * -1])); y = norm(np.array([0, .84, -.42]) - x * (x @ np.array([0, .84, -.42]))); return np.stack([x, y, np.cross(x, y)], 1)
def foot_axes(s): sx = -1 if s == 'l' else 1; return rz(-sx * np.radians(8)) @ rx(np.radians(7))
def two(a, c, l1, l2, pole):
    """Where the middle joint of two bones lies that reach from a to c and bend towards `pole`."""
    d = c - a; L = min(np.linalg.norm(d), (l1 + l2) * .9995); u = norm(d); x = (l1 * l1 - l2 * l2 + L * L) / (2 * L); h = np.sqrt(max(0, l1 * l1 - x * x)); p = pole - u * (pole @ u); return a + u * x + norm(p) * h
def _ax(d, h): y = norm(d); x = norm(h - y * (h @ y)); return np.stack([x, y, np.cross(x, y)], 1)
def hinge(a, b, c, side=None):
    n = np.cross(b - a, c - b)
    if side is not None: n = np.asarray(side, float) if np.linalg.norm(n) < .02 * np.linalg.norm(b - a) * np.linalg.norm(c - b) * 40 else n; n = n * (1 if n @ np.asarray(side, float) >= 0 else -1)
    return norm(n)
def limb(a, b, c, side=None): return (_ax(b - a, hinge(a, b, c, side)), a)
def limb2(a, b, c, side=None): return (_ax(c - b, hinge(a, b, c, side)), b)
