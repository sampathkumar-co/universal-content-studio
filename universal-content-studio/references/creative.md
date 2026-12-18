# Creative workflows

Start with the intended viewer action or emotion. Record the deliverables, what the viewer must understand, what the footage can actually show, and what facts require confirmation. Keep a shot list with a source file, in/out, story purpose, observed strengths and defects, and the reason for choosing each shot.

| Brief | Decisions to make before editing | What to verify in the result |
| --- | --- | --- |
| Cinematic or emotional story | Establish geography, give each beat a cause and a consequence, and use reaction or a sound bridge where a cut needs motivation. | A viewer can follow the action and identify the emotional turn without an explanation. |
| Luxury ad | Choose a hero angle, one material detail and a final reveal. Light and grade for shape and texture. Give the eye time to find the important detail. | Match stone, finish, proportions and colour to the real product. Check for clipped highlights and distracting reflections. |
| Product demo | Show the problem or use case, the operation and proof of the outcome. Use inserts for actions obscured in the wide shot. | The sequence can be followed without audio, and every claim has support. |
| Telugu comedy or narration | Draft natural spoken lines for the audience's dialect and register. Plan setup, misunderstanding or turn, and a visible reaction. Time the cut after listening to a native read. | A native speaker checks pronunciation, idiom, comic pauses and subtitle line breaks. Use recorded or specifically authorized voices. |
| Talking object | Define the personality, a stable anchor and a few readable poses. Block action and speech beats before adding secondary movement. | The object remains recognizable and the audio and pose changes land together. |
| Reference-style edit | Chart shot lengths, framing, movement, graphic hierarchy, performance and audio cues. Pick the techniques that suit the new footage. | Compare matched beats side by side. Record which differences are deliberate. Use original or authorized media and design assets. |

For automatic shot proposals, measure cuts with `intelligence.py inspect`, then extract representative frames around the candidate boundaries with `review_render.py`. Rank segments by story purpose, subject visibility, focus, unobstructed action, usable duration and continuity with adjacent shots. Inspect playback before choosing between nearly equivalent shots. Scene-change measurements can miss dissolves and mistake flashes for cuts.

For typography, review at delivery size and at phone size. Keep lines short, prioritize one headline per beat, give the viewer enough reading time, and inspect contrast over the brightest and darkest background frames. Pick a motion hierarchy with one primary movement at a time. Use audio to support transitions and maintain a clear speech foreground.

For QA, request a separate review of the brief, rendered cut, extracted frames and audio before applying corrections. Document the time, visible or audible evidence, impact, proposed fix and what to check on the next render. Sample frames between cuts and watch motion at playback speed. A clean decode and safe peak level establish technical checks. Human review supplies evidence about creative quality, performance and product fidelity.

For a creative comparison, take two new renders of the same brief and view them in randomized order. Mark where the viewer first sees the promise, understands the action and receives the payoff. Compare subject recognition, reading time, motion continuity, base audio and fidelity to the product or performance. Look for a specific defect that survives a clip being viewed without sound. Fix it in one variant and verify the relevant timestamp on the new render. Describe differences you observed and keep task measurements separate from guesses about an audience's reaction.
