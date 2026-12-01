"""Use PowerPoint itself to embed the demo videos with native playback settings, then export PNGs.

- each 'VIDEO|<name>' placeholder is replaced by the embedded MP4 at the same position/size
- poster frame = first frame of the composed video
- main-sequence 'Play' effect: trigger After Previous, delay 4 s  -> starts automatically 4 s after the slide appears
- muted, not hidden, not looped, not rewound
- slide auto-advances when the video is over (advance time = 4 s + duration + 1.5 s); click still advances
"""
import json, os, sys, time
import win32com.client as win32

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
BASE = os.path.join(OUT, "UniMate_Presentation_base.pptx")
FINAL = os.path.join(OUT, "UniMate_Presentation.pptx")
PNG = os.path.join(HERE, "render")
DELAY = 4.0

msoAnimEffectMediaPlay = 83
msoAnimTriggerAfterPrevious = 3
ppSaveAsOpenXMLPresentation = 24

app = win32.Dispatch("PowerPoint.Application")
app.Visible = True
pres = app.Presentations.Open(BASE, WithWindow=False)
report = []
for slide in pres.Slides:
    targets = [sh for sh in slide.Shapes if sh.Name.startswith("VIDEO|")]
    for ph in targets:
        name = ph.Name.split("|", 1)[1]
        mp4 = os.path.join(OUT, "assets", "videos", name + ".mp4")
        poster = os.path.join(OUT, "assets", "videos", name + "_poster.png")
        meta = json.load(open(mp4 + ".json"))
        L, T, W, H = ph.Left, ph.Top, ph.Width, ph.Height
        z = ph.ZOrderPosition
        ph.Delete()
        v = slide.Shapes.AddMediaObject2(mp4, False, True, L, T, W, H)
        v.Name = "Démo vidéo " + name
        v.LockAspectRatio = True
        while v.ZOrderPosition > z:
            v.ZOrder(3)  # msoSendBackward: keep it where the placeholder was (above the shadow)
        mf = v.MediaFormat
        try:
            mf.Muted = True
            mf.Volume = 0
        except Exception as e:
            print("mute:", e)
        try:
            mf.SetDisplayPictureFromFile(poster)
        except Exception as e:
            print("poster:", e)
        # remove any effect PowerPoint attached automatically to this shape
        seq = slide.TimeLine.MainSequence
        for i in range(seq.Count, 0, -1):
            if seq.Item(i).Shape.Name == v.Name:
                seq.Item(i).Delete()
        its = slide.TimeLine.InteractiveSequences
        for k in range(its.Count, 0, -1):
            isq = its.Item(k)
            for i in range(isq.Count, 0, -1):
                if isq.Item(i).Shape.Name == v.Name:
                    isq.Item(i).Delete()
        eff = seq.AddEffect(v, msoAnimEffectMediaPlay, 0, msoAnimTriggerAfterPrevious)
        eff.Timing.TriggerDelayTime = DELAY
        ps = v.AnimationSettings.PlaySettings
        ps.PlayOnEntry = True
        ps.HideWhileNotPlaying = False
        ps.LoopUntilStopped = False
        ps.RewindMovie = False
        ps.StopAfterSlides = 1
        dur = mf.Length / 1000.0 if mf.Length else meta["duration"]
        tr = slide.SlideShowTransition
        tr.AdvanceOnClick = True
        tr.AdvanceOnTime = True
        tr.AdvanceTime = round(DELAY + dur + 1.5, 1)
        report.append(dict(slide=slide.SlideIndex, video=name, duration=round(dur, 2), advance=tr.AdvanceTime,
                           trigger=eff.Timing.TriggerType, delay=eff.Timing.TriggerDelayTime, muted=mf.Muted))
pres.SaveAs(FINAL, ppSaveAsOpenXMLPresentation)
pres.Close()

# re-open the saved file and verify what PowerPoint actually stored
pres = app.Presentations.Open(FINAL, WithWindow=False)
check = []
for slide in pres.Slides:
    for sh in slide.Shapes:
        if sh.Type == 16:  # msoMedia
            seq = slide.TimeLine.MainSequence
            effs = [seq.Item(i) for i in range(1, seq.Count + 1) if seq.Item(i).Shape.Name == sh.Name]
            check.append(dict(slide=slide.SlideIndex, shape=sh.Name, media_type=sh.MediaType,
                              length_s=sh.MediaFormat.Length / 1000.0, linked=sh.MediaFormat.IsLinked if hasattr(sh.MediaFormat, "IsLinked") else None,
                              effects=[(e.EffectType, e.Timing.TriggerType, e.Timing.TriggerDelayTime) for e in effs],
                              muted=sh.MediaFormat.Muted, adv_on_time=slide.SlideShowTransition.AdvanceOnTime,
                              adv_time=slide.SlideShowTransition.AdvanceTime))
os.makedirs(PNG, exist_ok=True)
for f in os.listdir(PNG):
    os.remove(os.path.join(PNG, f))
for slide in pres.Slides:
    slide.Export(os.path.join(PNG, f"slide-{slide.SlideIndex:02d}.png"), "PNG", 1920, 1080)
pres.Close()
print(json.dumps({"inserted": report, "verified_after_save": check}, indent=1, ensure_ascii=False))
