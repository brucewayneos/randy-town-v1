---
name: make-town-video
description: Make a finished vertical "In this town..." Roblox-style story Short from an idea or a script, start to finish (script, characters, staging, voice, checks, render). Use when the user says "make a video", gives an "in this town / in this world" idea, pastes a script, or says "render it". Talks to the user like a beginner and does all the commands for them.
---

# Make a town story video

The user talks; you do the work. Keep them posted in short, friendly lines ("Writing the script...", "Now drawing
the video, this part takes a while"). Never show them JSON or code unless they ask.

## 0. Ready?

If `settings.json` is missing or a command says something isn't installed, use the `setup` skill first.

## 1. The story

- **They pasted a script:** use it word for word. Only change it if they ask. If a line names something the engine
  can't show (see step 3), tell them which line and suggest a small rewording.
- **They gave an idea:** write the script with the `town-story-scripts` skill. Show them the script (just the text,
  plus the title) and ask "Want me to make this, or change anything?" Wait for a yes.
- **They have nothing:** use `town-story-scripts` to pitch 3 ideas and let them pick.
- **Length:** for a first video suggest 45-60 seconds (renders faster). Default otherwise ~90 s.
- Pick a short folder name: lowercase, underscores (`nose_grows`).

## Recurring cast and school staging

Velomavi is the creator's lead. For his crush, set the plan's top-level `crush_role` to her cast key even when the narration gives her a different name. Keep her chestnut hair, pink sweater and quiet, self-assured manner across episodes. Read [School staging and performance](references/school-performance.md) when staging school, romance, seated action or a window escape.

## Returning locations and the render review

Read [the VOICEOOVER breakdown](references/voiceoover-direction.md) to choose a comparable situation. Lock returning sets, fixed props, lighting and actor marks in the plan's named locations. Check that furniture clears the full movement and that the set extends under the camera for the widest reverse. Use `notice` for an actor reacting to another actor, and `half_wave` for a tentative greeting. Author cuts for clues, physical contacts, reversals and reactions. Set `face_y` on a directed shot to position the face as a fraction of frame height when the default leaves excess headroom.

During a reference-match request, render the shortest passage that tests the hard part with the intended rig, set, narration and aspect. Inspect the gesture at its peak and the first and last frames on each side of a cut. Watch at normal speed with audio. Compare to a specific reference moment. Record the visible mismatch, change the stage, acting, framing or sound that caused it, then render and inspect again. Inspect prior successful moments after each change. A zero-warning plan still needs this screen review.

## Output and direction

New projects default to vertical 1080p with captions off. Use the requested format at project creation, for example
`python make_video.py new story_name --script script.txt --aspect landscape --resolution 4k --no-captions`.
Use `--captions` when requested. Render commands read the project's saved output choices. Landscape 4K is
3840×2160 and vertical 4K is 2160×3840. A preview, when requested, uses the same aspect ratio.
Honor a request to skip previews and render directly. Use the creator's supplied narration at its original pace
when requested. For supplied word timings convert them to timings.json and prepare audio/vo.wav at 48 kHz
mono without retiming; skip the automatic voice step in this case.

Use edited coverage by default. Establish both participants and preserve screen direction. Choose a listener's
reaction, a prop insert, or a wider reveal when it tells the audience something new. Return to a familiar angle
after an insert. Stage a rule through a visible action, landmark, or change in a prop. In landscape, compose pairs
and environment reveals across the width. Keep close-ups when the face carries the story.

Search the local archive using `python make_video.py faces embarrassed` (also accepts names and IDs).
Use the printed key in a word-timed action, for example
`{"who":"lead","do":"face","face":"classic/embarrassed-21272995","at":"w6"}`.
Choose an expression based on what the character has just learned. Add a look, head dip, or posture change on
the reaction and leave time for it to read. Reserve novelty faces for explicit story cues.
The local catalog records original names, IDs where available, download sources and content hashes.

For dialogue use a shot such as `{"at":"w3","kind":"ots","on":"mia","over":"lead","side":"right"}`.
Use an opening shot before a whip or fly transition. A fly shot takes `"from"` and `"on"` actor names.
Use `"on":"prop:<name>"` for an insert. For a continuous take, put successive narration sentences from
the same location in one beat, keep their original order, and use word cues throughout. Set
`"coverage":"continuous"` and
`"take":{"on":"lead","size":"medium","handoffs":[{"at":"w8","to":"mia","duration":0.65}]}`.
Place each actor, use handoffs in chronological order, and leave room for each move to settle.

## 2. Start it

```
python make_video.py new <name> --text "<the whole script>"
python make_video.py cast
```

That makes `bounce/clips/<name>/` with `script.txt` and a starter `plan.json` (one beat per sentence).
Velomavi (`velomavi`) is the creator's cobalt-blue avatar and the default lead. Use him when the creator
plays themselves or leaves the main character open. Follow any explicit casting choice in the request.
Look at `assets/cast_lineup.jpg` to choose the rest of the cast. Ask the user only if they care ("Want to pick the
characters, or should I?"). Need someone who doesn't exist (a coach, a robot kid)? Use the `new-character` skill.

## 3. Stage it: write plan.json

Before the first video in a session, read:
1. `bounce/STORY_PIPELINE.md` (all rules: hooks, sets, props, verbs, checks): the whole file.
2. The docstring at the top of `bounce/tools/plan_story.py` (the plan.json format and every verb).
3. `examples/demo/plan.json` (a small working example).

Then fill in every beat:
- `"cast"`: role -> character name. New plans start with `{"lead": "velomavi"}`. Keep that avatar if
  you rename the lead role to match the script, and use the same role name in `place`, `do`, and shots.
  Place Velomavi only in the beats where he appears.
- Each beat: `"set"` (the place the line names: school_front, school_hall, cafeteria, bedroom, driveway, park,
  playground, dining_room, doctor_office, north_pole, baseplate, ...), `"place"` (where everyone stands:
  `[x, y, yaw]`, yaw 0 faces the camera), `"do"` (actions on words: `"at": "w3"` = the 4th word of that beat).
- **Beat 1 is the hook:** show the premise immediately. A visible greeting, glance or point can carry a social hook. For an action premise show the physical event.
- Every object, place and action a line names must be on screen (props, `hold`, verbs). See STORY_PIPELINE.
- For dialogue, gestures and physical reveals, author `"shots"` around the change in information. Automatic coverage can handle connective action. Sizes are `wide`, `medium`, `close`, `xclose`.
- Busy places get extras automatically; `"life": [walkers, groups]` changes it (`[0, 0]` = nobody).
- If no set fits a place in the script, you can build one (STORY_PIPELINE "Making and keeping new sets"), or pick
  the closest set. Tell the user which.

## 4. Voice

```
python make_video.py voice <name> --target <seconds>
```

Uses the voice in settings.json (free Microsoft voice by default; falls back to free Kokoro if that fails).
`--target` is the length they wanted. If the user recorded their own voice, put it at
`bounce/clips/<name>/audio/vo_raw.mp3` first; it always wins. `--redo` makes a fresh voice after a script change.

## 5. Check and fix (repeat until 0 problems)

```
python make_video.py check <name>
```

Fix **every** problem it lists in plan.json, then run it again. What the tags mean and how to fix each is in
STORY_PIPELINE section 5 (PICTURE, BACK, BLOCK, INSIDE, EDGE, TINY, CLIP, HOOK). Typical fixes: turn people to face
the camera, move them apart, give a shot a different `az` or size, fewer extras (`life`).

## 6. Optional preview

Skip this step when the creator approves a direct final render.

Tell the user: "Making a quick preview so I can check how it looks (a minute or two)."

```
python make_video.py preview <name>
```

Then **look at the contact sheets yourself**: `bounce/clips/<name>/sheet_01.jpg`, `sheet_02.jpg`, ... (one row = a
few seconds). Check: the right place for each line, faces visible, nobody tiny or cut off, no camera inside a wall,
the hook moves. Fix what's wrong in plan.json, then check + preview again. One or two rounds is normal.

You can offer the preview to the user too: `bounce/clips/<name>/out.mp4` (small, quick quality).

## 7. Final

Tell the user: "Now drawing the full-quality video. This is the slow part: roughly 5-30 minutes depending on the
length and your computer. I'll tell you when it's done."

```
python make_video.py final <name>
```

Run it in the background if you can. If the computer struggles, set `"render_jobs": 1` in settings.json.

## 8. Done!

- Tell them the file: `bounce/clips/<name>/out.mp4` (at the project's chosen aspect ratio and resolution). Open the
  folder for them if you can.
- Say what you checked (the pictures) and what you could not (you can't hear it): ask them to listen to the voice.
- **Music (optional):** without a music file, a soft background bed is made automatically. For real music: free
  instrumental tracks from the YouTube Audio Library (studio.youtube.com -> Audio library) or pixabay.com/music.
  Save it as `bounce/clips/<name>/audio/music.mp3` (no singing!), then run `python make_video.py post <name>` (a
  few seconds; it only redoes the sound and captions).
- Want changes? Small sound/caption changes: `post`. Picture changes: edit plan.json, `check`, then `final` again.


## Reference-directed staging

During staging, read [the directing guide](references/directing.md). Choose coverage for each scene from its story event. Consult [the 25-video reference study](references/reference-study.md) for examples of cuts, transitions, camera movement, color and reveal timing. For archive-verified faces, select renderer keys from `assets/generated/faces/classic/verified-archive.json`.
