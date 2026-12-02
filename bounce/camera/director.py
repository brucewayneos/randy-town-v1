"""CAMERA DIRECTOR: picks the shots of a beat, in the grammar of the blocky-3d-story-video skill.

The grammar (from the skill, ported to the engine's camera helpers):
    - every shot creeps in a little (push 8-14 %) so the picture is never still;  ~40 cuts a minute (1.5 s average)
    - dialogue = over-the-shoulder on the speaker -> close on the speaker -> two-shot, back and forth;  the listener
      gets a reaction close-up when they are silent for a while
    - an establishing wide (a slow pull-back) opens a beat that has no talking and no event
    - a fall gets a low kick shot just before it lands;  a reaction gets a punch
    - a whip is the only transition: used when the cut jumps a long way
Every shot is tried against shot_check._shot_problems (BACK of head, BLOCK, INSIDE, EDGE, TINY) and the first angle
that reads cleanly wins, so the camera never shows the back of a head or a body in the lens.

    direct(S, i, actors, lines, falls, walkers, reactions, dur) -> number of cuts
"""
import math
import os
import sys

_B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(_B, "tools"), os.path.join(_B, "camera"), os.path.join(_B, "core")]
import shots as C  # noqa: E402
import shot_check as SC  # noqa: E402

CLOSE = 0.66             # head-and-shoulders: hair never touches the top edge (the engine's 'close' is 0.85)
CREEP = 0.11             # image scale gained as a shot settles
MIN_CUT = 0.7            # s, shortest shot
MAX_SHOT = 1.7           # s, longest a shot is held (the engine rule is 3 s; the skill cuts every ~1.5 s)
BAD = ("BACK", "BLOCK", "INSIDE", "EDGE", "TINY")
SPREAD = (0, 25, -25, 50, -50, 80, -80, 115, -115, 150)     # azimuth tries, degrees away from the first choice


def _problems(S, t, cam, subs, fg=None):
    SC.ASPECT = getattr(S, "aspect", 9 / 16)
    cast = [a for a in S.actors if not getattr(a, "extra", False)]
    out = []
    for subj in subs:
        if not subj.visible_at(t):
            continue
        others = [a for a in cast if a is not subj and a is not fg]
        for m in SC._shot_problems(S, t, cam, subj, others):
            if len(subs) > 1 and m.startswith(("TINY", "EDGE: %s's head is at" % subj.name)):
                continue
            if m.startswith(BAD):
                out.append(m)
    return out


def _try(S, t, t_end, subs, make, tries):
    """Build candidates in order; keep the first with no problems (else the one with the fewest). Returns the camera."""
    best = None
    for k, kw in enumerate(tries):
        cam = make(kw)
        probs = _problems(S, min(t + 0.15, t_end - 0.02), cam, subs, cam.info.get("fg")) + \
            _problems(S, (t + t_end) / 2, cam, subs, cam.info.get("fg"))
        if not probs:
            return cam
        if best is None or len(probs) < best[0]:
            best = (len(probs), k)
        if k + 1 < len(tries):
            S.cuts.pop()
    if best[1] != len(tries) - 1:                       # the last one tried was not the best: rebuild the best
        S.cuts.pop()
        return make(tries[best[1]])
    return S.cuts[-1][1]


def _ots_size(spk, lis, t, fov=55.0, behind=2.0):
    """OTS `size` that puts the camera `behind` studs behind the listener's head, whatever the distance apart."""
    a, b = spk.bounds(t)["head"], lis.bounds(t)["head"]
    so = math.hypot(a[0] - b[0], a[1] - b[1])
    return max(0.2, min(0.9, 5.6 / (2 * math.tan(math.radians(fov) / 2) * (so + behind))))


def _azs(base):
    return [base + d for d in SPREAD]


class _Plan:
    """Who is talking when, to whom."""

    def __init__(self, lines):
        self.lines = sorted(lines, key=lambda ln: ln.t0)

    def at(self, t):
        cur = None
        for ln in self.lines:
            if ln.t0 - 0.1 <= t < ln.t1 + 0.15:
                cur = ln
        return cur

    def last_end(self):
        return max((ln.t1 for ln in self.lines), default=0.0)


def cut_times(dur, lines, falls, reactions):
    cuts = {0.0}
    for ln in lines:
        cuts.add(max(0.0, ln.t0 - 0.05))
        # a long line is covered twice: the second cut lands on a phrase end inside it
        if ln.t1 - ln.t0 > MAX_SHOT + 0.4:
            ends = [t0 for (t0, t1, tok) in ln.words if tok.rstrip("\"”").endswith((",", ".", "!", "?", ";"))]
            mid = (ln.t0 + ln.t1) / 2
            cuts.add(min(ends, key=lambda e: abs(e - mid)) + 0.05 if ends else mid)
        if ln.t1 + 0.35 < dur - MIN_CUT and ln.to:
            cuts.add(ln.t1 + 0.05)                     # a beat of listener after the line
    for t, a in falls:
        cuts.add(max(0.0, t - 0.35))
    for t, a in reactions:
        cuts.add(max(0.0, t - 0.05))
    out = []
    for c in sorted(cuts):
        if c < dur - 0.4 and (not out or c - out[-1] >= MIN_CUT):
            out.append(round(c, 2))
    filled = []
    for k, c in enumerate(out):
        nxt = out[k + 1] if k + 1 < len(out) else dur
        n = max(1, int(math.ceil((nxt - c) / MAX_SHOT)))
        filled.extend(round(c + (nxt - c) * s / n, 2) for s in range(n))
    return filled


def direct(S, i, actors, lines, falls, walkers, reactions, dur, auto_table=None):
    group = [a for a in actors.values()]
    if not group:
        return 0
    talk = _Plan(lines)
    times = cut_times(dur, lines, falls, reactions)
    hook = i == 0
    flip, n = 1, 0
    prev = None                                          # (speaker name, t, position)
    for k, c in enumerate(times):
        t_end = times[k + 1] if k + 1 < len(times) else dur
        fall = next(((t, a) for t, a in falls if c <= t < c + 1.0), None)
        react = next(((t, a) for t, a in reactions if c <= t < c + 1.0), None)
        walker = next((a for t, a in walkers if t <= c + 0.3), None)
        ln = talk.at(c + 0.06) or next((x for x in talk.lines if 0 <= x.t0 - c <= 0.4), None)   # a line about to start
        sub_pair = None
        if fall:
            tf, fa = fall
            cam = _try(S, c, t_end, [fa], lambda kw, fa=fa, tf=tf: C.shot(
                S, c, fa, size="wide", height="ground", az=kw, move="hold", pose_t=tf + 0.3),
                _azs(50 if k % 2 else -50))
            C.kick(cam, tf)
        elif ln and ln.to and ln.to in actors and ln.who in actors:
            spk, lis = actors[ln.who], actors[ln.to]
            first_of_line = c <= ln.t0 + 0.12
            idx = n
            n += 1
            if first_of_line and spk.name != (prev or [None])[0] and idx % 3 != 2:
                side = "right" if flip > 0 else "left"
                flip = -flip
                cam = _try(S, c, t_end, [spk], lambda kw, spk=spk, lis=lis: C.ots(
                    S, c, spk, over=lis, side=kw, size=_ots_size(spk, lis, c), move="push", amount=CREEP + 0.04),
                    [side, "left" if side == "right" else "right"])
                if _problems(S, c + 0.15, cam, [spk], cam.info.get("fg")):
                    S.cuts.pop()
                    cam = _try(S, c, t_end, [spk], lambda kw, spk=spk: C.shot(
                        S, c, spk, size=CLOSE, height="chest", az=kw, move="push", amount=CREEP + 0.04),
                        _azs(15 * flip))
            elif idx % 3 == 2 or not first_of_line:
                # two-shot: only the speaker must read; the listener may be 3/4 back
                cam = _try(S, c, t_end, [spk], lambda kw, spk=spk, lis=lis: C.shot(
                    S, c, [spk, lis], size="medium", height="chest", az=kw, move="pull", amount=0.10),
                    _azs(0))
            else:
                cam = _try(S, c, t_end, [spk], lambda kw, spk=spk: C.shot(
                    S, c, spk, size=CLOSE, height="chest", az=kw, move="push", amount=CREEP + 0.03),
                    _azs(15 * flip))
                flip = -flip
            prev = (spk.name, c)
        elif ln:                                          # talking to nobody in particular: close on the speaker
            spk = actors[ln.who]
            cam = _try(S, c, t_end, [spk], lambda kw, spk=spk: C.shot(
                S, c, spk, size=CLOSE, height="chest", az=kw, move="push", amount=CREEP + 0.03), _azs(12 * flip))
            flip = -flip
        else:
            lis_ = None
            if prev and talk.lines and c > talk.lines[0].t0:              # silence after talking: show the listener
                last = max((x for x in talk.lines if x.t1 <= c + 0.1), key=lambda x: x.t1, default=None)
                if last and last.to in actors and c - last.t1 < 1.0:
                    lis_ = actors[last.to]
            if lis_ is not None:
                cam = _try(S, c, t_end, [lis_], lambda kw, l=lis_: C.shot(
                    S, c, l, size=CLOSE, height="chest", az=kw, move="push", amount=CREEP), _azs(-15 * flip))
            else:
                table = auto_table or [("medium", "chest", 20), ("wide", "chest", -35), ("close", "chest", 10),
                                       ("medium", "high", 35), ("medium", "chest", -30), ("wide", "chest", 35)]
                size, height, az = table[(i * 3 + k) % len(table)]
                is_hook = hook and k == 0
                subj = walker or (group if len(group) > 1 and size != "close" else group[0])
                subs = subj if isinstance(subj, list) else [subj]
                if is_hook:
                    size = "medium"
                close_ = size == "close"
                size = CLOSE if close_ else size
                move = "push" if is_hook or close_ else ("pull" if k == 0 and size == "wide" else "push")
                cam = _try(S, c, t_end, subs, lambda kw, subj=subj, size=size, height=height, move=move,
                           is_hook=is_hook: C.shot(
                               S, c, subj, size=size, height=height, az=kw, move=move,
                               amount=0.30 if is_hook else (0.12 if move == "pull" else CREEP),
                               follow=bool(walker)), _azs(az))
        if react:
            C.punch(cam, react[0], 0.13)
    return len(times)
