"""Host-only checks of the foot paths. No robot needed, only a C compiler:

    python -m pytest -q -p no:embedded --noconftest test/test_gait_ground_contact.py

Compiles the real gait, IK and namespace defaults. Two planted feet on a rigid
floor cannot change their distance, so any change of it is a foot being dragged.
"""
import ctypes
import itertools
import math
import random
import shutil
import subprocess
from pathlib import Path

import pytest

COMPONENTS = Path(__file__).resolve().parents[1] / "components"
NAMESPACES = COMPONENTS / "hex_config_manager" / "namespaces"
CC = shutil.which("cc") or shutil.which("gcc")
pytestmark = pytest.mark.skipif(CC is None, reason="no host C compiler")

DT = 0.01  # the control loop period
WAVE, AUTO, TRIPOD = 2, 1, 0

STUBS = {
    "esp_err.h": "#pragma once\n#include <stdint.h>\n#include <stddef.h>\ntypedef int esp_err_t;\n"
                 "#define ESP_OK 0\n#define ESP_ERR_NO_MEM 0x101\n#define ESP_ERR_INVALID_ARG 0x102\n",
    "esp_log.h": "#pragma once\n" + "".join(f"#define ESP_LOG{c}(t, ...) ((void)(t))\n" for c in "EWID"),
    "nvs.h": '#pragma once\n#include "esp_err.h"\n#include <stdbool.h>\ntypedef uint32_t nvs_handle_t;\n',
}
HARNESS = r"""
#include <math.h>
#include <string.h>
#include "config_domain_defaults.h"
#include "gait_scheduler.h"
#include "swing_trajectory.h"
#include "leg.h"
static leg_geometry_config_t G; static gait_config_t C;
void robot_config_get_base_pose(int i,float*x,float*y,float*z,float*w){*x=G.mount_x[i];*y=G.mount_y[i];*z=G.mount_z[i];*w=G.mount_yaw[i];}
float robot_config_get_stance_out_m(int i){return G.stance_out[i];}
float robot_config_get_stance_fwd_m(int i){return G.stance_fwd[i];}
static leg_geometry_t LG[6]; leg_handle_t robot_config_get_leg(int i){return &LG[i];}
static gait_scheduler_t s; static swing_trajectory_t t;
/* same wiring as app_main() */
float start(void){
  config_load_leg_geometry_defaults(&G); config_load_gait_defaults(&C);
  for(int i=0;i<6;i++){LG[i].len_coxa=G.len_coxa[i];LG[i].len_femur=G.len_femur[i];LG[i].len_tibia=G.len_tibia[i];LG[i].tibia_offset_rad=1.5707963f;}
  gait_scheduler_init(&s,C.cycle_time_s); s.duty_factor_min=C.duty_factor_min; s.duty_factor_max=C.duty_factor_max;
  swing_trajectory_init(&t,C.step_length_m,C.clearance_height_m);
  t.y_range_m=C.y_range_m;t.z_min_m=C.z_min_m;t.z_max_m=C.z_max_m;t.max_yaw_per_cycle_rad=C.max_yaw_per_cycle_rad;t.turn_direction=C.turn_direction;
  return C.cycle_time_s;}
float clearance(void){return C.clearance_height_m;}
float step_length(void){return C.step_length_m;}
float max_yaw(void){return C.max_yaw_per_cycle_rad*C.turn_direction;}
float z_min(void){return C.z_min_m;}
/* returns S; xyz = foot targets, up = foot off the ground, q = joint angles, reach = leg stretch 0..1 */
float step(float vx,float vy,float wz,float z,int gait,int enable,int terrain,float knob,float dt,float*xyz,int*up,float*q,float*reach){
  user_command_t c;memset(&c,0,sizeof c);c.vx=vx;c.vy=vy;c.wz=wz;c.z_target=z;c.gait=(gait_type_t)gait;c.enable=enable;c.terrain_climb=terrain;c.step_scale=knob;
  s.feet_home=t.feet_home;gait_scheduler_update(&s,dt,&c);swing_trajectory_generate(&t,&s,&c);
  for(int i=0;i<6;i++){
    foot_position_t p=t.desired_positions[i];xyz[3*i]=p.x;xyz[3*i+1]=p.y;xyz[3*i+2]=p.z;up[i]=t.feet[i].swinging;
    leg_angles_t a;float l[3];leg_ik_solve_body(&LG[i],G.mount_x[i],G.mount_y[i],G.mount_z[i],G.mount_yaw[i],p.x,p.y,p.z,l,&a);
    q[3*i]=a.coxa;q[3*i+1]=a.femur;q[3*i+2]=a.tibia;
    reach[i]=hypotf(hypotf(l[0],l[1])-LG[i].len_coxa,l[2])/(LG[i].len_femur+LG[i].len_tibia);}
  return s.duty_factor;}
"""


@pytest.fixture(scope="module")
def gait(tmp_path_factory):
    d = tmp_path_factory.mktemp("gait")
    for name, text in STUBS.items():
        (d / name).write_text(text)
    (d / "harness.c").write_text(HARNESS)
    includes = sorted({f"-I{h.parent}" for h in COMPONENTS.glob("hex_*/**/*.h")})
    subprocess.run(
        [CC, "-std=gnu11", "-O1", "-w", "-include", "stdlib.h", "-shared", "-fPIC", f"-I{d}", *includes,
         str(d / "harness.c"),
         str(COMPONENTS / "hex_locomotion" / "gait_scheduler.c"),
         str(COMPONENTS / "hex_locomotion" / "swing_trajectory.c"),
         str(COMPONENTS / "hex_kinematics" / "leg.c"),
         str(NAMESPACES / "gait" / "config_domain_gait_defaults.c"),
         str(NAMESPACES / "leg_geom" / "config_domain_leg_geometry_defaults.c"),
         "-lm", "-o", str(d / "gait.so")], check=True)
    dll = ctypes.CDLL(str(d / "gait.so"))
    f = ctypes.c_float
    for name in ("start", "clearance", "step_length", "max_yaw", "z_min", "step"):
        getattr(dll, name).restype = f
    dll.step.argtypes = [f, f, f, f, ctypes.c_int, ctypes.c_int, ctypes.c_int, f, f] + [ctypes.c_void_p] * 4
    return dll


class Tick:
    def __init__(self, dll, vx=0.0, vy=0.0, wz=0.0, gait=AUTO, z=0.0, enable=1, terrain=0, knob=1.0, dt=DT):
        p, u, q, r = (ctypes.c_float * 18)(), (ctypes.c_int * 6)(), (ctypes.c_float * 18)(), (ctypes.c_float * 6)()
        self.duty = dll.step(vx, vy, wz, z, gait, enable, terrain, knob, dt, p, u, q, r)
        self.feet = [tuple(p[3 * i:3 * i + 3]) for i in range(6)]
        self.up, self.q, self.reach = [bool(v) for v in u], list(q), list(r)


def play(dll, script):
    """script: [(seconds, command)]"""
    dll.start()
    return [Tick(dll, **cmd) for seconds, cmd in script for _ in range(round(seconds / DT))]


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def drag(run):
    """Largest change of distance between two feet that stay planted (m per tick)."""
    worst = 0.0
    for a, b in zip(run, run[1:]):
        down = [i for i in range(6) if not a.up[i] and not b.up[i]]
        for i, j in itertools.combinations(down, 2):
            worst = max(worst, abs(dist(a.feet[i], a.feet[j]) - dist(b.feet[i], b.feet[j])))
    return worst


def stability_margin(tick):
    """Distance from the body centre to the edge of the support polygon (m, < 0 = tips)."""
    pts = sorted((x, y) for (x, y, _), up in zip(tick.feet, tick.up) if not up)

    def half(points):
        h = []
        for p in points:
            while len(h) > 1 and ((h[-1][0] - h[-2][0]) * (p[1] - h[-2][1])
                                  - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0])) <= 0:
                h.pop()
            h.append(p)
        return h[:-1]
    hull = half(pts) + half(pts[::-1])
    return min((a[0] * b[1] - a[1] * b[0]) / dist(a, b) for a, b in zip(hull, hull[1:] + hull[:1]))


STEADY = [dict(zip(("vx", "vy", "wz", "gait"), c)) for c in [
    (1, 0, 0, TRIPOD), (1, 0, 0, AUTO), (-1, 0, 0, AUTO), (0.5, 0, 0, AUTO), (0.5, 0, 0, WAVE), (0, 1, 0, AUTO),
    (0, 0, 1, TRIPOD), (0, 0, 1, AUTO), (0, 0, -0.6, AUTO), (1, 0, 1, AUTO), (0.7, -0.7, 1, AUTO),
    (0.4, 0.3, -0.5, AUTO), (0.15, 0, 0, AUTO), (0.3, 0, -0.8, WAVE)]]
STOP = {}
CHANGES = {
    "sudden start and stop": [(1.5, dict(vx=1)), (2, STOP)],
    "short tap": [(0.1, dict(vx=1)), (2, STOP)],
    "reversal": [(1.5, dict(vx=1)), (2, dict(vx=-1)), (2, STOP)],
    "walk to spin": [(1.5, dict(vx=1)), (1.5, dict(wz=1)), (1, dict(vy=-1)), (2, STOP)],
    "speed sweep": [(0.6, dict(vx=v / 10)) for v in (1, 4, 6, 9, 10, 7, 5, 3, 1)] + [(2, STOP)],
    "gait switch": [(1.2, dict(vx=.6, gait=g)) for g in (TRIPOD, WAVE, AUTO, TRIPOD, WAVE)] + [(2, STOP)],
    "restart while settling": [(1, dict(vx=1)), (0.3, STOP), (1, dict(vx=1)), (0.2, STOP), (1, dict(wz=-1)), (2, STOP)],
    "disarm and rearm": [(1.05, dict(vx=1)), (1, dict(vx=1, enable=0)), (1, dict(vx=1)), (2, STOP)],
}


@pytest.mark.parametrize("cmd", STEADY, ids=str)
def test_steady_gait(gait, cmd):
    cycle = gait.start()
    run = play(gait, [(12 * cycle, cmd)])
    assert drag(run) < 2e-5
    assert min(map(stability_margin, run)) > 0.05
    steady = run[len(run) // 2:]
    for i in range(6):
        z = [t.feet[i][2] for t in steady]
        assert max(z) - min(z) > 0.85 * gait.clearance(), f"leg {i} barely lifts"
    # landing: the foot already moves with the ground
    seen = 0
    for a, b in zip(steady, steady[1:]):
        for i in range(6):
            if a.up[i] and not b.up[i]:
                seen += 1
                for j in range(6):
                    if not a.up[j] and not b.up[j]:
                        assert abs(dist(a.feet[i], a.feet[j]) - dist(b.feet[i], b.feet[j])) / DT < 0.15
    assert seen


@pytest.mark.parametrize("name", CHANGES)
def test_changing_commands(gait, name):
    run = play(gait, CHANGES[name])
    assert drag(run) < 2e-5
    assert min(map(stability_margin, run)) > 0.04
    assert max(max(t.reach) for t in run) < 0.98
    # comes to rest, every foot down and back in place
    still = play(gait, [(0.05, STOP)])[-1]
    last = run[-1] if CHANGES[name][-1][1] == STOP else None
    assert last and not any(last.up)
    assert max(dist(a, b) for a, b in zip(last.feet, still.feet)) < 0.0015


def test_disarm_plants_the_feet_and_stops(gait):
    run = play(gait, [(1.05, dict(vx=1)), (1, dict(vx=1, enable=0))])
    stop = round(1.05 / DT)
    assert any(run[stop - 1].up) and not any(run[-1].up)
    for i in range(6):
        if not run[stop - 1].up[i]:
            assert dist(run[stop - 1].feet[i], run[-1].feet[i]) < 1e-6


@pytest.mark.parametrize("z", [-1, 0, 1])
def test_every_foot_target_is_within_reach(gait, z):
    for vx, vy, wz in itertools.product((-1, 0, 1), repeat=3):
        run = play(gait, [(2, dict(vx=vx, vy=vy, wz=wz, z=z))])
        assert max(max(t.reach) for t in run) < 0.995, (vx, vy, wz)


@pytest.mark.parametrize("cmd", STEADY, ids=str)
def test_joint_speed_with_default_config(gait, cmd):
    run = play(gait, [(5, cmd)])
    peak = max(abs(x - y) / DT for a, b in zip(run, run[1:]) for x, y in zip(a.q, b.q))
    assert peak < 10.5  # above motion_lim (5 rad/s): a guard against regressions, not a target


def joint_peak(run):
    return max(abs(x - y) / DT for a, b in zip(run, run[1:]) for x, y in zip(a.q, b.q))


def foot_jump(run):
    """Largest foot target change in one tick (m)."""
    return max(math.dist(p, q) for a, b in zip(run, run[1:]) for p, q in zip(a.feet, b.feet))


INTERRUPTIONS = {
    "stop": [(2, STOP)],
    "slow down": [(2, dict(vx=0.2))],
    "reversal": [(2, dict(vx=-1))],
    "disarm": [(1, dict(vx=1, enable=0))],
    "failsafe": [(1, dict(enable=0))],
    "disarm and rearm": [(0.08, dict(enable=0)), (2, STOP)],
}


@pytest.mark.parametrize("mode", [AUTO, TRIPOD, WAVE])
@pytest.mark.parametrize("name", INTERRUPTIONS)
def test_interrupting_a_step_is_smooth(gait, name, mode):
    """The command changes at any moment of a step: no foot slams down or jumps."""
    cycle = gait.start()
    for k in range(0, round(2 * cycle / DT), 3):
        for cmd in (dict(vx=1), dict(vy=1), dict(wz=1)):
            tail = [(t, dict(c, gait=mode)) for t, c in INTERRUPTIONS[name]]
            run = play(gait, [(4 * cycle + k * DT, dict(cmd, gait=mode))] + tail)
            assert joint_peak(run) < 13.0, (k, cmd)
            assert foot_jump(run) < 0.016, (k, cmd)


def test_rearming_brings_the_feet_home(gait):
    home = play(gait, [(0.05, STOP)])[-1]
    run = play(gait, [(1.05, dict(vx=1)), (3, dict(enable=0)), (3, STOP)])
    assert not any(run[-1].up)
    assert max(dist(a, b) for a, b in zip(run[-1].feet, home.feet)) < 0.0015


@pytest.mark.parametrize("cmd", [dict(vx=1), dict(vx=-1), dict(vy=1), dict(vy=-1), dict(wz=1), dict(wz=-1)], ids=str)
def test_body_goes_where_it_is_told(gait, cmd):
    """Planted feet move opposite to the body: check direction and distance."""
    cycle = gait.start()
    run = play(gait, [(12 * cycle, dict(cmd, gait=TRIPOD))])
    steady = run[len(run) // 2:]
    x = y = yaw = 0.0
    for a, b in zip(steady, steady[1:]):
        down = [i for i in range(6) if not a.up[i] and not b.up[i]]
        if not down:
            continue
        n = len(down)
        ax, ay = sum(a.feet[i][0] for i in down) / n, sum(a.feet[i][1] for i in down) / n
        bx, by = sum(b.feet[i][0] for i in down) / n, sum(b.feet[i][1] for i in down) / n
        turn = sum((a.feet[i][0] - ax) * (b.feet[i][1] - by) - (a.feet[i][1] - ay) * (b.feet[i][0] - bx) for i in down) \
            / sum(dist(a.feet[i], (ax, ay)) ** 2 for i in down)
        yaw -= turn
        x -= bx - ax + turn * ay
        y -= by - ay - turn * ax
    # two half-cycles of support per cycle; ticks where the tripods swap are not counted
    strides = 2 * len(steady) * DT / cycle
    rate = 1.0 if "wz" not in cmd else 0.5  # turning on the spot runs the phase at half pace
    for got, axis, full in ((x, "vx", gait.step_length()), (y, "vy", gait.step_length()), (yaw, "wz", gait.max_yaw())):
        want = cmd.get(axis, 0) * full * strides * rate
        assert abs(got - want) < 0.12 * full * strides, axis


@pytest.mark.parametrize("terrain", [0, 1])
def test_low_stance_leaves_room_for_the_middle_legs(gait, terrain):
    """Body under 75 mm, or feet lifted closer than 35 mm to the hips, folds the middle legs into the cover."""
    assert gait.z_min() <= -0.075 + 1e-6
    for cmd in (dict(vx=1), dict(vy=1), dict(vy=-1), dict(wz=1)):
        run = play(gait, [(3, dict(cmd, z=-1, terrain=terrain))])
        assert max(p[2] for t in run for p in t.feet) < -0.0349


def test_terrain_mode_lifts_higher_when_there_is_room(gait):
    run = play(gait, [(3, dict(vx=1, z=0, terrain=1))])
    z = [p[2] for t in run for p in t.feet]
    assert max(z) - min(z) > 1.4 * gait.clearance()


FULL = [dict(vx=1), dict(vy=1), dict(vy=-1), dict(wz=1), dict(vx=0.7, vy=0.7)]


def check_restart(run, what):
    assert max(max(t.reach) for t in run) < 0.98, what
    assert min(map(stability_margin, run)) > 0.03, what
    assert joint_peak(run) < 14.0, what
    assert drag(run) < 2e-5, what


@pytest.mark.parametrize("mode", [AUTO, TRIPOD, WAVE])
def test_pushing_the_stick_again_after_any_pause(gait, mode):
    for cmd in FULL:
        for pause in range(2, 200, 6):
            c = dict(cmd, gait=mode)
            run = play(gait, [(1.37, c), (pause * DT, dict(gait=mode)), (1.6, c)])
            check_restart(run, (cmd, pause))


@pytest.mark.parametrize("mode", [AUTO, TRIPOD, WAVE])
def test_rearming_with_the_stick_held(gait, mode):
    for cmd, again in itertools.product(FULL[:4], repeat=2):
        for k in range(0, 100, 9):
            c, d = dict(cmd, gait=mode), dict(again, gait=mode)
            run = play(gait, [(1.5 + k * DT, c), (0.05 + k * DT / 2, dict(c, enable=0)), (3, d)])
            check_restart(run, (cmd, again, k))
            assert dist(run[-1].feet[0], run[-30].feet[0]) > 1e-4, "never starts walking again"


@pytest.mark.parametrize("mode", [AUTO, TRIPOD, WAVE])
def test_quick_radio_dropouts_and_gait_switches(gait, mode):
    for cmd in FULL:
        for k in range(3, 60, 7):
            c = dict(cmd, gait=mode)
            drops = [(k * DT, dict(enable=0, gait=mode)), ((63 - k) * DT, c)] * 5
            check_restart(play(gait, [(1.5, c)] + drops + [(2, c)]), ("dropouts", cmd, k))
            other = dict(cmd, gait=(mode + 1) % 3)
            check_restart(play(gait, [(1.2 + k * DT, c), (2.5, other), (2.5, c)]), ("switch", cmd, k))


def test_operator_switches_do_what_they_say(gait):
    cycle = gait.start()

    def most_up(mode):
        return max(sum(t.up) for t in play(gait, [(12 * cycle, dict(vx=0.5, gait=mode))]))
    assert most_up(WAVE) == 2 and most_up(TRIPOD) == 3
    # tripod keeps its long swing at half speed, normal mode does not
    assert play(gait, [(3, dict(vx=0.5, gait=TRIPOD))])[-1].duty > 0.49
    assert play(gait, [(3, dict(vx=0.5, gait=AUTO))])[-1].duty < 0.45

    def reach_of_step(knob):
        x = [t.feet[1][0] for t in play(gait, [(6, dict(vx=1, gait=TRIPOD, knob=knob))])[-300:]]
        return max(x) - min(x)
    assert 0.35 < reach_of_step(0.4) / reach_of_step(1.0) < 0.5
    low, high = (play(gait, [(0.1, dict(z=z))])[-1].feet[0][2] for z in (-1, 1))
    assert high < low - 0.05  # z_target +1 = body high = feet further below it
    # a slow step knob does not slow down coming to rest
    run = play(gait, [(4, dict(vx=1, knob=0.2)), (2.5, dict(knob=0.2))])
    assert not any(any(t.up) for t in run[-20:])
    home = play(gait, [(0.05, STOP)])[-1]
    assert max(dist(a, b) for a, b in zip(run[-1].feet, home.feet)) < 0.0015


def test_terrain_switch_in_mid_step_does_not_jerk_the_foot(gait):
    for k in range(0, 100, 3):
        for a, b in ((0, 1), (1, 0)):
            run = play(gait, [(1.5 + k * DT, dict(vx=1, terrain=a)), (1, dict(vx=1, terrain=b))])
            assert foot_jump(run) < 0.016


@pytest.mark.parametrize("seed", range(4))
def test_random_command_sequences(gait, seed):
    """Anything a driver or a bad radio link can do, in any order (fixed seeds)."""
    rnd = random.Random(seed)
    for _ in range(150):
        script = []
        for _ in range(rnd.randint(3, 9)):
            c = dict(vx=rnd.choice((-1, -0.6, 0, 0.3, 1)), vy=rnd.choice((-1, 0, 0, 0.5, 1)),
                     wz=rnd.choice((-1, 0, 0, 0.6, 1)), gait=rnd.choice((TRIPOD, AUTO, AUTO, WAVE)),
                     enable=int(rnd.random() > 0.25), terrain=int(rnd.random() < 0.2), knob=rnd.choice((1, 1, 0.5, 0.2)))
            if rnd.random() < 0.3:
                c.update(vx=0, vy=0, wz=0)
            script.append((rnd.choice((0.05, 0.2, 0.5, 1, 1.6, 2.5)), c))
        run = play(gait, script)
        assert max(max(t.reach) for t in run) < 0.985, script
        assert min(map(stability_margin, run)) > 0.02, script
        assert joint_peak(run) < 21.0, script  # rare: a leg that has to step late
        assert drag(run) < 2e-5, script


@pytest.mark.parametrize("dt", [0.01, 0.02, 0.04, 0.05])
def test_robot_starts_again_even_with_a_slow_loop(gait, dt):
    """Homing after a disarm must end at any loop rate, or the stick would stay ignored."""
    for k in range(40):
        gait.start()
        for seconds, cmd in ((1 + k * dt, dict(vx=1)), (0.15 + k % 7 * dt, dict(enable=0)), (4, dict(vx=1))):
            last = [Tick(gait, dt=dt, **cmd) for _ in range(round(seconds / dt))]
        x = [t.feet[0][0] for t in last[len(last) // 2:]]
        assert max(x) - min(x) > 0.05, k


def test_restarts_with_a_raised_body_stay_within_reach(gait):
    rnd = random.Random(1)
    for _ in range(300):
        script = [(rnd.choice((0.05, 0.3, 0.7, 1.2, 2)),
                   dict(vx=rnd.choice((-1, 0, 1)), vy=rnd.choice((-1, 0, 1)), wz=rnd.choice((-1, 0, 0, 1)),
                        gait=rnd.choice((0, 1, 2)), enable=int(rnd.random() > 0.25), z=0.5)) for _ in range(6)]
        assert max(max(t.reach) for t in play(gait, script)) < 1.0, script
