# Bollworm Guard AI MVP Roadmap

## 1. Project Goal

Bollworm Guard AI is a computer vision project designed to detect armyworm-related signs and fall armyworm larvae in corn images. The project hardware has a Logitech 1080p camera, Arduino, and spray component assembled. Physical assembly does not establish that the components operate correctly together. Live detection, alert logic, and controlled spray operation still require integration and validation.

MVP means Minimum Viable Product: the smallest version of the system that demonstrates its main purpose.

## 2. Project Status

| Phase | Description | Status |
|---|---|---|
| 1 | Development environment setup | Complete |
| 2 | Dataset preparation and validation | Complete |
| 3 | Corrected baseline training | Complete |
| 4 | Baseline test-set evaluation | Complete |
| 5 | Individual-image detection tests | Partially complete; further review needed |
| 6 | Video detection and software alerts | Implemented; reliability testing ongoing |
| 7 | Live camera detection | Pending; live-camera alerting is disabled |
| 8 | Arduino serial and timer triggering | Initial tests passed; pump integration unverified |
| 9 | End-to-end system testing | Pending |
| 10 | Final documentation and demonstration | In progress |

Update these statuses when new work is verified.

## 3. Phase 1 — Development Environment

### Tasks
- [x] Create a Python virtual environment.
- [x] Install Ultralytics YOLOv8.
- [x] Obtain pretrained YOLOv8n weights.
- [x] Set up the project folders and scripts.

### Completion criteria
The Python environment can load the YOLOv8 model successfully.

## 4. Phase 2 — Dataset Preparation

### Tasks
- [x] Preserve the original dataset.
- [x] Create the prepared dataset in `DataSet-1-detection/`.
- [x] Exclude the egg class due to insufficient examples.
- [x] Convert polygon annotations to bounding boxes where needed.
- [x] Copy prepared images into independent directories.
- [x] Validate image-to-label mapping and class IDs.

### Verified dataset

| Split | Images | Objects |
|---|---:|---:|
| Training | 1,482 | 2,173 |
| Validation | 185 | 279 |
| Testing | 183 | 274 |
| Total | 1,850 | 2,726 |

### Model classes
- Class 0: `armyworm signs`
- Class 1: `fall armyworm larva`
- Class 2: `healthy mais`

The validation script reported zero missing label files and zero unexpected class IDs.

## 5. Phase 3 — Corrected Model Training

### Configuration
- Base model: YOLOv8n
- Image size: 416 × 416
- Maximum epochs: 30
- Batch size: 4
- Device: CPU
- Random seed: 42
- Early-stopping patience: 8 epochs
- Dataset config: `DataSet-1-detection/data.yaml`

### Tasks
- [x] Complete the corrected baseline training run.
- [x] Evaluate the baseline checkpoint on the held-out test split.
- [x] Record baseline overall and per-class metrics.
- [x] Complete the separate 20-epoch hard-negative experiment.
- [ ] Complete or recover the current fine-tuning candidate run.
- [ ] Evaluate the candidate on the held-out test split and compare it with baseline metrics.

Expected best checkpoint:

`runs/bollworm-guard/yolov8n-fixed/weights/best.pt`

The previous run named `yolov8n` used incorrect label paths. Its metrics must not be treated as valid project results.

## 6. Phase 4 — Model Evaluation

### Tasks
- [x] Evaluate the corrected baseline checkpoint on the test split.
- [x] Record precision, recall, mAP@50, and mAP@50–95.
- [x] Review per-class baseline results.
- [ ] Evaluate the best fine-tuned candidate on the test split.
- [ ] Compare candidate and baseline using the same test split.
- [ ] Save candidate evaluation output and update `TEST-RESULTS.md`.

Completion requires real evaluation output, not estimated values.

## 7. Phase 5 — Individual Image Testing

### Tasks
- [ ] Test images containing larvae.
- [ ] Test armyworm-related signs.
- [ ] Test healthy corn images.
- [ ] Inspect bounding boxes and confidence scores.
- [ ] Record false positives and missed detections.
- [ ] Test images with difficult lighting and backgrounds.

## 8. Phase 6 — Software Alerts

### Tasks
- [ ] Choose a configurable confidence threshold.
- [ ] Trigger an alert when a target detection meets the rule.
- [ ] Consider consecutive-frame confirmation.
- [ ] Implement an alert cooldown.
- [ ] Record alert events.
- [ ] Test both positive and negative cases.

## 9. Phase 7 — Live Camera

### Tasks
- [ ] Connect and verify a camera.
- [ ] Read video frames using OpenCV.
- [ ] Run detection on camera frames.
- [ ] Display predicted boxes and labels.
- [ ] Measure speed and response delay.
- [ ] Handle camera errors.

## 10. Phase 8 — Arduino and Buzzer

### Tasks
- [x] Establish serial communication with the Arduino Nano.
- [x] Verify basic serial commands and responses.
- [x] Test the timer-trigger signal.
- [x] Verify the Arduino LED-only manual test command (`ALERT_TEST`).
- [x] Verify the timer-trigger signal separately during initial hardware testing; the desktop **Test Alert** button does not trigger it.
- [ ] Verify buzzer behavior in the intended alert workflow.
- [ ] Test cooldown and disconnect behavior.
- [ ] Identify and safely verify the SR-T1232 DC OUT circuit before reconnecting the pump.
- [ ] Verify pump activation during countdown and shutdown at idle or zero.

Safety: Check voltage and current requirements before wiring. Do not connect an unknown load directly to an Arduino pin. Ask a qualified teacher or electronics supervisor to review the circuit.

## 11. Phase 9 — End-to-End Testing

Test these scenarios:

- Target detected: alert occurs.
- No target detected: no target alert occurs.
- Low-confidence prediction: threshold rule is respected.
- Repeated detections: cooldown works.
- Camera disconnected: program handles the error.
- Arduino disconnected: program handles the error.
- Restart: system starts safely again.

Record the expected behavior, actual behavior, and outcome.

## 12. Phase 10 — Final Demonstration

- [ ] Update all documentation.
- [ ] Include actual evaluation metrics.
- [ ] Add example prediction images.
- [ ] Explain known limitations.
- [ ] Demonstrate each completed component.
- [ ] Include dataset attribution.
- [ ] Distinguish implemented features from planned features.

## 13. MVP Completion Criteria

The agreed MVP should demonstrate:
1. A trained model evaluated on the held-out test set.
2. Visually reviewed detection predictions.
3. Working alert logic.
4. Live camera processing if included in the MVP scope.
5. Arduino and buzzer operation if physical alerts are included.
6. Documented tests, limitations, and setup instructions.

If hardware is unavailable, describe the work as a software prototype with hardware integration pending.

## 14. Risks

| Risk | Mitigation |
|---|---|
| Incorrect labels | Validate annotations and class IDs |
| Missed pests | Review recall and difficult examples |
| False alarms | Evaluate thresholds and multi-frame rules |
| Slow CPU inference | Measure speed and consider optimizations |
| Poor field performance | Test different lighting and distances |
| Incorrect species identification | Consult an agriculture specialist |
| Hardware problems | Test components separately and verify specifications |


## Spray System Integration

**Hardware status:** The camera and spray component are assembled, but software-controlled spray activation and safe operation have not been verified. The pump must remain disconnected during software testing until its output circuit has been identified and safely tested.

**Status:** Planned — not yet implemented

### Goal

Extend Bollworm Guard AI to support a controlled spray mechanism operated by Arduino after a valid pest-related detection.

### Development phases

- [ ] **Phase 1 — Detection validation:** Verify that YOLOv8 correctly distinguishes fall armyworm larvae, armyworm-related signs, and healthy corn.
- [ ] **Phase 2 — Software spray logic:** Define target classes, confidence thresholds, repeated-detection checks, cooldown periods, and event logging.
- [ ] **Phase 3 — Arduino communication:** Send detection and spray-control commands from the computer to Arduino.
- [ ] **Phase 4 — Dry-run testing:** Test commands using LEDs or a simulated pump output before connecting liquid-handling hardware.
- [ ] **Phase 5 — Water-based spray prototype:** Test a small pump or valve using water, with a manual enable switch and emergency stop.
- [ ] **Phase 6 — Controlled targeting:** Evaluate whether the system can direct a limited spray toward the intended target without unnecessarily spraying healthy plants.
- [ ] **Phase 7 — Safety and reliability testing:** Test false detections, communication failures, repeated triggers, blocked nozzles, and emergency shutdown.
- [ ] **Phase 8 — End-to-end demonstration:** Demonstrate detection, alerting, and authorized water spraying under supervised conditions.

### Safety requirements

- Spraying must remain disabled by default until explicitly enabled.
- A detection alone must not automatically authorize pesticide application.
- Include a manual enable control, emergency stop, and bounded spray duration.
- Log detection events and spray commands.
- Begin testing with water only. Any future pesticide use requires appropriate expert guidance, approved equipment, and compliance with the product label and applicable safety requirements.

### Completion criteria

The feature is complete only after the detection logic, Arduino communication, spray control, safety interlocks, and end-to-end tests have been verified and documented.
