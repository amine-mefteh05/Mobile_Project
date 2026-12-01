"""Run the real slideshow on slides 6-7 and record what PowerPoint does over time."""
import os, time, json
import win32com.client as win32

HERE = os.path.dirname(os.path.abspath(__file__))
FINAL = os.path.join(HERE, "out", "UniMate_Presentation.pptx")
SHOT = os.path.join(HERE, "playtest"); os.makedirs(SHOT, exist_ok=True)

app = win32.Dispatch("PowerPoint.Application")
pres = app.Presentations.Open(FINAL, WithWindow=False)
ss = pres.SlideShowSettings
ss.StartingSlide = 6
ss.EndingSlide = 7
ss.RangeType = 2          # ppShowSlideRange
ss.AdvanceMode = 2        # ppSlideShowUseSlideTimings
ss.ShowType = 1           # speaker (full screen)
win = ss.Run()
t0 = time.time()
vid = [sh for sh in pres.Slides(6).Shapes if sh.Type == 16][0]
log = []
while time.time() - t0 < 36:
    t = time.time() - t0
    try:
        pos = win.View.CurrentShowPosition
        try:
            st = win.View.Player(vid.Id).State   # 0 stopped, 1 paused, 2 playing (ppPlayerState)
            cur = win.View.Player(vid.Id).CurrentPosition
        except Exception:
            st, cur = None, None
        log.append((round(t, 1), pos, st, cur))
    except Exception as e:
        log.append((round(t, 1), "ended", str(e)[:40], None))
        break
    time.sleep(0.5)
try:
    win.View.Exit()
except Exception:
    pass
try:
    pres.Close()
except Exception:
    pass
# compact report: state changes only
prev = None
for row in log:
    key = (row[1], row[2])
    if key != prev:
        print(row)
        prev = key
print("last:", log[-1])
