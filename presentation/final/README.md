# UniMate — presentation package

## Version 6 (2 December 2026): speaker notes for two presenters

`UniMate_Presentation_v6.pptx` is the **current deck**. Its slides, animations and videos are byte-for-byte the same as v5. Only the speaker notes changed: each slide's notes hold the speech from `Discours_UniMate_v5_deux_etudiants.md`.
- Each note starts with "ÉTUDIANT 1 · PARTIE 1" or "ÉTUDIANT 2 · PARTIE 2". The speech follows, then "→ Transition".
- Student 1 presents slides 1–6 and 10, plus the hidden backup slides 7–9. Student 2 presents slides 11–15.
- The questions-and-answers list is in the notes of slide 15.
- The notes appear only in Presenter View (Slide Show → Use Presenter View) and are never projected.
- Rebuild with `python source/v4/add_notes.py`.

## Version 5 (2 December 2026): neural voice, loudness-normalised audio

`UniMate_Presentation_v5.pptx` was the current deck until v6. It has the same 15 slides as v4. The only change is that slide 5 embeds `UniMate_Video_v2.mp4`. v3 and v4 are kept unchanged.

| File | What it is |
| --- | --- |
| `UniMate_Presentation_v5.pptx` | The deck. The video is on slide 5, after the problem (2), the solution (3) and the lead-in (4). It is followed by the return slide (6), then concentration, Intent, MVC, TPs and the conclusion. |
| `UniMate_Video_v2.mp4` | 2 min 50, 1920×1080, French narration, French subtitles burned in. |
| `UniMate_Video_v2.fr.srt` / `.vtt` | The same 47 subtitles as separate files. |
| `UniMate_Video_v2_Script_FR.md` | Voice-over script with timecodes. |
| `Discours_UniMate_v5_deux_etudiants.md` | Spoken script for two presenters. Student 1 takes slides 1–6 and 10, Student 2 takes slides 11–15. |

**Production notes**
- **The voice is synthetic.** It is Microsoft's neural voice `fr-FR-HenriNeural`, generated with `edge-tts` 7.4.2 (`source/v4/synth.py`). edge-tts sends the narration text to Microsoft's online speech service. Henri was chosen over `fr-FR-RemyMultilingualNeural` for its calmer delivery, which suits a jury presentation.
- **Pace:** 140–170 words per minute. Five scenes that came out faster were slowed by 5% (`--scene-rate`). No line was sped up.
- **Script:** a few lines were reworded so they sound spoken rather than written. Suspension points mark the pauses. Numbers are written out for the voice and shown as digits in the subtitles.
- **Subtitles and on-screen animations** are timed from edge-tts word timestamps (`WordBoundary`).
- **Audio:** narration only, no music and no sound effects. Loudness is normalised with ffmpeg `loudnorm` in two passes, giving −16.0 LUFS integrated and a −1.3 dBFS true peak (measured with `ebur128`).
- **Pipeline items that do not exist in this project:** `presentation/production/`, `audio/score.py`, `audio/mix.py`, `assemble.sh`, and the `N01.wav`–`N19.wav` human-voice slots. None of them were found anywhere on this machine or in git history. That is why there is no procedural music or ducking, and why the human-voice replacement is manual (see the script file).
- **Rebuild:** `synth.py <voice_dir> --voice fr-FR-HenriNeural --scene-rate title=-5% --scene-rate whatnow=-5% --scene-rate opportunity=-5% --scene-rate places=-5% --scene-rate relations=-5%`, then `NAME=UniMate_Video_v2 build_video.py <voice_dir> <out>`, then `DECK_NAME=UniMate_Presentation_v5 upgrade_deck.py <video> <poster> <seconds>`. `synth.py --engine windows` still produces the v4 Julie voice.
- **Not verified here:** PowerPoint is still not installed on this machine. Run the slideshow once from slide 3 in PowerPoint 2016 or later before the talk. A PDF export cannot play video; for a PDF or Google Slides version, play `UniMate_Video_v2.mp4` separately at slide 5.

## Version 4 (1 December 2026): deck + narrated video

`UniMate_Presentation_v4.pptx` was the current deck until v5. It is built from v3, which is left untouched.

| File | What it is |
| --- | --- |
| `UniMate_Presentation_v4.pptx` | 15 slides (12 shown, 3 hidden). Editable, notes in Presenter View, all videos embedded. |
| `UniMate_Video.mp4` | The product video: 2 min 36, 1920×1080, 30 fps, French narration, French subtitles burned in. |
| `UniMate_Video.fr.srt`, `UniMate_Video.fr.vtt` | The same 47 subtitles as separate files (max. 2 lines of about 42 characters). |
| `UniMate_Video_Script_FR.md` | The voice-over script: each scene, what is on screen, the timecodes and the text. |
| `assets/videos/screen_tour.mp4` | The silent loop on slide 4: the five real tab screens, with a touch mark on the tab that opens the next one. |
| `source/v4/` | The scripts that produced all of the above. |

What changed from v3:
- **Slide 3 (solution):** the three real screens fade in one after another, then the relay chain builds from left to right. The animation starts by itself and takes about 3 s.
- **Slide 4 (new, lead-in):** what the video will show. The phone plays the screen loop.
- **Slide 5 (new):** the video in full screen. It starts 0.5 s after the slide appears and moves to slide 6 when it ends. A click on the video pauses it.
- **Slide 6 (new, back to the talk):** the "Relations entre les activités" diagram from the 28 November deck. Its links were checked in the code. It builds itself in about 5 s and ends with the Intent banner that leads into slide "Sous le capot · Intent".
- **v3 demo slides:** kept as **hidden** slides 7–9, as a backup for questions.
- **Slides 10–15:** unchanged (concentration, Intent, MVC, TP, conclusion, thanks). Footer numbers still run 01–12 over the visible slides.
- Talk length: about 9 to 10 minutes including the video.

How the video was made:
- **Visuals:** the emulator screenshots and phone mockups in `assets/`, and the three real recordings `demo_*.mp4`. Demo 2 is sped up ×1.6 (its first 3.8 s on the home screen are cut). Demo 3 runs ×1.1, demo 1 ×1.12. Nothing is mocked up. The diagram, labels, timeline and highlights are drawn on top, in the app palette.
- **Narration:** the Windows French voice "Microsoft Julie" (local synthesis, `source/v4/tts.ps1`). Every claim comes from v3's script or was re-checked in the code: 60 min rule, 90 min + 15 min pause, 80 % budget rule, seed data. No music.
- **Subtitles:** cut from the synthesiser's own word timestamps, so they match the voice. French spacing (no-break space before « : ; ? ! »).
- **Rebuild:** `synth.py <voice_dir>`, then `build_video.py <voice_dir> <out_dir>`, then `build_screen_tour.py`, then `upgrade_deck.py <video> <poster> <seconds>`, then `make_script_doc.py`. They need Python with `python-pptx`, `pillow`, `numpy`, `imageio-ffmpeg`.

Limits:
- **PowerPoint is not installed on the machine that built v4.** Media and animation timing were written as XML, following the structure PowerPoint itself wrote in v3. The package was re-opened with python-pptx, and slides 3–6 were checked with an approximate renderer (`source/v4/render_preview.py`). **Open the deck once in PowerPoint and run the slideshow from slide 3 before the talk.**
- The voice is synthetic. To use a human voice, follow "Réenregistrer avec une vraie voix" in `UniMate_Video_Script_FR.md`.

Amine Mefteh & Chedi Dammek · LSI3 · Développement mobile · Enseignante responsable : Rim Magdich (Faculté des Sciences de Sfax)

| File | What it is |
| --- | --- |
| `UniMate_Presentation_v3.pptx` | **Current deck: short, story-driven version.** 12 editable slides, 16:9, in French, with names on the cover. Three demo videos are embedded in the file. The full oral script is in each slide's notes, so it shows in Presenter View. |
| `UniMate_Presentation.pptx`, `UniMate_Presentation_v2.pptx` | Earlier 19-slide versions, kept because they were open in PowerPoint. They can be deleted. |
| `UniMate_Presenter_Script.pdf` | The full oral script in French: one section per slide, with the speech, what the slide shows, technical points, the transition and the timing. It also has the short versions for the video slides and likely jury questions. |
| `assets/` | Everything the slides use: emulator screenshots, phone mockups, demo videos and posters, diagrams, icons, logos, and PNG renders of every slide. |
| `source/` | The scripts that produced the package, kept for reference (see "Rebuilding" below). |

Timing: about 7 to 8 minutes without questions.

Storyline: the problem ("11:15, what do you do?") → the solution → 3 live demos → concentration → under the hood (Intent, MVC) → from the TPs to the project → conclusion.

## Running the presentation

1. Open `UniMate_Presentation_v3.pptx` in **PowerPoint 2016 or later** (Windows or Mac).
2. Start the slideshow from the beginning (F5). On a second screen or projector, PowerPoint opens **Presenter View** automatically. If it doesn't, turn on Slide Show → "Use Presenter View". The notes panel shows the full script for each slide: timing, the one-liner to say during each video, the speech, and a technical answer under "Si on vous demande" (not to be read aloud). Use the A/A buttons under the notes to change the text size.
3. **Video slides (4, 5, 6):** each video starts by itself **4 seconds** after the slide appears. It plays silently (the MP4s have no audio track). When it ends, the slide **advances automatically** 1.5 s later.
   - Clicking still works at any time: a click during the video skips to the next slide.
   - To keep full manual control, untick **Slide Show → Use Timings**. The videos still start automatically, but you move on with a click.
4. All other slides advance on click and use a short fade.

These settings were written by PowerPoint itself (through automation), not imitated. After saving, the file was reopened and checked:

| Slide | Video | Length | Play effect | Trigger | Delay | Auto-advance |
| --- | --- | --- | --- | --- | --- | --- |
| 4 | `demo_whatnow.mp4` | 24.6 s | Media Play | After Previous | 4.0 s | 30.1 s |
| 5 | `demo_opportunity.mp4` | 28.2 s | Media Play | After Previous | 4.0 s | 33.7 s |
| 6 | `demo_planweek.mp4` | 24.9 s | Media Play | After Previous | 4.0 s | 30.4 s |

A live slideshow run, monitored through PowerPoint's player API, showed this timeline. The video stays on its poster frame, starts playing at about 5.2 s (the 4 s delay plus the fade-in), stops at the end of the clip, and the show moves to the next slide at about 31.3 s.

Compatibility notes:
- The videos are **embedded**, not linked: copying the `.pptx` alone is enough.
- Google Slides and Keynote import the deck, but they ignore the delayed autoplay and the auto-advance. Use PowerPoint on presentation day.
- Fonts: Georgia (titles), Calibri (text) and Consolas (code). All three ship with Windows and Office, so no installation is needed.

## How the demos were made

- They are real recordings of the app (`app-debug.apk` built from this repository) on the `Pixel_6` emulator, captured with `adb screenrecord`. No screen is mocked up.
- The interactions were scripted with `adb input` and uiautomator. The device clock was set to Tuesday 1 December 2026 at **11:15** (demos 1 and 2) and **07:50** (demo 3). At those times the assistant shows its normal behaviour: free time before the next event, and a full day still to plan.
- Android does not draw a mouse pointer in recordings. The cursor was drawn afterwards from the logged tap coordinates and synced to Android's own touch indicator (`show_touches`). Every click you see matches a real tap. Idle waits longer than 1.5 s were shortened, and nothing else was edited.
- The phone frame is baked into each video at the native 1080×2400 ratio, so nothing is stretched.
- Demo data: the app's `SeedData`, plus one task, one event and three expenses entered through the app's own forms.

## Things worth knowing before the talk

- **"Plan my week" ignores the current time.** It plans today starting from the study-day start (08:00). At 11:15 it still offered an 08:00 session, which was already past. Demo 3 is recorded at 07:50 for that reason. The likely questions in the PDF cover this.
- Names: the cover and the last slide show Amine Mefteh & Chedi Dammek. The teacher's name is spelled "Magdich", as on the TP sheets.
- The TP5 card on slide 10 (Intents) comes from the previous presentation's TP table. The TPS folder only contains TP2, TP3 and TP4 (4-1, 4-2, 4-3).
- The app's real palette (`res/values/colors.xml`) is ink-teal `#17423F`, marigold `#F0B541`, paper/cream `#F7F3EC`, ochre-brown `#8A5B00`, burnt orange `#AD4E14` and plum `#6F5A8E`. The deck uses exactly these.

## Rebuilding

The scripts in `source/` are the ones that produced this package. They expect a working folder with `out/`, `icons/` and `render/` next to them, and they need Python with `python-pptx`, `pymupdf`, `reportlab`, `opencv-python`, `imageio-ffmpeg` and `pywin32`, plus PowerPoint for `finalize_ppt.py`. The order is:

1. `setup_data.py`: demo data on the emulator.
2. `record.py <name>`: record a demo.
3. `compose_video.py`: frame the video and add the cursor.
4. `build_deck.py`: the editable deck.
5. `finalize_ppt.py`: PowerPoint embeds the videos, sets playback and exports PNGs.
6. `build_script.py`: the PDF.

Slide titles and the script both live in `content.py`. Edit them there, then rebuild the deck and the PDF so the two stay in sync.
