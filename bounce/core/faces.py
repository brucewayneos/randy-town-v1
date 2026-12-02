"""Faces: which face images exist, what a name means, and the talking / blinking variants.

    faces.resolve("shocked")                  -> "shock"      (aliases; unknown names raise, with a suggestion)
    faces.variant("angry", talk=True)         -> "angry_talk" (the mouth open; the same face if no variant exists)
    faces.base("angry_talk_blink")            -> "angry"
    faces.finalize(actor, t_end, talk, seed)  -> composes the talking mouth and the blinks over the actor's faces

Why: a face name that is not a file used to fall back to the character's OWN face with no warning, so a typo (or
"shocked" for "shock") just did nothing. Now every name is checked when the plan is built.

A face is one of:
    ""                  the character's own face (assets/avatars_classic/<name>/face.png)
    "angry", "shock"... the generated expressions in assets/generated/faces (tools/fix_faces.py makes their variants)
    "classic/<key>"     one of the Roblox classic faces (python make_video.py faces <word>)
Classic faces and own faces have no talk / blink variants: they stay as they are while the character speaks.
"""
import difflib
import functools
import os
import random

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FACE_DIR = os.path.join(ROOT, "assets", "generated", "faces")
OWN = ""

ALIASES = {
    "shocked": "shock", "surprised": "shock", "surprise": "shock", "gasp": "shock", "stunned": "shock",
    "mad": "angry", "annoyed": "angry", "irritated": "angry", "cross": "angry",
    "rage": "furious", "enraged": "furious", "livid": "furious",
    "scared": "terror", "afraid": "terror", "fear": "terror", "frightened": "terror", "terrified": "terror",
    "crying": "cry", "tears": "teary", "sobbing": "sob", "weeping": "sob",
    "smirk": "smug", "proud": "smug", "grinning": "grin", "excited": "joy", "delighted": "joy", "laugh": "joy",
    "laughing": "joy", "smile": "happy", "smiling": "happy", "glad": "happy",
    "calm": "neutral", "default": "neutral", "normal": "neutral", "plain": "neutral",
    "confused": "worried", "nervous": "worried", "anxious": "worried", "uneasy": "worried",
    "embarrassed": "blushing", "shy": "blushing", "bashful": "blushing",
    "suspicious": "sus", "unimpressed": "sus", "sleepy": "sleep", "asleep": "sleep", "tired": "sleep",
    "hurt": "pain", "ouch": "pain", "sad_cry": "cry", "unhappy": "sad", "upset": "sad", "gloomy": "sad",
    "in_love": "love", "heart": "love", "evil_grin": "evil", "villain": "evil", "dazed": "dizzy",
    "speaking": "talk", "talking": "talk", "deadpan": "blank", "empty": "blank",
}
# expressions that are a reaction, not a mood: they relax to the character's own face quickly when carried over a cut
TRANSIENT = {"shock", "scream", "pain", "dizzy", "terror", "furious"}
SUFFIXES = ("_talk_blink", "_talk", "_blink")

_names = None


def names():
    """Every generated expression (no variants, no classic faces)."""
    global _names
    if _names is None:
        found = []
        for f in os.listdir(FACE_DIR):
            if f.endswith(".png") and not f[:-4].endswith(SUFFIXES):
                found.append(f[:-4])
        _names = sorted(found)
    return _names


@functools.lru_cache(maxsize=None)
def exists(name):
    return name == OWN or os.path.isfile(os.path.join(FACE_DIR, name + ".png"))


def resolve(name):
    """A face name as written in a plan -> the real name. Raises ValueError for one that does not exist."""
    if name is None or name == OWN:
        return OWN
    key = str(name).strip()
    if key.startswith("classic/"):
        if not exists(key):
            raise ValueError("Unknown classic face %r (search: python make_video.py faces <word>)" % key)
        return key
    low = key.lower().replace(" ", "_").replace("-", "_")
    low = ALIASES.get(low, low)
    if exists(low):
        return low
    close = difflib.get_close_matches(low, names() + list(ALIASES), n=3, cutoff=0.5)
    hint = (" Did you mean %s?" % " or ".join(repr(c) for c in close)) if close else ""
    raise ValueError("Unknown face %r.%s Faces: %s, or classic/<name> (python make_video.py faces <word>)."
                     % (name, hint, ", ".join(names())))


def base(name):
    """"angry_talk_blink" -> "angry"."""
    for s in SUFFIXES:
        if name and name.endswith(s):
            return name[:-len(s)]
    return name


def variant(name, talk=False, blink=False):
    """The image to show for face `name` while talking and/or blinking. Falls back step by step to what exists."""
    if not name or name.startswith("classic/"):
        return name
    want = [name + ("_talk" if talk else "") + ("_blink" if blink else "")]
    if blink:
        want.append(name + ("_talk" if talk else ""))             # no blink image: show the open eyes
    if talk:
        want.append(name)
    for w in want:
        if exists(w):
            return w
    return name


def can_talk(name):
    return bool(name) and not name.startswith("classic/") and exists(name + "_talk")


def blink_times(seed, duration, first=None):
    """Blink starts: every 2.5-4 s, each character on their own rhythm (a blink lasts 3 frames at 30 fps)."""
    rng = random.Random(seed)
    t = rng.uniform(0.6, 2.4) if first is None else first
    out = []
    while t < duration - 0.2:
        out.append(t)
        t += rng.uniform(2.5, 4.0)
    return out


def _at(keys, t):
    cur = OWN
    for kt, kn in keys:
        if kt <= t + 1e-9:
            cur = kn
    return cur


def finalize(actor, duration, talk=(), blink=True, seed=0):
    """Lay the talking mouth (`talk` = [(t0, t1), ...] mouth-open windows) and the blinks over the actor's face keys.
    Reads the base faces from actor.face_keys (variants already there are stripped first) and rewrites them. Faces
    with no variant (own face, classic faces) are left alone."""
    keys = sorted((t, base(n)) for t, n in actor.face_keys)
    talk = sorted(talk)
    blinks = [(t, t + 0.1) for t in blink_times(seed, duration)] if blink else []
    edges = {0.0}
    edges.update(t for t, _ in keys)
    for t0, t1 in list(talk) + blinks:
        edges.update((t0, t1))
    inside = lambda wins, t: any(a - 1e-9 <= t < b - 1e-9 for a, b in wins)  # noqa: E731
    out, last = [], None
    for t in sorted(edges):
        if t > duration + 1e-6:
            continue
        name = variant(_at(keys, t), inside(talk, t), inside(blinks, t))
        if name != last:
            out.append((t, name))
            last = name
    if not any(n for _, n in out):                  # nobody ever shows a generated face: nothing to write
        return
    actor.face_keys = [k for k in out if not (k[0] == 0.0 and k[1] == OWN)]
