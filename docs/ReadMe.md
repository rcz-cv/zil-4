## Zil-4 dataset
Collected and annotated by Richard Zulch

### Overview

The Zil-4 dataset comprises recorded video with selected annotations from **Zil Camera 4**, a publicly available fixed webcam with a relatively wide urban view.

**Details of the Zil-4 dataset:**

* Approximately 5.5 hours of 4K (3840 x 2160) RGB video at roughly 12 frames per second
* Recorded under a variety of time-of-day and weather conditions between November 10 and November 18, 2026
* Ground truth annotations were manually created using a combination of CVAT and custom utilities in 3 categories:
  * **Object detection:** 200 images, 4,258 raw boxes
  * **Roadway ROI:** 4K binary mask
  * **Crossing events:** 320 events at 3 selected gates from 20 minutes of video

### Example frame captures

The dataset includes a variety of lighting and weather conditions.

![morning sun](images/zil-4-20261114-1215-0956_small.jpeg)
![midday overcast](images/zil-4-20261110-1306-0000_small.jpeg)
![night](images/zil-4-20261110-1645-3000_small.jpeg)
![snow](images/zil-4-20261118-2130-0114_small.jpeg)

### Example ROI

This image shows an example ROI for tracking vehicle movement.

![Example ROI](images/zil-4-20261110-1306-0000-ROI.jpg)

### Video format - ffprobe

Video was captured directly from [https://webcam.exdesign.ru/zil-4](https://webcam.exdesign.ru/zil-4) using a token extracted from the page javascript:

```
ffmpeg -i \
    'https://stream3.exdesign.ru/hls/zil-4/index.m3u8?token=<token>' \
    -t 1800 -c copy zil-4-202611xx-tttt.mp4
```

The resulting videos all share a common format as shown by this ffprobe excerpt:

```
Input #0, mov,mp4,m4a,3gp,3g2,mj2, from 'zil-4-20261110-1306.mp4':
  Metadata:
    major_brand     : isom
    minor_version   : 512
    compatible_brands: isomiso2avc1mp41
    encoder         : Lavf62.3.100
  Duration: 00:30:00.00, start: 0.000000, bitrate: 2083 kb/s
  Stream #0:0[0x1](und):
      Video: h264 (Main) (avc1 / 0x31637661),
      yuvj420p(pc, bt709, progressive), 3840x2160
      [SAR 1:1 DAR 16:9], 2082 kb/s, 12.50 fps,
      12 tbr, 90k tbn (default)
```

### Almanac

Location: **Moscow**  
timezone: **MSK (Z+3)**

Event    | November 10 | November 18
--------:|------------:|-----------:
Sunrise  | 0754        | 0811
Sunset   | 1632        | 1618

<div style="page-break-after: always;"></div>

### Video clip inventory

Each clip has an elapsed time of 30 minutes

Time of day | Condition | Notes | Filename
-----------:|------|------|---------
0600 | pre-dawn | overcast, clear visibility, calm, <br>moderate building illumination | zil-4-20261113-0600.mp4
0745 | sunrise | overcast, clear visibility, calm, <br>decreasing building illumination | zil-4-20261114-0745.mp4
0930 | morning | overcast, initial light fog, calm | zil-4-20261111-0930.mp4
0950 | daytime fog | very light snow, fog, calm | zil-4-20261118-0950.mp4
1215 | midday sun | patches of sunlight, clear visibility, calm | zil-4-20261114-1215.mp4
1306 | midday overcast | overcast, clear visibility, calm | zil-4-20261110-1306.mp4
1600 | sunset | overcast, clear visibility, calm | zil-4-20261110-1600.mp4
1645 | twilight | overcast, clear visibility, <br>increasing illumination lighting | zil-4-20261110-1645.mp4
1930 | evening | overcast, clear visibility, <br>bright building illumination | zil-4-20261110-1930.mp4
2130 | nighttime snow | snow shower and lens artifacts, <br>bright building illumination | zil-4-20261118-2130.mp4
2320 | night | overcast, clear visibility, <br>moderate building illumination | zil-4-20261110-2320.mp4

<div style="page-break-after: always;"></div>

### Camera Map Location

Scene location: **Marka Shagala Embankment, Moscow**  
Approximate scene delineated by pink lines.

![Camera Map Location](images/zil-camera-4-map-location.png)

### Ground Truth Annotations

Ground truth annotations were manually created using a combination of CVAT and custom utilities in 3 categories:

  * **Object detection:** 200 images, 4,258 raw boxes
  * **Crossing events:** 320 events at 3 selected gates from 20 minutes of video
  * **Roadway ROI:** 4K binary mask

#### Object Detection

This annotation set comprises frames chosen by random stratified selection from videos representing the entire range of weather and lighting conditions. Selected frames were manually annotated with bounding boxes and labels using the ***CVAT*** tool.

Available data files include:

* full-resolution image files for the selected frames
* `manifest.csv` describing the frame selections within their video files
* `detection.xml` containing the actual annotations in ***CVAT*** XML format

**Procedure:**

For these annotations, 200 frames were selected at random from equal intervals of selected videos, chosen to be representative of different lighting and weather conditions. Videos were chosen according to the `gt/utilities/object_detection_sampling_plan.csv` file with the assistance of the `select_frames.py` utility.

Please see `gt/utilities/ReadMe.md` for further details.

#### Crossing Events

This annotation set counts vehicle crossings at three selected gates within the video frame.

Available data files include:

* Five CSC files listing the crossing events during a five minute interval within the video
* JSON files defining the locations of the three separate gates
* All gates are in the same location across all videos and events

**Procedure:**

For these annotations, the 20 minutes of video were examined frame-by-frame for crossing events using the `gt/utilities/select_frames.py` utility. Videos were chosen to be representative of different lighting and weather conditions.

Please see `gt/utilities/ReadMe.md` for further details.

#### Roadway ROI

The `roadway-mask.png` file is a single 4K image defining a mask for plausible vehicle locations on regular city streets. The mask is black (0)  outside of the ROI and white (255) within it. Some grey pixels exist due to antialiasing when exporting from CAD.

The mask was generated by tracing a sample frame with Bezier curves using the ***Vectorworks*** CAD package. The mask intentionally includes most pixels that can be feasibly occupied by a vehicle, instead of tracing the road surface.
