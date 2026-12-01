# Directing original Town Story scenes

Use the line of narration to choose what the viewer needs to discover. For each scene, mark the subject, the first visible clue, who notices it, and the image that proves the consequence. Time those changes to the supplied word cues. The observations in [the local reference study](reference-study.md) cover 25 productions.

## Camera decisions

| Narrative need | Stage and photograph it | Where to cut or hold |
|---|---|---|
| Two people exchange evidence | Establish both with a desk, doorway, or vehicle console between them. Keep the speaker looking toward the same side across singles. Use an over-the-shoulder shot toward the listener as a realization lands. | Cut on the handoff or eyeline. Return to the established pair when their relationship changes. |
| A small clue changes the story | Put the prop in a hand or at a known landmark, show the look toward it, then frame the named prop as an insert. | Hold until its distinguishing feature reads at phone size. Return to the person who understands it. |
| A person discovers something while moving | Keep one continuous beat across successive sentences at the same location. Frame the walker with travel room; hand the camera to the witness when the witness reacts. | Let the camera settle on the new subject. Start a fresh shot when the location or point of view changes. |
| The event is larger than a character | Give a person or familiar structure for scale, widen to reveal the threat, then seek the most affected face. | Hold the wide while the event develops visibly. Cut back when the person makes a decision. |
| A body or object transforms | Establish the before-state and keep a fixed background feature through the change. Align a brief occlusion, flash, or existing story effect with the change. | Match screen position on either side of the change. Allow time to see the after-state. |
| A recurring rule or countdown drives suspense | Associate the symbol with a specific body or prop. Keep its color and location consistent. | Insert it when the value changes or motivates action. Keep the face available for the consequence. |

## Movement, light and emotion

Use an ordinary cut for a change of speaker or location. Use a whip when the departing character points, turns, or is carried toward a new subject. Use a fly transition when travel distance itself explains the geography. Open with a settled shot before either transition. Land on a legible subject and let the movement finish. For a long held shot, stage change inside the image through movement, expression, or a reveal.

Choose a background value that separates the face, hair and story object. The shadow reference uses dark silhouettes on pale walls; the whirlpool reference uses dark water surrounded by brighter foam. For opposed regions, establish a wide view and carry the same color relationship into character shots. For Velomavi at night, give his dark blue shoulders a lighter edge or a brighter background. Reserve the pendant's amber accent for shots where the viewer should find him quickly.

Assign each reaction to the **first moment the character could know**. A listener can keep a polite smile while the speaker raises the paper, glance at the page, then look embarrassed once the evidence is visible. Use the verified face index at `assets/generated/faces/classic/verified-archive.json`; entries carry name, ID, renderer key, source URL and checksum. The broader `python make_video.py faces <query>` command still searches the entire local collection.

## Staging examples

For edited dialogue, use shot records like these after placing both actors and the named prop. Replace role and prop names with the ones in the actual beat.

```json
[
  {"at":"w0","on":["lead","mia"],"size":"wide","move":"hold"},
  {"at":"w4","kind":"ots","on":"mia","over":"lead","side":"right"},
  {"at":"w8","on":"prop:letter","size":"close","move":"hold"},
  {"at":"w12","on":"lead","size":"close","move":"push","amount":0.12}
]
```

For the same exchange in one location, choose a continuous beat and use a timed change of attention. This uses the existing engine plan fields.

```json
{"coverage":"continuous","take":{"on":"lead","size":"medium","az":15,
 "handoffs":[{"at":"w4","to":"mia","duration":0.65},{"at":"w12","to":"lead","duration":0.7}]}}
```

In vertical output, stagger actors in depth and protect the silhouette of the key prop. In landscape, place the pair along a shared eye line and leave space toward the next action. Use these patterns with the creator's own character, script, sets, and assets. Their suitability comes from the scene; view counts alone cannot establish which choices caused a reference to succeed.
