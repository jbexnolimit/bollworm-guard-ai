# Bollworm Guard AI

**YOLOv8-based fall armyworm detection and alert prototype**

Bollworm Guard AI is an experimental computer-vision project that detects objects associated with corn pest monitoring. It uses a custom-trained YOLOv8 model and a PySide6 desktop interface to display detections and exercise software alert logic.

The prepared dataset has three classes: `armyworm signs`, `fall armyworm larva`, and `healthy mais`. The current alert workflow targets the `fall armyworm larva` class.

> **Project status:** Research prototype. Model evaluation and video-based alert simulation have been completed for selected experiments. Reliable field performance, live-camera operation, and end-to-end hardware operation have not been established.

## Features

- Desktop monitoring interface built with Python and PySide6.
- YOLOv8 object detection with bounding boxes and confidence scores.
- Selectable model checkpoints stored in `models/`.
- Video-file input and a camera-selection option.
- Configurable detection and alert behavior.
- Software alert simulation and preliminary Arduino timer-trigger integration.

Feature availability does not imply that every camera or hardware configuration has been validated.

## Technology stack

- Python 3.12
- Ultralytics YOLOv8
- PyTorch
- OpenCV
- PySide6 / Qt
- PySerial for serial communication with Arduino
- Ubuntu on WSL2 for development and CPU-based experiments

## Model evaluation

The recorded held-out test evaluation used 183 images containing 274 labeled instances. The baseline and hard-negative experiment were evaluated on the prepared test split.

| Metric | Baseline | Hard-negative experiment |
|---|---:|---:|
| Precision | 0.7402 | 0.751 |
| Recall | 0.6415 | 0.691 |
| mAP@50 | 0.7148 | 0.740 |
| mAP@50–95 | 0.4623 | 0.491 |

The hard-negative experiment scored higher on these overall metrics. Results varied by class, however.

For `armyworm signs`, the baseline recorded precision 0.6358 and mAP@50 0.5279, while the hard-negative experiment recorded precision 0.514 and mAP@50 0.517. This class remains an area for improvement.

These results apply to the evaluated dataset and checkpoints. They do not establish performance under real farm conditions, definitive pest-species identification, or suitability for autonomous spraying.

See [Test Results](docs/TEST-RESULTS.md) for class-level metrics, validation results, video observations, and known issues.

## Dataset and attribution

The project used a dataset from [Roboflow Universe — DataAnalytics-Iroal](https://universe.roboflow.com/dataanalytics-iroal/dataset-dbdo0).

The source dataset metadata identifies it as licensed under **Creative Commons Attribution 4.0 International (CC BY 4.0)**. Source: [Roboflow Universe — DataAnalytics-Iroal](https://universe.roboflow.com/dataanalytics-iroal/dataset-dbdo0). Preserve the required attribution and license information for material covered by that license. The provenance and redistribution terms of the prepared datasets and derived assets must be checked separately.

The prepared detection dataset contains 1,850 images:

| Split | Images |
|---|---:|
| Training | 1,482 |
| Validation | 185 |
| Test | 183 |
| **Total** | **1,850** |

Polygon annotations were converted to bounding boxes where necessary. The original egg class was excluded from the prepared dataset because it had very few annotations.

Prepared datasets and generated training outputs are excluded from this repository by .gitignore. Obtain datasets separately and verify their provenance and redistribution permissions before use.

## Getting started

### Requirements

- Python 3.12 recommended for the current development environment.
- A compatible desktop environment for the PySide6 interface.
- A compatible, separately obtained model checkpoint; model weights are not included in this repository.
- Optional: a local demonstration video or a supported camera.

### Install dependencies

From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

To install the optional dependency for downloading the dataset from Roboflow, run:

```bash
python -m pip install -r requirements-dataset.txt
```

Dataset access and reuse remain subject to the source dataset's current terms.

### Run the desktop application

```bash
source .venv/bin/activate
python src/desktop_app.py
```

The application looks for a default video at:

`data/videos/fall-armyworm-farm-test.mp4`

The video is not included in the Git repository. If it is unavailable, the app starts without a selected source; select a local video or choose a camera through the interface.

Camera access can require additional configuration, particularly in WSL2. Camera selection in the interface does not guarantee that a camera is accessible.

## Model files

The desktop application is configured with these checkpoint filenames:

- `models/baseline.pt`
- `models/hardneg-exp1.pt`
- `models/hardneg-curated-v1.pt`
- `models/hardneg-curated-v2.pt`
- `models/finetuned-candidate.pt`

**Model weights are not distributed in this repository.** Obtain or train a checkpoint only when you have the applicable rights, then place the required files in the local `models/` directory. The desktop application reports an error when a selected checkpoint is missing. The alert-simulation CLI accepts a checkpoint path through `--model`.

The checkpoints represent different experiments; the presence of a checkpoint does not mean it performs best for every class or scenario. Consult the test results and review model behavior before selecting a checkpoint. Dataset-specific metrics do not establish field reliability.

## Project documentation

- [Detailed Project Documentation](docs/DOCUMENTATION.md)
- [Technical Operations Guide](docs/OPERATIONS-GUIDE.md)
- [Test Results and Known Issues](docs/TEST-RESULTS.md)
- [MVP Roadmap](docs/MVP-ROADMAP.md)
- [Documentation Index](docs/README.md)

## Hardware safety and limitations

This project is experimental and is not validated for autonomous crop treatment.

- Video alert simulation is software-only and does not demonstrate physical hardware activation.
- Initial Arduino serial communication and timer-trigger tests were reported as successful; buzzer behavior and pump output remain unverified.
- Live-camera alerting and full end-to-end operation remain unverified.
- Small, occluded, or visually similar objects may be missed or falsely detected.
- Alert thresholds and cooldown settings have not been validated for field use.

**Keep the pump physically disconnected during software testing.** Do not reconnect or operate it until the output circuit has been positively identified and the system has been tested under controlled, safe conditions.

Do not use model detections alone as the basis for pesticide application or other safety-critical decisions.

## Repository scope

The repository contains application source code, selected documentation, and dependency information.

Datasets, model checkpoints, generated training runs, local virtual environments, backups, and demonstration videos are excluded from version control. The source-code license has not yet been selected; no license for the application code should be inferred from the dataset license.
