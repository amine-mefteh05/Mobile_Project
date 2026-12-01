"""Tiny adb + uiautomator driver for capturing UniMate demos."""
import os, re, subprocess, time, json
import xml.etree.ElementTree as ET

ADB = os.path.join(os.environ["LOCALAPPDATA"], "Android", "Sdk", "platform-tools", "adb.exe")
PKG = "com.unimate"
TAPLOG = []  # (host_time, x, y, kind)


def sh(*args, check=False, text=True):
    r = subprocess.run([ADB, *args], capture_output=True, text=text, encoding="utf-8", errors="replace")
    if check and r.returncode:
        raise RuntimeError(r.stderr)
    return r.stdout


def shell(cmd):
    return sh("shell", cmd)


def dump():
    for _ in range(4):
        out = sh("exec-out", "uiautomator dump /dev/tty")
        i = out.find("<?xml")
        if i >= 0:
            xml = out[i:out.rfind(">") + 1]
            try:
                return ET.fromstring(xml)
            except ET.ParseError:
                pass
        time.sleep(0.5)
    raise RuntimeError("dump failed: " + out[:200])


def _bounds(n):
    a = list(map(int, re.findall(r"\d+", n.get("bounds"))))
    return a


def find(rid=None, text=None, contains=None, desc=None, root=None, all_=False):
    root = root if root is not None else dump()
    hits = []
    for n in root.iter("node"):
        if rid and not n.get("resource-id", "").endswith(":id/" + rid):
            continue
        if text and n.get("text") != text:
            continue
        if contains and contains.lower() not in (n.get("text", "") + n.get("content-desc", "")).lower():
            continue
        if desc and n.get("content-desc") != desc:
            continue
        hits.append(n)
    if all_:
        return hits
    return hits[0] if hits else None


def center(n):
    x1, y1, x2, y2 = _bounds(n)
    return (x1 + x2) // 2, (y1 + y2) // 2


def tap(x, y, log=True):
    if log:
        TAPLOG.append((time.time(), x, y, "tap"))
    shell(f"input tap {x} {y}")


def tap_node(n, dy=0):
    x, y = center(n)
    tap(x, y + dy)


def tap_on(timeout=8, **kw):
    t0 = time.time()
    while time.time() - t0 < timeout:
        n = find(**kw)
        if n is not None:
            tap_node(n)
            return n
        time.sleep(0.4)
    raise RuntimeError(f"not found: {kw}")


def swipe(x1, y1, x2, y2, ms=400, log=True):
    if log:
        TAPLOG.append((time.time(), x1, y1, "down"))
        TAPLOG.append((time.time() + ms / 1000, x2, y2, "up"))
    shell(f"input swipe {x1} {y1} {x2} {y2} {ms}")


def type_text(t):
    shell("input text " + t.replace(" ", "%s").replace("'", ""))


def back():
    TAPLOG.append((time.time(), -1, -1, "back"))
    shell("input keyevent 4")


def screencap(path):
    data = subprocess.run([ADB, "exec-out", "screencap", "-p"], capture_output=True).stdout
    open(path, "wb").write(data)


def launch(clear=False):
    if clear:
        shell(f"pm clear {PKG}")
    shell(f"am start -W --display 0 -n {PKG}/.MainActivity")


def stop():
    shell(f"am force-stop {PKG}")


def clear_field():
    shell("input keyevent KEYCODE_MOVE_END")
    shell("input keyevent " + " ".join(["KEYCODE_DEL"] * 12))


def pick_day(day_desc):
    tap_on(desc=day_desc) if find(desc=day_desc) else tap_on(contains=day_desc)
    time.sleep(0.4)
    tap_on(rid="confirm_button"); time.sleep(0.8)


def hide_kb():
    if "mInputShown=true" in shell("dumpsys input_method | grep mInputShown"):
        back(); time.sleep(0.4)


def add_task(title, chip, prio, day_desc, minutes, notes=None, slow=False):
    p = 0.6 if slow else 0.3
    tap_on(rid="editTaskTitle"); time.sleep(p); type_text(title); time.sleep(p)
    if notes:
        tap_on(rid="editTaskDescription"); time.sleep(p); type_text(notes); time.sleep(p)
    hide_kb()
    tap_on(rid=chip); time.sleep(p)
    tap_on(rid=prio); time.sleep(p)
    tap_on(rid="editTaskDeadline"); time.sleep(1.0)
    pick_day(day_desc)
    tap_on(rid="editTaskDuration"); time.sleep(p); clear_field(); type_text(str(minutes)); time.sleep(p)
    hide_kb()
    tap_on(rid="btnSaveTask"); time.sleep(1.2)


def set_time(field_rid, hh, mm):
    tap_on(rid=field_rid); time.sleep(1.0)
    n = find(rid="material_hour_text_input")
    x, y = center(n); tap(x, y - 30); time.sleep(0.3)
    keys(hh); time.sleep(0.3)
    n = find(rid="material_minute_text_input")
    x, y = center(n); tap(x, y - 30); time.sleep(0.3)
    keys(mm); time.sleep(0.3)
    tap_on(rid="material_timepicker_ok_button"); time.sleep(0.8)


def add_event(title, chip, start, end, location=None):
    tap_on(rid="editEventTitle"); time.sleep(0.3); type_text(title); time.sleep(0.3)
    hide_kb()
    tap_on(rid=chip); time.sleep(0.3)
    set_time("editEventStartTime", *start.split(":"))
    set_time("editEventEndTime", *end.split(":"))
    if location:
        tap_on(rid="editEventLocation"); time.sleep(0.3); type_text(location); time.sleep(0.3)
        hide_kb()
    tap_on(rid="btnSaveEvent"); time.sleep(1.2)


def keys(digits):
    shell("input keyevent KEYCODE_MOVE_END KEYCODE_DEL KEYCODE_DEL KEYCODE_DEL " + " ".join("KEYCODE_" + c for c in digits))
