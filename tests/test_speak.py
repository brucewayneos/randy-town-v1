"""Speaking: nods land on word beats, the hand goes to the listener, the mouth opens on words."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for sub in ("bounce/tools", "bounce/core", "bounce/moves", "bounce/camera"):
    sys.path.insert(0, os.path.join(ROOT, sub))
import anim  # noqa: E402
import speak as SP  # noqa: E402
import shots as C  # noqa: E402


def _beat():
    words = "Leo, you broke my phone!".split()
    wt = [0.2 + 0.4 * k for k in range(len(words))]
    return {"text": " ".join(words), "_wt": wt, "_we": [t + 0.3 for t in wt]}


def _scene():
    S = anim.Scene("t", duration=3.0, set_name="baseplate")
    mia = S.actor("mia", avatar="mia", x=2.5, y=0.0, yaw=90)
    leo = S.actor("leo", avatar="leo", x=-2.5, y=0.0, yaw=-90)
    return S, {"mia": mia, "leo": leo}


def test_lines_attributed():
    S, actors = _scene()
    b = _beat()
    b["say"] = [{"who": "mia", "to": "leo"}]
    (ln,) = SP.lines_for(b, 0.0, actors)
    assert (ln.who, ln.to) == ("mia", "leo")


def test_nods_and_point():
    S, actors = _scene()
    b = _beat()
    b["say"] = [{"who": "mia", "to": "leo"}]
    lines = SP.lines_for(b, 0.0, actors)
    talk = SP.apply(S, actors, lines, {}, 3.0)
    C.shot(S, 0.0, actors["leo"], size="medium", az=90)          # a camera that looks at both from the side
    SP.apply_points(S, actors, lines, {}, 3.0)
    mia, leo = actors["mia"], actors["leo"]
    nods = [t for t, _ in SP._nod_beats(lines[0])]
    assert len(nods) >= 2
    t = nods[0] + 0.1
    assert abs(mia.value("head.nod", t) - mia.value("head.nod", 0.0)) > 1.0
    assert len(talk["mia"]) == 5
    pts = SP._point_times(lines[0], "leo")
    assert pts and pts[0] == b["_wt"][0]                # "Leo," names the listener
    assert max(mia.value("rarm.swing", pts[0] + 0.3), mia.value("larm.swing", pts[0] + 0.3)) > 60   # arm up
    assert abs(mia.value("rarm.swing", 2.8)) < 1.0 and abs(mia.value("larm.swing", 2.8)) < 1.0   # and lowered again


def test_busy_arm_never_points():
    S, actors = _scene()
    b = _beat()
    b["say"] = [{"who": "mia", "to": "leo"}]
    lines = SP.lines_for(b, 0.0, actors)
    SP.apply(S, actors, lines, {"mia": [(0.0, 3.0)]}, 3.0)
    C.shot(S, 0.0, actors["leo"], size="medium", az=90)
    SP.apply_points(S, actors, lines, {"mia": [(0.0, 3.0)]}, 3.0)
    assert abs(actors["mia"].value("rarm.swing", 0.55)) < 1.0


def test_director_dialogue_covers_and_reads():
    import director as D
    import shot_check as SC
    S, actors = _scene()
    S.aspect = 9 / 16
    b = _beat()
    b["say"] = [{"who": "mia", "to": "leo", "from": 0, "until": 2}, {"who": "leo", "to": "mia", "from": 3, "until": 4}]
    lines = SP.lines_for(b, 0.0, actors)
    SP.apply(S, actors, lines, {}, 3.0)
    n = D.direct(S, 1, actors, lines, [], [], [], 3.0)
    kinds = [c.info["kind"] for _, c in sorted(S.cuts, key=lambda c: c[0])]
    assert n >= 2 and "ots" in kinds
    assert SC.check(S) == []
    assert all(b - a <= 2.3 for (a, _), (b, _) in zip(sorted(S.cuts, key=lambda c: c[0]), sorted(S.cuts, key=lambda c: c[0])[1:]))


def test_no_point_at_the_lens():
    S, actors = _scene()
    b = _beat()
    b["say"] = [{"who": "mia", "to": "leo"}]
    lines = SP.lines_for(b, 0.0, actors)
    SP.apply(S, actors, lines, {}, 3.0)
    C.ots(S, 0.0, actors["mia"], over=actors["leo"], side="right", size=0.55)   # the camera is behind the listener
    SP.apply_points(S, actors, lines, {}, 3.0)
    m = actors["mia"]
    assert max(m.value("rarm.swing", t / 10.0) for t in range(30)) < 20 and max(m.value("larm.swing", t / 10.0) for t in range(30)) < 20


def test_nods_are_not_a_metronome():
    S, actors = _scene()
    b = _beat()
    b["say"] = [{"who": "mia", "to": "leo"}]
    ln = SP.lines_for(b, 0.0, actors)[0]
    ln.words = [(0.2 + 0.4 * k, 0.5 + 0.4 * k, w) for k, w in enumerate("Right, so you really broke my new phone, again!".split())]
    n = SP._nod_beats(ln)
    assert n == SP._nod_beats(ln)                       # the same on every run (segments render in separate processes)
    assert len(n) >= 3
    gaps = [round(b2[0] - a[0], 3) for a, b2 in zip(n, n[1:])]
    assert len(set(gaps)) == len(gaps) and len({round(d, 1) for _, d in n}) > 1
