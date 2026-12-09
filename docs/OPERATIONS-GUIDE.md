# Bollworm Guard AI — Technical Operations Guide

This guide documents the environment, dataset, training, inference, alert simulation, evaluation, troubleshooting, and safety limitations of the Bollworm Guard AI project.

## 1. Project Overview

Bollworm Guard AI is a YOLOv8-based computer-vision prototype for detecting fall armyworm larvae and related classes in corn imagery.

Current capabilities include object detection, model training, image and video inference, and software-based alert simulation.

Initial Arduino serial communication and timer-trigger tests have passed. The desktop application's **Test Alert** button sends the LED-only `ALERT_TEST` command and does not trigger the timer output. Live-camera alerting, buzzer behavior in the intended workflow, pump operation, and full end-to-end integration remain unverified. Keep the pump physically disconnected during software testing. Do not reconnect it until the SR-T1232 DC OUT circuit has been identified and safely tested. Predictions can be wrong and must not independently trigger physical interventions.

## 2. Development Environment

Verified environment:

- Operating system: Ubuntu 24.04 under WSL2
- Python: 3.12.3
- Ultralytics: 8.4.218
- OpenCV: 5.1.0
- PyTorch: 2.15.0+cu132
- CUDA available: False
- Inference device: CPU

Activate the environment from the project root:

```bash
cd ~/projects/bollworm-guard-ai
source .venv/bin/activate
```

Verify package versions:

```bash
python src/check_yolo.py
```

## 3. Dataset Structure

The prepared dataset is stored in `DataSet-1-detection/` and contains `train/`, `valid/`, and `test/` directories. Each split contains `images/` and `labels/` directories.

Inspect the structure and configuration:

```bash
find DataSet-1-detection -maxdepth 2 -type d | sort
cat DataSet-1-detection/data.yaml
```

The class mapping is:

| ID | Class |
|---:|---|
| 0 | armyworm signs |
| 1 | fall armyworm larva |
| 2 | healthy mais |

YOLO label rows use the format `class_id x_center y_center width height`, with normalized coordinates between 0 and 1.

## 4. Dataset Preparation

The preparation script converts the source annotations to the prepared three-class detection dataset:

```bash
python src/prepare_dataset.py
```

The script refuses to overwrite a non-empty output directory. Do not delete the existing dataset without checking backups and understanding the impact.

The training set includes `farm_hardneg_128000ms.jpg`, a background-only frame extracted from the farm demonstration video. Because this frame comes from footage also used for evaluation, results on that same footage are not independent evidence of generalization.


## 5. Model Training

### 5.1 Training Configuration

Inspect the training script:

    sed -n '1,220p' src/train.py

The training configuration uses YOLOv8n, a 416-pixel image size, CPU processing, and a fixed random seed for reproducibility.

### 5.2 Baseline Model

The existing baseline model is:

    runs/bollworm-guard/yolov8n-fixed/weights/best.pt

### 5.3 Hard-Negative Experiment

The hard-negative experiment starts from the baseline weights and trains for up to 20 epochs using the prepared dataset.

Configuration:
- Model initialization: baseline best.pt
- Epochs: 20
- Image size: 416
- Batch size: 8
- Device: CPU
- Workers: 2
- Early stopping patience: 8
- Random seed: 42
- Output directory: runs/bollworm-guard/hardneg-exp1/

Expected best weights:

    runs/bollworm-guard/hardneg-exp1/weights/best.pt

Training may stop early if validation performance does not improve. Always check the actual training results and output files rather than assuming training completed successfully.

### 5.4 Monitor Training

In the terminal running training, allow the process to finish. Do not start another training process while this experiment is running.

After training, check the output files:

    ls -lh runs/bollworm-guard/hardneg-exp1/weights/

Review the training plots and results saved under:

    runs/bollworm-guard/hardneg-exp1/

### 5.5 Resume an Interrupted Fine-Tuning Run

Before resuming, confirm that no training process is already running. Do not launch a second training process against the same run directory.

Activate the project environment:

    cd ~/projects/bollworm-guard-ai
    source .venv/bin/activate

If the candidate run was interrupted and its checkpoint exists, resume through the Ultralytics Python API:

    python -c "from ultralytics import YOLO; YOLO('runs/bollworm-guard/yolov8n-finetune-candidate/weights/last.pt').train(resume=True)"

This requests resumption from the checkpoint's saved training state and configuration. If the command reports an error, stop and inspect the error rather than starting a new training run or overwriting the checkpoint.

Check recorded progress in a second terminal:

    tail -n 5 runs/bollworm-guard/yolov8n-finetune-candidate/results.csv

A new row indicates that an epoch result has been recorded. The CSV alone does not prove that training is currently active; check the process list as well. Once training finishes, evaluate the candidate on the held-out test split and compare it with the baseline before choosing a model.

## 6. Model Evaluation

### 6.1 Evaluate the Trained Model

Use the Ultralytics validation API to evaluate the trained weights on the configured validation split. Run this only after training has finished.

    python -c "from ultralytics import YOLO; model=YOLO('runs/bollworm-guard/hardneg-exp1/weights/best.pt'); model.val(data='DataSet-1-detection/data.yaml', split='val', imgsz=416, device='cpu')"

The evaluation reports precision, recall, mAP50, and mAP50-95. Compare these metrics with the baseline results, using the same dataset split and image size.

### 6.2 Understand the Metrics

- Precision measures how many predicted detections are correct.
- Recall measures how many annotated objects are detected.
- mAP50 measures detection accuracy at an intersection-over-union threshold of 0.50.
- mAP50-95 averages performance across multiple intersection-over-union thresholds.

Higher values are generally better, but no single metric proves that the system is reliable in real corn fields.

### 6.3 Avoid Data Leakage

The hard-negative image was extracted from the farm demonstration video. If that video is used to check performance after training on the extracted frame, the evaluation is not independent.

Use separate videos or independently collected images for a stronger field-performance assessment.

## 7. Run the Alert Simulation

The project has video-based detection and software alert handling. The desktop application can send a timer-trigger command to the Arduino Nano, and the initial serial and timer-trigger tests passed. Live-camera alerting is currently disabled or unverified. Buzzer behavior in the intended workflow and pump activation have not been fully validated.

Example command:

    python src/alert_system.py --source data/videos/fall-armyworm-farm-test.mp4 --confidence 0.50 --frames 3 --cooldown 2 --rearm-frames 5

Parameters:
- --source selects the input video or camera.
- --confidence sets the minimum detection confidence.
- --frames specifies how many consecutive frames must detect a target before an alert.
- --cooldown sets the minimum time between alerts.
- --rearm-frames specifies how many frames without a target are needed before the alert can trigger again.

The current source code must be checked to confirm that every command-line option is actually passed to the alert monitor.

### 7.1 Output Location

Annotated simulation videos and related output files are saved under:

    runs/bollworm-guard/alert-simulation/

Check the directory contents:

    find runs/bollworm-guard/alert-simulation -maxdepth 2 -type f

Output files may be large. Check available disk space before running additional full-length videos.

## 8. Review Detection Errors

### 8.1 False Positives

A false positive occurs when the model detects a target where no target is present. Green corn leaves and other plant structures can resemble larvae to the model.

### 8.2 False Negatives

A false negative occurs when a real target is present but the model does not detect it. Small larvae, partially hidden larvae, poor lighting, and objects that resemble the background can contribute to missed detections.

### 8.3 Review Frames

Review the original video alongside the annotated output. Record:
- Video timestamp
- Expected target and its location
- Predicted class and confidence
- Whether the prediction is correct
- Possible reason for a miss or false detection

Do not count repeated boxes on the same object as separate real-world pests.

## 9. Troubleshooting

### 9.1 Activate the Virtual Environment

    cd ~/projects/bollworm-guard-ai
    source .venv/bin/activate

### 9.2 Check the Model File

    ls -lh runs/bollworm-guard/yolov8n-fixed/weights/best.pt

If a model file is missing, check the relevant training output directory before changing any configuration.

### 9.3 Check Dataset Configuration

    cat DataSet-1-detection/data.yaml

Confirm that the configured training, validation, and test paths exist and that the class names match the intended class IDs.

### 9.4 Check Disk Space

    df -h .

Remove generated outputs only after confirming that they are no longer needed. Preserve trained weights, evaluation results, source data, and important review frames.

### 9.5 Inspect Available GPU Support

This project currently uses CPU inference and training. Check the PyTorch environment with:

    python -c "import torch; print('PyTorch:', torch.__version__); print('CUDA available:', torch.cuda.is_available())"

A CUDA result of False means PyTorch cannot currently use CUDA in this environment.

## 10. Reproducibility and Safety

- Record the model weights, dataset version, confidence threshold, and command used for each experiment.
- Keep baseline weights separate from experimental weights.
- Do not overwrite the baseline model when evaluating a new experiment.
- Use independently collected footage for final evaluation whenever possible.
- Treat detection results as decision-support information, not a guarantee that all pests have been found.
- The current system is a software simulation. Do not connect or activate spray hardware without appropriate electrical, mechanical, and chemical safety controls.
- Preserve dataset attribution and comply with the dataset's CC BY 4.0 license.

## 11. Current Project Limitations

- Small or partially occluded larvae may be missed.
- Plant structures may generate false-positive detections.
- The dataset metrics may not reflect performance under real farm conditions.
- Video alert tests do not establish reliable live-camera performance.
- Arduino serial communication and timer triggering have passed initial tests; this does not prove that the buzzer or pump works as intended.
- The SR-T1232 DC OUT circuit type and pump operation remain unverified. Do not reconnect the pump until the output circuit is identified and safely tested.
- Full end-to-end operation has not yet been validated.

## 12. Suggested Next Steps

1. Complete or recover the fine-tuning candidate run.
2. Evaluate the candidate on the held-out test split and compare it with the baseline.
3. Review false positives, missed detections, cooldown, and rearming behavior.
4. Verify live-camera detection and alerting.
5. Identify and safely test the SR-T1232 output circuit before reconnecting the pump.
6. Record verified results and limitations in docs/TEST-RESULTS.md.
