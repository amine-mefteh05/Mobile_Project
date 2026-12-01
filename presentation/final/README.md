# UniMate — presentation package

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
