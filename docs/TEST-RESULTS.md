# Bollworm Guard AI Test Results

## 1. Purpose

This document records actual results from dataset validation, model training, image testing, camera testing, and Arduino integration.

Do not guess or invent performance metrics. Update the tables using the real output from each test.

## 2. Current Status

| Test | Status |
|---|---|
| Prepared dataset validation | Passed |
| Corrected baseline training | Completed |
| Hard-negative experiment training | Completed (20 epochs) |
| Baseline test-set evaluation | Completed |
| Hard-negative experiment | Completed; validation and held-out test results recorded separately |
| Fine-tuning candidate | In progress; final test evaluation pending |
| Individual-image prediction review | Partially completed |
| Video detection and software alerts | Tested; reliability testing ongoing |
| Live-camera alerting | Disabled or unverified |
| Arduino serial communication | Initial tests passed |
| Arduino timer-trigger signal | Initial tests passed |
| SR-T1232 pump output and pump operation | Unverified; do not reconnect until output circuit is identified |
| End-to-end system test | Pending |

## 3. Dataset Validation

Dataset path: `DataSet-1-detection/`

| Split | Images | Label Files | Missing Labels | Class 0 | Class 1 | Class 2 |
|---|---:|---:|---:|---:|---:|---:|
| Train | 1,482 | 1,482 | 0 | 665 | 737 | 771 |
| Validation | 185 | 185 | 0 | 65 | 83 | 131 |
| Test | 183 | 183 | 0 | 67 | 88 | 119 |
| Total | 1,850 | 1,850 | 0 | 797 | 908 | 1,021 |

### Class mapping

- Class 0: `armyworm signs`
- Class 1: `fall armyworm larva`
- Class 2: `healthy mais`

Validation outcome: zero missing label files and zero unexpected class IDs.

## 4. Training Run History

### Run A — Earlier Run

Output directory: `runs/bollworm-guard/yolov8n/`

Issue: The prepared image directories were symbolic links to the original dataset. YOLO loaded the original annotations instead of the converted three-class labels.

Outcome: Metrics from this run are invalid for final evaluation. Keep this run only as a historical debugging record.

### Run B — Corrected Run

Output directory: `runs/bollworm-guard/yolov8n-fixed/`

| Field | Result |
|---|---|
| Base model | YOLOv8n |
| Dataset config | `DataSet-1-detection/data.yaml` |
| Image size | 416 |
| Maximum epochs | 30 |
| Batch size | 4 |
| Device | CPU |
| Seed | 42 |
| Training date | Pending |
| Completed epochs | Pending |
| Training duration | Pending |
| Best checkpoint | `runs/bollworm-guard/yolov8n-fixed/weights/best.pt` |
| All three classes verified | Yes |
| Class-ID 3 warnings absent | Pending |

## 5. Held-Out Test Results

Both checkpoints were evaluated on the held-out test split using `DataSet-1-detection/data.yaml`, `split=test`, image size 416, and CPU. Each evaluation processed 183 images and 274 labeled instances. The results below are from the test split, not training-time validation.

| Metric | Overall | Armyworm Signs | Fall Armyworm Larva | Healthy Mais |
|---|---:|---:|---:|---:|
| Precision | 0.7402 | 0.6358 | 0.9004 | 0.6843 |
| Recall | 0.6415 | 0.4030 | 0.9205 | 0.6010 |
| mAP@50 | 0.7148 | 0.5279 | 0.9587 | 0.6578 |
| mAP@50–95 | 0.4623 | 0.2862 | 0.7214 | 0.3793 |

### Hard-Negative Model Test Metrics

Checkpoint: `runs/detect/runs/bollworm-guard/hardneg-exp1/weights/best.pt`

| Metric | Overall | Armyworm Signs | Fall Armyworm Larva | Healthy Mais |
|---|---:|---:|---:|---:|
| Precision | 0.751 | 0.514 | 0.981 | 0.758 |
| Recall | 0.691 | 0.473 | 0.943 | 0.658 |
| mAP@50 | 0.740 | 0.517 | 0.972 | 0.732 |
| mAP@50–95 | 0.491 | 0.289 | 0.758 | 0.426 |

### Comparison and Interpretation

| Metric | Baseline | Hard-negative | Change |
|---|---:|---:|---:|
| Precision | 0.740 | 0.751 | +0.011 |
| Recall | 0.641 | 0.691 | +0.050 |
| mAP@50 | 0.715 | 0.740 | +0.025 |
| mAP@50–95 | 0.462 | 0.491 | +0.029 |

The hard-negative model performed better overall on this test set. However, armyworm signs precision and mAP@50 were slightly lower than baseline, so this class remains a priority for improvement. Results are specific to this dataset and do not establish field reliability.

Evaluation artifacts are saved under `runs/detect/runs/bollworm-guard/test-evaluation/baseline/` and `runs/detect/runs/bollworm-guard/test-evaluation/hard-negative/`. These include confusion matrices, precision–recall curves, and prediction images.

### Metric definitions

- **Precision:** How many predicted detections were correct.
- **Recall:** How many labeled objects the model successfully found.
- **mAP@50:** A summary of detection performance at an intersection-over-union threshold of 0.50.
- **mAP@50–95:** A summary averaged across multiple overlap thresholds.

High scores do not guarantee reliable performance in real fields. Review actual predictions as well.

### Evaluation details

- Evaluation date:
- Checkpoint path:
- Dataset configuration:
- Split: `test`
- Image size:
- Batch size:
- Device:
- Output directory:
- Warnings or errors:

## Hard-Negative Experiment Validation Results

Checkpoint: `runs/detect/runs/bollworm-guard/hardneg-exp1/weights/best.pt`

| Metric | Overall | Armyworm Signs | Fall Armyworm Larva | Healthy Mais |
|---|---:|---:|---:|---:|
| Precision | 0.716 | 0.587 | 1.000 | 0.560 |
| Recall | 0.721 | 0.600 | 0.962 | 0.603 |
| mAP@50 | 0.706 | 0.531 | 0.987 | 0.599 |
| mAP@50–95 | 0.454 | 0.227 | 0.794 | 0.342 |

These are validation metrics, not held-out test-set results. Compared with the recorded baseline metrics, overall recall increased while precision and mAP decreased slightly. The hard-negative model is not a definitive overall improvement based on these results alone.

## Video Alert Simulation

| Item | Result |
|---|---|
| Model | Hard-negative checkpoint |
| Input | `data/videos/fall-armyworm-farm-test.mp4` |
| Frames processed | 4,860 |
| Simulated alerts | 10 |
| Result | Video-based software simulation completed |
| Physical hardware activated | No |

The simulation exercised software detection and alert logic only. It does not verify live-camera input, Arduino communication, buzzer operation, spray activation, or field reliability.

## 6. Individual Prediction Log

| Date | Image | Expected Class | Predicted Class | Confidence | Outcome | Notes |
|---|---|---|---|---|---|---|
| Pending | Pending | Pending | Pending | Pending | Pending | |

Suggested outcomes:
- Correct detection
- Missed object
- False positive
- Wrong class
- Bounding box inaccurate
- Needs review

## 7. Camera and Alert Testing

| Test ID | Scenario | Expected Behavior | Actual Result | Status |
|---|---|---|---|---|
| CAM-01 | Camera starts | Frames are processed | Not tested | Pending |
| CAM-02 | Camera unavailable | Clear error handling | Not tested | Pending |
| ALERT-01 | Target meets threshold | Alert event created | Simulated alerts generated during video test | Simulation tested; hardware unverified |
| ALERT-02 | Prediction below threshold | No target alert | Not tested | Pending |
| ALERT-03 | Repeated detections | Cooldown limits alerts | Not tested | Pending |
| ARD-01 | Arduino receives test signal | Timer-trigger signal responds as programmed | Timer-trigger command passed; buzzer behavior not confirmed | Partially tested |
| E2E-01 | Full detection pipeline | Detection and alert work together | Not tested | Pending |

## 8. Known Issues

| Issue | Status | Next Action |
|---|---|---|
| Earlier run used incorrect label paths | Identified | Do not use its metrics as final results |
| Hard-negative experiment | Completed (20 epochs) | Review test results and improve armyworm signs detection |
| Baseline model test evaluation | Completed | Compare separately with the hard-negative experiment |
| Real-world pest identification | Unverified | Review with an agriculture specialist |
| Camera integration | Pending; live-camera alerting unverified | Test camera input and alert workflow |
| Arduino integration | Serial communication and timer triggering initially passed; buzzer and pump remain unverified | Verify buzzer and safely establish pump-output behavior |

### Video Review Observations

During review of the farm demonstration clip, the following issues were observed qualitatively:

- Some visible larvae were missed, particularly partially occluded larvae and larvae whose color resembled green leaves.
- Small larvae and possible armyworm signs were not consistently detected.
- A close-up of an egg mass was not detected. The current target alert specifically monitors the `fall armyworm larva` class, so egg-mass detection is not established by this test.
- At approximately 2:08, a corn or leaf region was falsely classified as a larva in diagnostic predictions. Confidence was approximately 0.243 at image size 416 and 0.452 at image size 640 in the reviewed diagnostic run. These are diagnostic observations, not a formal benchmark.
- The annotated video showed detections flickering on and off. Repeated boxes or alerts do not necessarily represent distinct pests.

These observations are qualitative and should be followed by a repeatable evaluation on footage that was not used for training.

## 9. Change Log

| Date | Change |
|---|---|
| 2026-11-25 | Prepared dataset validation passed with zero missing labels and zero unexpected class IDs |
| 2026-11-25 | Fixed prepared image-directory symlinks and completed corrected baseline training |
| 2026-11-25 | Completed 20-epoch hard-negative experiment and recorded validation metrics |
| 2026-11-25 | Tested video alert simulation: 4,860 frames processed and 10 simulated alerts |
| 2026-11-25 | Evaluated baseline and hard-negative checkpoints on the held-out test split (183 images, 274 instances) |

Add a new entry whenever a significant change or test is completed.
