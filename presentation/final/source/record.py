"""Record a scripted UniMate demo on the emulator: screenrecord + tap log (JSON)."""
import json, subprocess, sys, time, os
import dev

OUT = os.path.join(os.path.dirname(__file__), "rec")
os.makedirs(OUT, exist_ok=True)


def tap_up():
    """Tap the toolbar navigation icon (back arrow / close X)."""
    r = dev.dump()
    for n in r.iter("node"):
        if n.get("class", "").endswith("ImageButton"):
            x1, y1, x2, y2 = dev._bounds(n)
            if y2 <= 300 and x1 < 200:
                dev.tap_node(n)
                return
    dev.back()


def hold(s):
    time.sleep(s)


def scenario_whatnow():
    hold(2.8)
    dev.tap_on(rid="btnWhatNowAction"); hold(3.0)
    tap_up(); hold(1.6)
    dev.tap_on(rid="layoutRecommendedSpot"); hold(3.0)
    dev.tap_on(rid="btnCompareSpot"); hold(3.2)
    tap_up(); hold(1.2)
    tap_up(); hold(2.0)


def scenario_planweek():
    hold(2.5)
    dev.tap_on(rid="btnQuickPlanWeek"); hold(3.4)
    dev.swipe(540, 1750, 540, 1050, 700); hold(1.8)
    dev.tap_on(rid="btnApprovePlan"); hold(2.2)
    dev.tap_on(rid="nav_planner"); hold(2.4)
    dev.tap_on(contains="Wednesday"); hold(2.6) if dev.find(contains="Wednesday") else hold(0.1)


def scenario_opportunity():
    hold(2.2)
    dev.tap_on(rid="nav_discover"); hold(2.0)
    dev.tap_on(rid="segOpps"); hold(2.0)
    dev.tap_on(text="Advanced Android Architecture Workshop"); hold(2.8)
    dev.tap_on(rid="btnAddDeadlineAsTask"); hold(2.6)
    tap_up(); hold(1.4)
    dev.tap_on(rid="nav_tasks"); hold(3.0)


SCEN = {"whatnow": scenario_whatnow, "planweek": scenario_planweek, "opportunity": scenario_opportunity}

if __name__ == "__main__":
    name = sys.argv[1]
    dev.TAPLOG.clear()
    dev.shell("rm -f /sdcard/rec.mp4")
    p = subprocess.Popen([dev.ADB, "shell", "screenrecord", "--bit-rate", "16000000", "/sdcard/rec.mp4"])
    # wait until the recorder process exists on the device
    for _ in range(50):
        if dev.shell("pidof screenrecord").strip():
            break
        time.sleep(0.1)
    t_start = time.time()
    SCEN[name]()
    t_end = time.time()
    # force a few more frames so the encoder flushes the real ending (cut away later)
    hh = dev.shell("date +%H%M").strip()
    for k in range(4):
        dev.shell("am broadcast -a com.android.systemui.demo -e command clock -e hhmm " + ("0000" if k % 2 == 0 else hh))
        time.sleep(0.4)
    time.sleep(1.0)
    dev.shell("pkill -INT screenrecord")
    time.sleep(1.5)
    p.wait(timeout=10)
    subprocess.run([dev.ADB, "pull", "/sdcard/rec.mp4", os.path.join(OUT, name + ".mp4")], check=True)
    json.dump({"t_start": t_start, "t_end": t_end, "taps": dev.TAPLOG}, open(os.path.join(OUT, name + ".json"), "w"), indent=1)
    print("recorded", name, round(t_end - t_start, 1), "s,", len(dev.TAPLOG), "taps")
