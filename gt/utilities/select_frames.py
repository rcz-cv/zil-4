#!/usr/bin/env python3
"""
select_frames.py

Interactive frame selection for CVAT image annotation

The purpose of this utility is to extract statistically-diverse set of frames
for object detection annotation. This operates from the specified plan CSV file
that defines the videos and N number of frames to extract. See the example csv.
This divides videos into N segments and proposes a random frame in each interval
as the one to annotate.

This is interactive to allow the operator to select an alternate frame to avoid
any transient bad samples that might appear in the video. The intent is to avoid
operator bias, while omitting outliers that might overly influence GT.

The output is a set of extracted, full-resolution frames from the video and a
CSV manifest file that describes the frames.

Instructions:

[0] Install opencv-python

[1] Start frame selection

    python select_frames.py \
        --videos ../zil-dataset/videos/ \
        --plan object_detection_sampling_plan.csv

[2] Select a frame in each interval. The frame shown is the proposed one.
    Press [space] to accept it or navigate to another frame.

[3] Quit. Your work is auto-saved

Navigation functions:
    [space]     -- accept the current frame
    [a] [d]     -- next frame earlier/later
    [j] [l]     -- skip one second earlier/later
    [u] [o]     -- skip five seconds earlier/later
    [r]         -- repeat random frame selection in current interval
    [q]         -- quit (results are auto-saved)

As a safeguard to prevent mixing inconsistent data, this stores a SHA hash of
the plan file along with the random seed in the source code. This must match in
order to restart the program on the same output directory.

"""

import argparse
import csv
import hashlib
import random
from pathlib import Path
import cv2


def seconds(s):
    result = 0.0
    for part in s.split(":"):
        result = result * 60 + float(part)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--plan", type=Path, default=Path("object_detection_sampling_plan.csv")
    )
    p.add_argument("--videos", type=Path, required=True)
    p.add_argument("--out", type=Path, default=Path("detection_ground_truth"))
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--width", type=int, default=1400)
    args = p.parse_args()
    with args.plan.open(newline="", encoding="utf-8-sig") as f:
        plan = list(csv.DictReader(f))
    args.out.mkdir(parents=True, exist_ok=True)
    images = args.out / "images"
    images.mkdir(exist_ok=True)
    manifest = args.out / "manifest.csv"
    signature = hashlib.sha256(
        args.plan.read_bytes() + str(args.seed).encode()
    ).hexdigest()
    config = args.out / "plan.sha256"
    if config.exists() and config.read_text().strip() != signature:
        p.error("Plan or seed changed. Use a new output directory.")
    if manifest.exists() and not config.exists():
        p.error("Existing manifest has no plan signature; use a new output directory.")
    config.write_text(signature + "\n")
    fields = [
        "sample_id",
        "image",
        "filename",
        "condition",
        "adverse_weather",
        "frame_idx",
        "timestamp_sec",
        "fps",
        "segment_start_sec",
        "segment_end_sec",
        "initial_frame_idx",
        "inclusion_reason",
    ]
    done = {}
    if manifest.exists():
        with manifest.open(newline="", encoding="utf-8") as f:
            done = {r["sample_id"]: r for r in csv.DictReader(f)}
        for r in done.values():
            if not (images / r["image"]).is_file():
                p.error(f"Missing accepted image: {r['image']}")
    total = sum(int(r["target_frames"]) for r in plan)
    for r in plan:
        if not (args.videos / r["filename"]).is_file():
            p.error(f"Missing video: {args.videos / r['filename']}")
    if len(done) == total:
        print(f"All {total} samples already accepted.")
        return
    window = "Ground truth frame selection"
    cv2.namedWindow(window, cv2.WINDOW_AUTOSIZE)
    cap = None
    try:
        with manifest.open("a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            if f.tell() == 0:
                writer.writeheader()
                f.flush()
            for ri, row in enumerate(plan):
                n = int(row["target_frames"])
                if all(f"{ri+1:02d}-{i+1:03d}" in done for i in range(n)):
                    continue
                if cap is not None:
                    cap.release()
                cap = cv2.VideoCapture(str(args.videos / row["filename"]))
                fps = cap.get(cv2.CAP_PROP_FPS)
                count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
                if not cap.isOpened() or fps <= 0 or count <= 0:
                    raise RuntimeError(f"Cannot read {row['filename']}")
                start = max(0, round(seconds(row["start_offset"]) * fps))
                end = min(count, round(seconds(row["end_offset"]) * fps))
                if end - start < n:
                    raise RuntimeError("Sampling interval too short")
                for i in range(n):
                    sid = f"{ri+1:02d}-{i+1:03d}"
                    if sid in done:
                        continue
                    lo = start + (end - start) * i // n
                    hi = start + (end - start) * (i + 1) // n - 1
                    rng = random.Random(f"{args.seed}:{sid}")
                    initial = idx = rng.randint(lo, hi)
                    while True:
                        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
                        ok, frame = cap.read()
                        if not ok:
                            raise RuntimeError(f"Cannot decode frame {idx}")
                        actual = int(round(cap.get(cv2.CAP_PROP_POS_FRAMES))) - 1
                        if actual != idx:
                            raise RuntimeError(
                                f"Seek mismatch: requested {idx}, got {actual}"
                            )
                        h, w = frame.shape[:2]
                        scale = min(1, args.width / w)
                        preview = cv2.resize(
                            frame,
                            (round(w * scale), round(h * scale)),
                            interpolation=cv2.INTER_AREA,
                        )
                        preview = cv2.copyMakeBorder(
                            preview,
                            88,
                            0,
                            0,
                            0,
                            cv2.BORDER_CONSTANT,
                            value=(25, 25, 25),
                        )
                        lines = [
                            f'{len(done)+1}/{total} | {row["condition"]} | {i+1}/{n}',
                            f'{row["filename"]} | {idx/fps:.2f}s | frame {idx} | segment {lo/fps:.1f}-{(hi+1)/fps:.1f}s',
                            "SPACE accept | a/d frame | j/l 1s | u/o 5s | r resample | q quit",
                        ]
                        for k, line in enumerate(lines):
                            cv2.putText(
                                preview,
                                line,
                                (12, 23 + 27 * k),
                                cv2.FONT_HERSHEY_SIMPLEX,
                                0.55,
                                (240, 240, 240),
                                1,
                                cv2.LINE_AA,
                            )
                        cv2.imshow(window, preview)
                        key = cv2.waitKey(0) & 0xFF
                        if (
                            key == ord("q")
                            or cv2.getWindowProperty(window, cv2.WND_PROP_VISIBLE) < 1
                        ):
                            return
                        if key == 32:
                            name = f'{sid}_{Path(row["filename"]).stem}_f{idx:06d}.png'
                            if not cv2.imwrite(str(images / name), frame):
                                raise RuntimeError("Image write failed")
                            record = dict(
                                sample_id=sid,
                                image=name,
                                filename=row["filename"],
                                condition=row["condition"],
                                adverse_weather=row["adverse_weather"],
                                frame_idx=idx,
                                timestamp_sec=f"{idx/fps:.6f}",
                                fps=f"{fps:.9g}",
                                segment_start_sec=f"{lo/fps:.6f}",
                                segment_end_sec=f"{(hi+1)/fps:.6f}",
                                initial_frame_idx=initial,
                                inclusion_reason=row["inclusion_reason"],
                            )
                            writer.writerow(record)
                            f.flush()
                            done[sid] = record
                            print(f"Accepted {len(done)}/{total}: {name}", flush=True)
                            break
                        if key == ord("r"):
                            idx = rng.randint(lo, hi)
                        else:
                            delta = {
                                ord("a"): -1,
                                ord("d"): 1,
                                ord("j"): -round(fps),
                                ord("l"): round(fps),
                                ord("u"): -round(5 * fps),
                                ord("o"): round(5 * fps),
                            }.get(key, 0)
                            idx = max(lo, min(hi, idx + delta))
    finally:
        if cap is not None:
            cap.release()
        cv2.destroyAllWindows()
        print(f"Accepted {len(done)}/{total}. Manifest: {manifest}")


if __name__ == "__main__":
    main()
