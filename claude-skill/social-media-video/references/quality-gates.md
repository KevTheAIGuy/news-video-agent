# Quality gates for avatar videos

Run these on the encoded `final.mp4` and on the delivered copy, not only on `spec.json`.

## Route

- **Classic route** (`make_final.py`): every row in the table below applies.
- **Short kit** (`short-kit/`): the legacy checker scripts do not apply. Use `build.py`'s own refusals (anchor,
  cut and motion-gap checks), `npx hyperframes lint` and `check` (runtime, layout, motion, contrast), the
  `qa_frames.py` cut and mid sheets from the actual render, and `finish.py`'s `check.json` (frames, loudness,
  delivered copy hash). Word highlights live in the HTML, not `captions.ass`. Never claim a checker ran that did not.

Short-form acceptance, both routes:

| Gate | Evidence | Failure to correct |
|---|---|---|
| Purposeful scenes | Opening, explanation and payoff frames at full and phone size, each mapped to the spoken phrase it shows | Decorative motion with no meaning; every scene reduced to the same bullet card |
| Captions and screen proof readable in every layout | A sample from each layout and around each change of layout | The caption band covers the presenter's face or the key line of a screenshot; a mock screen presented as a real result |
| Question close | A topic question plus "comment below", timed to the closing words, with frames before, during and after the last cut | A keyword-only ask; a flash or double face at the last cut |
| Clear narration over the bed | Measured mix loudness (about -16 LUFS), the bed's level under speech, one listen where possible | Music buries the voice or a test clip; a picture-only revision silently changed the narration |

Three rules govern how the gates behave:

- **Report only, never pause.** The pipeline runs end to end with no stops for routine fixes. The gate
  sheet writes its results into the final summary. It does not stop a run, and it does not ask
  the user a question mid-pipeline. Anything cheap to fix (a `spec.json` time, an SFX `t`, a caption
  rebuild, a re-run of `make_final.py`) gets fixed inside the run, and the row records the fix.
- **Report every row, pass and fail.** No filtering down to the serious ones, no dropping rows that
  passed. The user filters, the model does not.
- **Never claim a check you did not run.** If a frame was not extracted, if `check_sfx.py` never
  ran, if no word was spot-checked against `words.json`, the row says `not checked` and names what
  is missing. A guess written as a pass is worse than a blank.

| Gate | Required evidence | Fail examples |
|---|---|---|
| Reason to stay past 3s | First two lines of `script.txt` read against `words.json` timings: by 3.0s a specific promise, an unresolved question, or a named stake is spoken, and the payoff for it lands before `cta_start`. Quote the words that carry it and the words that pay it off. | Opens on a category statement ("AI is changing marketing") that owes the viewer nothing. Teases "the one thing nobody tells you" and never returns to it. The payoff falls after `cta_start`, so it plays over the CTA card and reads as an ad. |
| Visible evidence in the first 3s | Frames extracted from `final.mp4` at 0.03s, 1.0s and 2.5s. Name what is on screen in each: avatar framing, the caption words showing, the first overlay segment or cutaway. Cross-check those caption words against `words.json` for that window. | The 0.03s frame is black or a half-faded first frame. Nothing moves but captions until 6s, so the first onset in `check_motion.py` sits well past 3s. The face is cropped at the top because `avatar_crop_x` was left at a value set for a different look. |
| Safe zone and minimum fonts | Extracted frames at every cutaway, every overlay segment and the CTA card, measured against the "Safe zone & legibility" block in SKILL.md, which owns the numbers (top, bottom and side margins, headline, body and label minimums). List the timestamps you checked. | A cutaway headline runs to the right edge with no side margin. A stat label sits below the bottom bound and the platform nav button covers it. A scene author dropped a source line under the label minimum and it turns to mush at phone size. |
| Captions on word onset | `words.json` word start times against `captions.ass`, plus one listen or one frame at a mid-video word boundary. Spot-check three words spread across the timeline, one of them the first word. | The active-word highlight runs a few tenths ahead of the voice for the whole video because `captions.ass` was built before the VO was re-generated. A word from a trimmed sentence still shows. The last syllable is missing because `spec["duration"]` is short of the real VO length. |
| No motion gap over 4s | `python scripts/check_motion.py <slug> --strict`, with the longest gap and any `hold_reason` entries named in the report. | The opening runs 7.4s on the bare talking head before the first cutaway. A 5s avatar beat sits between two cutaways with no overlay covering it. A gap silenced by a `hold_reason` that says nothing real ("intentional"), which hides the defect instead of fixing it. |
| Overlay clear of cutaways | `python scripts/check_overlay.py <slug>` prints PASS. If the video carries no overlay, the row says so. | An overlay segment starts 0.1s before a cutaway ends, so a step title draws on top of the b-roll. A segment runs past `duration`, gets trimmed, and the gap it was added to cover comes back. |
| Layout readable at phone scale | The same hero frames downscaled to phone width and looked at again, plus the PiP exclusion zone from `hyperframes-scene-contract.md` (key content out of the bottom-left PiP area and out of the caption band). | A dense KPI table that is fine at 1080 wide and illegible on a phone. The circular PiP covers the one number the scene exists to show. The caption band overlaps a scene's bottom row of chips. |
| Contiguous transitions | `python scripts/check_transitions.py <slug>` prints PASS, plus extracted frames at each contiguous boundary (`boundary` and `boundary+0.1s`) showing the outgoing scene held with the next fading in over it. | A 0.2s gap between two cutaways meant to run together, so the full-screen avatar flashes for a few frames. A scene that ends on a mid-animation pose or a faded-out state, so the held last frame looks broken through the dissolve. |
| Card matches the spoken words | For every cutaway and every overlay segment, the exact phrase from `words.json` inside that window, quoted next to the card's headline or title. | A "3x more leads" stat card sits under a sentence about posting consistency. An overlay badge reads "Step 02" while the VO is still on step one. A cutaway written from the original b-roll notes runs over a line that changed in the voice-score pass. |
| Named entities and brand marks verified | Every proper noun in `script.txt` and every mark or wordmark on screen traced to a source actually opened or a file actually supplied, named per entity. Never invent, approximate, trace from memory, or generate an existing brand's logo. With no verified asset, use plain brand-name text in `brand.json` (`wordmark` set, `logo` null). | A generated approximation of a real company's logo on the CTA card. A person's name and title stated from memory, title wrong. A stat attributed to a report nobody opened. A supplied logo stretched off its real proportions to fill the card. |
| Proof is real | When the topic allowed a real test of the tool, the test inputs, raw outputs and the machine check that verified the result sit in the project, and every on-screen result matches that evidence. Vendor claims are labelled as the vendor's. If no test was possible, the row says why. | A "v4 sounds better" card with no clip behind it. A test result stated from the vendor's blog instead of the run. The on-screen label says "phone vibrates" but the evidence file shows a different take. |
| Test clips heard clean | Mix minus voiceover measured inside each test window (non-voice energy near silence, about -50 dB or lower), both clips on one shared gain, and the key effect's level compared with nearby speech in the delivered file. Give the numbers. | Music under the A/B masks the sound being judged. A swipe effect lands on the v4 clip and reads as the model's output. One clip normalized louder than the other, so the louder one wins by volume. |
| Hero moment at full size | One full-resolution crop of the payoff frame (the reveal, the test result, the turn), looked at, with what it shows named. Contact sheets alone do not count here. | The chip "ignites" but the glow clips at the card edge. A numbered badge sits half outside the zoomed screenshot. The waveform label covers the very bars it names. |
| Script read-through | The final `script.txt` (after every trim) read aloud once against your own voice and style rules, with any rule it breaks named. | The check ran on an earlier draft and `script.txt` was edited for length afterwards. An em-dash or a banned phrase survives in the spoken line because the check ran before the final trim. |
| SFX land on the motion | `python scripts/check_sfx.py <slug>`: each placement audible in its window, gaps near -90 dB, and each `t` traced to its scene's GSAP position plus the scene `start` (or the template's `*At` key from the scene contract). | An alarm hit lands 0.4s after the alert slams in, so it reads as a mistake. An SFX on every cutaway boundary instead of on real motion beats, which turns into noise. A `t` eyeballed from watching, off by a third of a second, with `check_sfx.py` never run. |
| Music under the voice | `volumedetect` mean on `final.mp4` compared with the VO-only level, a rise of only a few dB, and the current profile's speech-clear mix verified against the actual assets; no universal gain ceiling. Give the numbers you measured. | The bed at 0.22 and the voice sits inside it on quiet lines. Music raised to compensate for a track that does not sound like music, when the fix is re-running `gen_music.py`. The bed buries the closing CTA line. |
| Delivery | The file at `<delivery-folder>/<Title> - final.mp4` exists (`<delivery-folder>` is set in SKILL.md step 9), and `ffprobe` on that copy confirms 1080x1920, 30fps, an audio stream, and a duration matching `spec["duration"]`. Report the full path, the duration, and which avatar look ran. | Only `projects/<slug>/final.mp4` exists and the delivery folder has no copy. The filename is the kebab slug rather than a readable Title-Case name. A previous version of the same topic was overwritten because no distinguisher was added. `ffprobe` was run on the engine master, so a broken delivered copy ships unnoticed. |

Calibrate any new check with a negative control before trusting it. Shift a caption 0.3s, open a
one-frame gap between two contiguous cutaways, move an SFX `t` by half a second. If the check still
passes, the check is wrong. Do not loosen a threshold to get the current output green.

State the review modality when it limits the finding. `check_sfx.py` proves an effect fires in its
window, not that it sounds right. `check_motion.py` proves an onset exists, not that the onset is
interesting. An extracted frame proves a layout, not that the animation reads cleanly in motion.
Never report one as the other.
