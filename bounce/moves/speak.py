"""SPEAKING: what a character does while they talk.

When someone speaks to someone else (the plan's "say", or a quoted line the engine can attribute), the speaker
    - turns the head to the listener (and the body, if they are standing side-on),
    - nods the head on the beats of the words (small on little words, bigger on the stressed ones and at the end of a
      phrase, none inside a run of tiny words),
    - points the arm nearest the listener at them on the words that address them ("you", their name), or on the
      strongest word of a long line, then lowers the arm,
    - opens the mouth on every word (generated faces only: see faces.py),
and the listener looks back at the speaker. This is the pattern in the reference videos (nods land on the speech
beats, the hand goes to the person being talked to).

plan.json, in a beat (all optional; times are word numbers "w4" or plain ints):
    "say": [{"who": "mia", "to": "leo", "from": "w3", "until": "w9",
             "nod": true, "point": true | false | ["w4", "w8"], "mouth": true}]
Without "say", a quote in the text ("Fair," Mia said) is attributed when a cast name sits next to a speech verb.

    lines = lines_for(beat, T0, actors)                  # -> [Line]
    talk  = apply(S, actors, lines, arm_busy, dur)       # -> {actor name: [(t0, t1) mouth-open windows]}
"""
import math
import os
import random
import zlib
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "core"))
import act as A  # noqa: E402
import walk as W  # noqa: E402

F = 1.0 / 30.0
SPEECH_VERBS = {"said", "says", "say", "asked", "asks", "replied", "replies", "yelled", "yells", "shouted", "shouts",
                "whispered", "whispers", "cried", "screamed", "screams", "called", "calls", "told", "tells", "added",
                "laughed", "muttered", "exclaimed", "answered", "answers", "snapped", "sighed", "begged", "warned",
                "announced", "demanded", "gasped", "groaned", "insisted", "suggested", "squealed", "sang", "joked"}
ADDRESS = {"you", "your", "yours", "you're", "youre", "you'll", "you've", "you'd", "yourself", "y'all", "ya"}
LITTLE = {"a", "an", "the", "to", "of", "in", "on", "at", "and", "or", "but", "so", "is", "was", "it", "its", "i", "me",
          "my", "we", "he", "she", "they", "them", "his", "her", "be", "as", "if", "do", "for", "with", "that", "this",
          "just", "then", "than", "are", "am", "im", "i'm", "it's", "that's"}
ARM_VERBS = {"wave", "half_wave", "point", "pose", "hug", "slap", "shock", "crush_reaction", "give", "handover"}
HELD_VERBS = {"hold", "carry", "eat", "draw", "selfie", "photo", "scoop", "ride"}   # the arm is busy for the whole beat

MIN_NOD_GAP = 0.26            # s between two nods (a quick nod takes 4.5 fr)
POINT_GAP = 1.4               # s between two points of one speaker
POINT_HOLD = 0.55             # s the arm stays out
MAX_POINTS = 3                # per line
HEAD_LIMIT = 42.0             # deg the head turns toward someone before the body has to


class Line:
    def __init__(self, who, to, k0, k1, t0, t1, nod=True, point=True, mouth=True, words=()):
        self.who, self.to, self.k0, self.k1, self.t0, self.t1 = who, to, k0, k1, t0, t1
        self.nod, self.point, self.mouth = nod, point, mouth
        self.words = list(words)                       # [(t0, t1, token)]

    def __repr__(self):
        return "Line(%s->%s w%d-w%d %.2f-%.2fs)" % (self.who, self.to, self.k0, self.k1, self.t0, self.t1)


def _norm(tok):
    return re.sub(r"[^a-z0-9']", "", tok.lower().replace("’", "'"))


def _index(v, n):
    """'w5' or 5 -> a word index inside 0..n-1."""
    m = re.match(r"w?(\d+)$", str(v).strip())
    return max(0, min(n - 1, int(m.group(1)))) if m else 0


def _make(b, T0, who, to, k0, k1, **kw):
    n = len(b["_wt"])
    k0, k1 = min(k0, k1), max(k0, k1)
    toks = b["text"].split()
    words = [(max(0.0, b["_wt"][k] - T0), max(0.0, b["_we"][k] - T0), toks[k] if k < len(toks) else "")
             for k in range(k0, k1 + 1)]
    return Line(who, to, k0, k1, words[0][0], words[-1][1], words=words, **kw)


# ------------------------------------------------------------------ who says what

def _quotes(tokens):
    """Quoted spans as (first token, last token). Straight and curly double quotes."""
    spans, start, inside = [], None, False
    for k, tok in enumerate(tokens):
        for ch in tok:
            if ch in '"“”':
                if not inside:
                    inside, start = True, k
                else:
                    inside = False
                    spans.append((start, k))
    return spans


def _speaker(norm, s, e, names):
    best = None
    around = list(range(max(0, s - 5), s)) + list(range(e + 1, min(len(norm), e + 6)))
    for k in around:
        if norm[k] not in SPEECH_VERBS:
            continue
        for j in (k - 1, k + 1, k - 2, k + 2):
            if 0 <= j < len(norm) and not (s <= j <= e) and norm[j] in names:
                d = (s - k) if k < s else (k - e)
                if best is None or d < best[0]:
                    best = (d, names[norm[j]])
                break
    return best[1] if best else None


def _listener(norm, s, e, names, speaker, actors, t0):
    for k in range(max(0, s - 8), min(len(norm), e + 9)):             # another cast name in the sentence
        who = names.get(norm[k])
        if who and who != speaker:
            return who
    sp = actors[speaker]
    near = []
    for n, a in actors.items():
        if n == speaker or getattr(a, "extra", False):
            continue
        d = math.hypot(a.value("root.x", t0) - sp.value("root.x", t0), a.value("root.y", t0) - sp.value("root.y", t0))
        if d < 16.0:
            near.append((d, n))
    return min(near)[1] if near else None


def lines_for(b, T0, actors):
    """The speech lines of a beat: the explicit "say" list, else quotes with a speaker the text names."""
    n = len(b["_wt"])
    if not n:
        return []
    out = []
    if b.get("say"):
        for sd in b["say"]:
            if sd["who"] not in actors:
                raise ValueError("say: %r is not in this beat (place or do them)" % sd["who"])
            to = sd.get("to")
            if to and to not in actors:
                raise ValueError("say: %r is not in this beat (place or do them)" % to)
            k0, k1 = _index(sd.get("from", 0), n), _index(sd.get("until", n - 1), n)
            out.append(_make(b, T0, sd["who"], to, k0, k1, nod=sd.get("nod", True), point=sd.get("point", True),
                             mouth=sd.get("mouth", True)))
        return out
    text = b["text"].replace("“", '"').replace("”", '"')
    tokens = text.split()
    norm = [_norm(t) for t in tokens]
    names = {_norm(k): k for k in actors if not getattr(actors[k], "extra", False)}
    names.update({_norm(k) + "s": k for k in list(names.values())})          # "Mia's"
    for s, e in _quotes(tokens):
        if e >= n:
            continue
        who = _speaker(norm, s, e, names)
        if not who:
            continue
        t0 = max(0.0, b["_wt"][s] - T0)
        to = None
        for k in range(s, e + 1):                                             # "Leo, run!" speaks to Leo
            if names.get(norm[k]) and names[norm[k]] != who:
                to = names[norm[k]]
                break
        to = to or _listener(norm, s, e, names, who, actors, t0)
        out.append(_make(b, T0, who, to, s, e))
    return out


# ------------------------------------------------------------------ what the body does

def _rng(line, salt=0):
    return random.Random(zlib.crc32(("%s|%.2f|%d" % (line.who, line.t0, salt)).encode()))   # same on every run


def _nod_beats(line):
    """[(t, degrees)]: a nod on SOME beat words, never a metronome. Strength comes from the word (content words and
    phrase ends are bigger) and is varied; timing is jittered a few frames; some weak beats are skipped."""
    rng = _rng(line)
    cand = []
    for k, (t0, t1, tok) in enumerate(line.words):
        w = _norm(tok)
        strength = 0.25 if w in LITTLE else 0.6
        end = tok.rstrip("\"”’)").endswith((".", "!", "?", ",", ";", ":", "—", "…"))
        if end:
            strength += 0.3
        if tok.rstrip("\"”").endswith(("!", "?")):
            strength += 0.15
        if len(w) >= 7 or (len(tok) > 1 and tok.isupper()):
            strength += 0.1
        if k == 0:
            strength = max(strength, 0.6)
        if strength >= 0.3 and (strength > 0.8 or rng.random() < 0.72):
            cand.append((t0 + rng.uniform(-0.04, 0.035), min(1.0, strength * rng.uniform(0.7, 1.25))))
    kept = []
    for t, s in cand:
        if kept and t - kept[-1][0] < MIN_NOD_GAP:
            if s > kept[-1][1]:
                kept[-1] = (t, s)
            continue
        kept.append((t, s))
    return [(max(0.0, t), 2.0 + 5.0 * s) for t, s in kept]


def _point_times(line, listener_name):
    """Times to point at the listener: the words that address them; if none, the strongest word of a long line."""
    if line.point is False or not line.words:
        return []
    if isinstance(line.point, (list, tuple)):
        n = len(line.words) + line.k0
        return [max(0.0, line.words[min(max(_index(v, n) - line.k0, 0), len(line.words) - 1)][0]) for v in line.point]
    lname = _norm(listener_name or "")
    times = [t0 for (t0, t1, tok) in line.words if _norm(tok) in ADDRESS or (lname and _norm(tok) == lname)]
    if not times and line.t1 - line.t0 >= 1.8 and _rng(line, 7).random() < 0.55:
        best = None
        for k, (t0, t1, tok) in enumerate(line.words):
            if k < len(line.words) // 2:
                continue
            score = (2 if tok.rstrip("\"”").endswith(("!", "?")) else 0) + (1 if _norm(tok) not in LITTLE else 0)
            if best is None or score >= best[0]:
                best = (score, t0)
        times = [best[1]] if best else []
    out = []
    for t in sorted(times):
        if not out or t - out[-1] >= POINT_GAP:
            out.append(t)
    return out[:MAX_POINTS]


def _arm_free(arm_busy, who, t0, t1):
    return not any(a0 < t1 and a1 > t0 for a0, a1 in arm_busy.get(who, ()))


def _head_turn(a, t, xy):
    """(head turn deg, body must turn) toward world point xy."""
    ang = A._local_angle(a, t, xy)
    return -max(-HEAD_LIMIT, min(HEAD_LIMIT, ang)), abs(ang) > 55.0


def apply(S, actors, lines, arm_busy=None, dur=None):
    """Animate every line. Returns {actor name: [(t0, t1)]} mouth-open windows for faces.finalize."""
    arm_busy = arm_busy or {}
    dur = dur if dur is not None else S.duration
    talk, gaze = {}, {}
    for ln in lines:
        a = actors[ln.who]
        L = actors.get(ln.to) if ln.to else None
        if ln.mouth:
            talk.setdefault(ln.who, []).extend((t0, min(t1, t0 + 0.13)) for (t0, t1, _) in ln.words)
        if L is not None:
            gaze.setdefault(ln.who, []).append((max(0.0, ln.t0 - 0.12), ln.t1, L))
            gaze.setdefault(ln.to, []).append((max(0.0, ln.t0 - 0.05), ln.t1, a))
    # 1. eye contact: head (and body when side-on) toward the other person; relax when the talk is over
    for name, entries in gaze.items():
        a = actors[name]
        entries.sort(key=lambda e: e[0])
        for k, (t_on, t_off, other) in enumerate(entries):
            xy = (other.value("root.x", t_on), other.value("root.y", t_on))
            turn, body_turn = _head_turn(a, t_on, xy)
            if body_turn:
                W.face(a, t_on, xy[0], xy[1], scene=S)
                turn = 0.0
            A.look(a, t_on, turn=turn, nod=a.value("head.nod", t_on), body=0.0 if body_turn else 0.2, scene=S)
            nxt = entries[k + 1][0] if k + 1 < len(entries) else None
            if (nxt is None or nxt - t_off > 0.9) and t_off + 0.3 < dur - 0.15:
                A.look(a, t_off + 0.25, turn=0.0, nod=a.value("head.nod", t_off + 0.25), body=0.0, scene=S)
    # 2. nods on the word beats
    for ln in lines:
        if not ln.nod:
            continue
        a = actors[ln.who]
        for t, deg in _nod_beats(ln):
            A.nod(a, max(0.0, t - 0.03), deg=deg, quick=True, scene=S)
    for ln in lines:                                         # a thinking head: slow drift while a line is spoken
        _wander(actors[ln.who], ln)
    return talk


def apply_points(S, actors, lines, arm_busy=None, dur=None):
    """The hand goes to the person being talked to. Run AFTER the camera is cut: a point that would aim the arm at
    the lens (camera behind the listener) is dropped, so a fist never fills the screen."""
    arm_busy = arm_busy if arm_busy is not None else {}
    dur = dur if dur is not None else S.duration
    for ln in lines:
        L = actors.get(ln.to) if ln.to else None
        if L is None:
            continue
        a = actors[ln.who]
        for t in _point_times(ln, ln.to):
            if t + POINT_HOLD + 0.3 > dur or not _arm_free(arm_busy, ln.who, t - 0.2, t + POINT_HOLD + 0.4):
                continue
            if any(abs(t - e0) < 0.05 for e0, e1 in arm_busy.get(ln.who, ())):
                continue
            if _toward_lens(S, a, L, t, t + POINT_HOLD):
                continue
            _point(S, a, L, t)
            arm_busy.setdefault(ln.who, []).append((t - 0.1, t + POINT_HOLD + 0.3))


def _toward_lens(S, a, L, t0, t1):
    """True if, at any time in t0..t1, the speaker->listener direction points at the camera (within ~60 deg), or the
    camera is closer to the speaker than 4 studs."""
    try:
        S.prepare()
    except Exception:
        pass
    ax, ay = a.value("root.x", t0), a.value("root.y", t0)
    lx, ly = L.value("root.x", t0), L.value("root.y", t0)
    d = math.hypot(lx - ax, ly - ay) or 1.0
    v = ((lx - ax) / d, (ly - ay) / d)
    for k in range(4):
        t = t0 + (t1 - t0) * k / 3.0
        cam = S.camera_at(t)
        if cam is None:
            continue
        p = cam.sample(t)["pos"]
        c = (p[0] - ax, p[1] - ay)
        cd = math.hypot(*c) or 1.0
        if cd < 4.0 or (v[0] * c[0] + v[1] * c[1]) / cd > 0.5:
            return True
    return False


def _wander(a, ln):
    """Slow, uneven head and shoulder drift while talking (two incommensurate sines, a different phase per line)."""
    rng = _rng(ln, 3)
    p1, p2, p3 = rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28)
    f1, f2 = rng.uniform(0.55, 0.9), rng.uniform(1.1, 1.7)
    t0, t1 = ln.t0 - 0.1, ln.t1 + 0.3

    @a.layer
    def _w(actor, t):
        if not t0 <= t <= t1:
            return {}
        w = min(1.0, (t - t0) / 0.3, (t1 - t) / 0.3)
        return {"head.tilt": w * (2.2 * math.sin(f1 * 6.28 * t + p1) + 0.8 * math.sin(f2 * 6.28 * t + p2)),
                "head.turn": w * 1.6 * math.sin(f2 * 6.28 * t + p3),
                "torso.roll": w * 0.9 * math.sin(f1 * 6.28 * t + p2)}


def breathe(a, seed, t0=0.0, t1=1e9):
    """Always-on life: breathing, weight shift, tiny head and arm drift. Every character, the whole beat."""
    rng = random.Random(seed)
    ph = [rng.uniform(0, 6.28) for _ in range(6)]
    per = rng.uniform(3.4, 4.4)                                 # breath seconds

    @a.layer
    def _b(actor, t):
        if t < t0 or t > t1:
            return {}
        w = min(1.0, (t - t0) / 0.4)
        b = math.sin(6.28 * t / per + ph[0])
        return {"torso.pitch": w * (0.9 * b + 0.5 * math.sin(6.28 * t / 7.3 + ph[1])),
                "torso.roll": w * 1.1 * math.sin(6.28 * t / 5.9 + ph[2]),
                "head.nod": w * (-0.9 * b + 1.2 * math.sin(6.28 * t / 4.7 + ph[3])),
                "head.turn": w * 1.8 * math.sin(6.28 * t / 6.3 + ph[4]),
                "head.tilt": w * 1.4 * math.sin(6.28 * t / 5.1 + ph[5]),
                "arms.raise": w * 1.5 * (0.5 + 0.5 * b),
                "arms.swing": w * 1.2 * math.sin(6.28 * t / 4.3 + ph[2])}


def _point(S, a, L, t):
    xy = (L.value("root.x", t), L.value("root.y", t))
    ang = A._local_angle(a, t, xy)
    arm = ("r" if ang >= -10 else "l") + "arm"
    base = {c: a.value(c, t) for c in ("torso.twist", "torso.roll", "head.turn", "head.tilt")}
    t_end = A.point(a, t, at_xy=xy, hold=POINT_HOLD, scene=S)
    a.move(t + 5 * F, 2 * F, {"head.turn": base["head.turn"]})              # keep looking at them while pointing
    A.pose(a, t_end, {arm + ".swing": 0.0, arm + ".twist": 0.0, arm + ".raise": 0.0}, scene=S)
    a.move(t_end, 3 * F, base)
    a.event(t, "gesture", verb="point")
