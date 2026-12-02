#!/usr/bin/env python3
"""
count_crossings.py

     Manual traffic crossing annotation using opencv-python.

Instructions:

[0] Install opencv-python

[1] Define 3 crossing lines:

    python count_crossings.py \
        ../zil-dataset/videos/zil-4-20261110-1306.mp4 \
        --config zil4_lines.json
        --setup

[2] Start an annotation task (can be restarted):

    python count_crossings.py \
        ../zil-dataset/videos/zil-4-20261118-2130.mp4 \
        --config zil4_lines.json \
        --start 1020 \
        --duration 300

[3] Annotate crossings, for each:
    A. Position to the next frame with a crossing event
    B. Select the line with 1, 2, or 3
    C. Select the direction with [+] left / [-] right
    D. Enter the event with a keystroke:
        [b] bicycle
        [c] car
        [m] motorcycle
        [u] bus
        [t] truck

[4] Navigation functions:
    [a] [d]     -- next frame earlier/later
    [j] [l]     -- skip one second earlier/later
    [space]     -- play / pause
    '[' ']'     -- play slower / faster
    [z]         -- undo last event entry
    [q]         -- quit (events are auto-saved)

Hint: to see events so far in the current session, "cat" the output json file.
You can do this while it's running.

"""

import argparse, csv, json, os, time
from pathlib import Path
import cv2

CLASSES = {"b": 1, "c": 2, "m": 3, "u": 5, "t": 7}
FIELDS = ["video_id", "frame_idx", "timestamp_sec", "line_id", "direction", "class_id"]
WIN = "Traffic crossings"


def save(path, data):
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n")
    os.replace(tmp, path)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("video", type=Path)
    p.add_argument("--config", type=Path, default=Path("crossing_lines.json"))
    p.add_argument("--setup", action="store_true")
    p.add_argument("--output", type=Path)
    p.add_argument("--start", type=float, default=0, help="Start offset in seconds")
    p.add_argument(
        "--duration", type=float, default=300, help="Interval duration in seconds"
    )
    p.add_argument("--width", type=int, default=1600)
    a = p.parse_args()
    cap = cv2.VideoCapture(str(a.video))
    if not cap.isOpened():
        p.error("Cannot open video")
    fps = cap.get(cv2.CAP_PROP_FPS)
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if fps <= 0 or total <= 0 or a.start < 0 or a.duration <= 0 or a.width < 320:
        p.error("Invalid video metadata or arguments")
    start = round(a.start * fps)
    end = min(total, start + round(a.duration * fps))
    if start >= end:
        p.error("Empty interval")
    cap.set(cv2.CAP_PROP_POS_FRAMES, start)
    ok, frame = cap.read()
    if not ok:
        p.error("Cannot read initial frame")
    h, w = frame.shape[:2]
    scale = min(1, a.width / w)
    dw, dh = round(w * scale), round(h * scale)
    cfg = (
        json.loads(a.config.read_text())
        if a.config.exists()
        else {"width": w, "height": h, "lines": []}
    )
    if (cfg["width"], cfg["height"]) != (w, h):
        p.error("Configuration resolution mismatch")
    lines = cfg["lines"]
    selected = 0
    pending = []
    direction = "+"
    idx = start
    cv2.namedWindow(WIN, cv2.WINDOW_AUTOSIZE)

    def mouse(event, x, y, flags, param):
        if not a.setup or event != cv2.EVENT_LBUTTONDOWN or y >= dh:
            return
        pending.append([min(w - 1, round(x * w / dw)), min(h - 1, round(y * h / dh))])
        if len(pending) == 2:
            if pending[0] != pending[1]:
                line = {"id": f"L{selected+1}", "a": pending[0], "b": pending[1]}
                if selected < len(lines):
                    lines[selected] = line
                elif selected == len(lines):
                    lines.append(line)
            pending.clear()

    cv2.setMouseCallback(WIN, mouse)
    if not a.setup and len(lines) != 3:
        p.error("Run --setup to define three lines first")
    out = a.output or Path(f"{a.video.stem}_{start}_{end}_crossings.csv")
    meta = out.with_suffix(".json")
    events = []
    session = {
        "video_id": a.video.stem,
        "fps": fps,
        "start_frame": start,
        "end_frame_exclusive": end,
        "configuration": cfg,
    }
    if not a.setup:
        if out.exists():
            if not meta.exists() or json.loads(meta.read_text()) != session:
                p.error(
                    "Existing CSV configuration/interval mismatch; choose another output"
                )
            with out.open(newline="") as f:
                events = list(csv.DictReader(f))
        else:
            save(meta, session)

    def flush():
        tmp = out.with_name(out.name + ".tmp")
        with tmp.open("w", newline="") as f:
            wr = csv.DictWriter(f, fieldnames=FIELDS)
            wr.writeheader()
            wr.writerows(events)
        os.replace(tmp, out)

    if not a.setup:
        flush()

    def seek(n):
        nonlocal idx, frame
        n = max(start, min(end - 1, n))
        if n == idx:
            return True
        if n != idx + 1:
            cap.set(cv2.CAP_PROP_POS_FRAMES, n)
        ok, img = cap.read()
        if ok:
            idx = n
            frame = img
        return ok

    def pt(v):
        return (round(v[0] * dw / w), round(v[1] * dh / h))

    playing = False
    speeds = [0.25, 0.5, 1, 2]
    speed = 1
    deadline = 0
    status = ""
    if events:
        seek(int(events[-1]["frame_idx"]))
        status = "Resumed at last recorded event; avoid counting it twice"
    while True:
        view = cv2.resize(frame, (dw, dh), interpolation=cv2.INTER_AREA)
        for i, line in enumerate(lines):
            x, y = pt(line["a"])
            X, Y = pt(line["b"])
            color = (0, 255, 255)
            cv2.line(view, (x, y), (X, Y), color, 1, cv2.LINE_AA)
            cv2.putText(
                view,
                line["id"],
                (x + 4, y - 5),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                color,
                1,
                cv2.LINE_AA,
            )
        for v in pending:
            cv2.circle(view, pt(v), 5, (0, 255, 255), -1)
        panel = cv2.copyMakeBorder(
            view, 0, 116, 0, 0, cv2.BORDER_CONSTANT, value=(25, 25, 25)
        )
        if a.setup:
            texts = [
                f"SETUP | L{selected+1} | {len(lines)}/3 lines | click two endpoints",
                "1/2/3 select line (create in order); redraw to replace; s save; q quit",
                "a/d step, j/l jump 1 sec",
                status,
            ]
        else:
            texts = [
                f'Frame {idx} | {idx/fps:.3f}s | L{selected+1} {direction} | {speeds[speed]}x | {"PLAY" if playing else "PAUSE"} | {len(events)} events',
                "1/2/3 line | + [L] / - [R] direction | b bicycle  c car  m motorcycle  u bus  t truck",
                "Space play/pause | a/d frame | j/l 1s | [/] speed | z undo | q quit",
                status,
            ]
        for i, t in enumerate(texts):
            cv2.putText(
                panel,
                t,
                (10, dh + 23 + 26 * i),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.53,
                (235, 235, 235),
                1,
                cv2.LINE_AA,
            )
        cv2.imshow(WIN, panel)
        key = cv2.waitKey(10 if playing else 30) & 255
        if key == ord("q") or cv2.getWindowProperty(WIN, cv2.WND_PROP_VISIBLE) < 1:
            break
        if key in map(ord, "123"):
            selected = key - ord("1")
            pending.clear()
        elif key in map(ord, "adjl"):
            playing = False
            seek(idx + {"a": -1, "d": 1, "j": -round(fps), "l": round(fps)}[chr(key)])
        elif a.setup:
            if key == ord("s"):
                if len(lines) == 3:
                    save(a.config, cfg)
                    status = f"Saved {a.config}"
                else:
                    status = "Define all three lines first"
        elif key == ord(" "):
            playing = not playing
            deadline = time.monotonic() + 1 / (fps * speeds[speed])
        elif key in (ord("+"), ord("="), ord("-")):
            direction = "-" if key == ord("-") else "+"
        elif key in (ord("["), ord("]")):
            speed = max(0, min(len(speeds) - 1, speed + (1 if key == ord("]") else -1)))
        elif key == ord("z"):
            if events:
                e = events.pop()
                flush()
                status = f'Undid {e["line_id"]} class {e["class_id"]} at frame {e["frame_idx"]}'
        elif chr(key) in CLASSES:
            e = dict(
                video_id=a.video.stem,
                frame_idx=idx,
                timestamp_sec=f"{idx/fps:.6f}",
                line_id=lines[selected]["id"],
                direction=direction,
                class_id=CLASSES[chr(key)],
            )
            events.append(e)
            flush()
            status = f'Recorded {e["line_id"]} {direction} class {e["class_id"]} at frame {idx}'
        if playing and time.monotonic() >= deadline:
            if idx >= end - 1 or not seek(idx + 1):
                playing = False
                status = "End of interval"
            deadline = time.monotonic() + 1 / (fps * speeds[speed])
    cap.release()
    cv2.destroyAllWindows()
    if not a.setup:
        print(f"{len(events)} events saved to {out}")


if __name__ == "__main__":
    main()
