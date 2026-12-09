# Bollworm Guard AI — Beginner-Friendly Project Guide

**Project title:** Real-Time Bollworm Detection and Alert System Using YOLOv8 and Arduino

This guide is for middle-school students, teachers, and anyone learning how computers can recognize objects in images. It explains the project in everyday language while keeping the technical details needed to build and test it.

---

## 1. What is Bollworm Guard AI?

Bollworm Guard AI is a prototype that uses a computer to look at pictures of corn plants and identify objects that match examples it learned during training. The dataset includes labels for armyworm-related signs, fall armyworm larvae, and healthy corn.

The assembled hardware includes a Logitech 1080p camera, Arduino, and spray component. The target workflow is for the camera to supply frames to the YOLOv8 model, the software to verify a pest-related detection, and the Arduino to control the alert and authorized spray mechanism. Live operation and hardware control still require verification.

Think of it as a small research project that combines:
- **Artificial intelligence (AI):** software that learns patterns from examples.
- **Computer vision:** methods that help computers work with images and video.
- **Object detection:** finding an object and estimating where it is in an image.
- **Electronics:** using a small controller and buzzer to create a physical alert.

The project is a working prototype, not a completed MVP. Corrected baseline training and held-out test evaluation are complete, and the separate hard-negative experiment has been recorded. Fine-tuning from the baseline is a separate run and still requires completion and test-set evaluation. Video-based detection and software alerts have been tested. Arduino serial communication and timer triggering have passed initial tests, but live-camera alerting, verified pump operation, and full end-to-end testing remain outstanding.

## 2. What problem is the project exploring?

Fall armyworms can damage corn plants. A person may inspect crops and look for signs of pests, but checking many plants can take time.

This project explores whether an image-detection model can help flag images that may contain target signs or larvae. It is intended as a learning prototype, not as a replacement for a farmer's judgment or expert pest identification.

A model can make mistakes. For example, it might miss a small larva or mistake a mark on a leaf for a target. That is why testing and careful human review are important.

## 3. What does “bollworm” mean here?

“Bollworm” may be a local or informal name. The prepared dataset uses the class names `armyworm signs`, `fall armyworm larva`, and `healthy mais`.

Those labels describe what the dataset calls the objects. They do not prove that every object in an image is a particular pest species. Before using the project for real crop decisions, confirm the intended pest and example images with a knowledgeable agriculture teacher, extension worker, or entomologist.

## 4. A simple picture of how the system works

The intended flow is:

**Logitech 1080p camera → YOLOv8 detection → confirmation and safety rules → Arduino → alert and controlled spray component**

Here is what each step means:

1. **Image or camera:** The system receives a picture. In the first tests, this can be a saved image. Later, a camera can provide a stream of images.
2. **YOLOv8 model:** The model looks for visual patterns it learned from labeled examples.
3. **Predictions:** The model may return a class name, a rectangular box around an object, and a confidence score.
4. **Alert rules:** The program checks whether the prediction meets a chosen rule, such as a minimum confidence score.
5. **Software alert:** The program records or displays that an alert condition was met.
6. **Arduino:** In the hardware phase, the computer sends a signal to the board.
7. **Buzzer:** The Arduino controls the buzzer according to the code and circuit design.

Dataset preparation, model training, image/video inference, and software alert simulation have been implemented and tested to the extent described here. Initial Arduino serial communication and timer-trigger tests have also passed. The desktop Test Alert button performs an LED-only test and does not trigger the timer output. Live-camera alerting, buzzer behavior in the intended workflow, pump operation, and full end-to-end hardware integration remain unverified. Detection results are not sufficiently reliable to justify unattended physical intervention.

## 5. Important AI words in simple language

### Artificial intelligence (AI)
A broad name for computer systems that perform tasks that can seem to require human-like abilities, such as recognizing patterns.

### Machine learning
A way to build some AI systems by showing them examples rather than writing a separate rule for every possible image.

### Dataset
A collection of examples used to teach and check the model. In this project, the examples are images with labels showing the objects of interest.

### Label or annotation
Information attached to an image to tell the model what an object is and where it is located.

### Class
A category the model can predict. This model has three prepared classes: `armyworm signs`, `fall armyworm larva`, and `healthy mais`.

### Bounding box
A rectangle drawn around an object. The model predicts the rectangle's position and size.

### Confidence score
A number produced by the model to express how strongly it supports a prediction. It is not a guarantee that the prediction is correct. A high score can still be wrong.

### Training
The process of adjusting the model using labeled training examples so that it learns patterns.

### Epoch
One pass through the training dataset. An epoch is not the same as a minute or a fixed amount of time. Some epochs take longer than others.

### Batch size
The number of training images processed together in one training step. This project currently uses a batch size of 4.

### Validation set
A separate group of images used during development to monitor training and compare model behavior.

### Test set
A held-out group of images used for a final performance check. It should not be used repeatedly to tune the model, because doing so can make the evaluation less independent.

### Precision
A way to measure how often the model's predictions are correct. Low precision can mean too many false alarms.

### Recall
A way to measure how many labeled target objects the model finds. Low recall means it misses more objects.

### mAP
Short for *mean Average Precision*. It summarizes object-detection performance across classes and evaluation rules. It is useful, but it should be considered together with visual inspection and per-class results.

### False positive
The model reports an object that is not actually the target.

### False negative
The model fails to detect an object that is present.

### Inference
Using a trained model to make predictions on a new image or video frame.

### Real-time
A system that processes new input quickly enough for its intended task. “Real-time” must be demonstrated by measuring speed and delay; it should not be assumed just because a camera is connected.

### Microcontroller
A small computer on a board designed to control electronics. An Arduino board is one example.

### Serial communication
A way for two devices, such as a computer and an Arduino connected by USB, to send messages back and forth.

### MVP
Minimum viable product: the smallest version that demonstrates the main idea with enough testing to be useful for a first demonstration.

## 6. The dataset used in this project

The dataset came from Roboflow Universe:

https://universe.roboflow.com/dataanalytics-iroal/dataset-dbdo0

The source identifies the dataset license as **CC BY 4.0**. If you share the project, give the required attribution to the original dataset creator and keep the source link and license information. Check the dataset page for the current author and attribution details.

### Why are there three sets of images?

The images are divided so the model can be trained and checked fairly:

| Set | Images | Simple explanation |
|---|---:|---|
| Training | 1,482 | Examples the model learns from |
| Validation | 185 | Examples used to monitor learning during development |
| Test | 183 | Separate examples used to measure final performance |
| **Total** | **1,850** | |

Imagine studying for a school exam:
- Training images are like the examples you practice with.
- Validation images are like practice quizzes that help you decide what to study next.
- Test images are like the final exam that checks what you learned.

For the test to be meaningful, the model should not be trained on the test images.

### What are the classes?

| ID | Name | Meaning in this dataset |
|---:|---|---|
| 0 | armyworm signs | Image annotations labeled as armyworm-related signs |
| 1 | fall armyworm larva | Image annotations labeled as fall armyworm larvae |
| 2 | healthy mais | Image annotations labeled as healthy corn |

The prepared dataset contains 2,726 labeled objects across the three sets:
- Training: 2,173 objects
- Validation: 279 objects
- Testing: 274 objects

These numbers count annotations, not images. One image can contain more than one labeled object.

The egg class was not included in this model because there were only a few egg annotations. A model cannot learn a class reliably from only a handful of examples.

### Why were some labels converted?

Object-detection models commonly use rectangular bounding boxes. Some source annotations were polygons, which trace an object's outline. The preparation script converted those polygons into boxes so the prepared labels use the expected format.

### What was the dataset-path problem?

At first, the prepared image folders pointed to the original image folders through symbolic links. The detection tool used the image paths to locate labels, so it read the original annotations instead of the converted labels.

The prepared images were then copied into their own real folders. A validation script checked each split and reported:
- 1,482 training images and 1,482 label files
- 185 validation images and 185 label files
- 183 test images and 183 label files
- Zero missing label files
- Zero unexpected class IDs

That check confirmed the file mapping and class-ID structure. It does not guarantee that every original annotation is biologically correct or that the model will perform well.

## 7. What is YOLOv8?

YOLO stands for “You Only Look Once.” YOLO models are designed to detect objects in images efficiently. This project uses YOLOv8n, where `n` means “nano,” a relatively small model variant.

A pretrained model has already learned general visual patterns from an earlier training process. The project starts from those weights and trains the model further on the prepared corn and armyworm-related dataset. This is called **transfer learning**.

Using a smaller model is useful for experimentation on a computer without a dedicated GPU. It may be faster, but speed and accuracy still need to be measured on the actual machine.

## 8. Current training settings

The corrected training run uses:

| Setting | Value | What it means |
|---|---|---|
| Base model | YOLOv8n | A small object-detection model |
| Image size | 416 × 416 | Images are resized for model processing |
| Planned maximum epochs | 30 | The training process may pass through the data up to 30 times |
| Batch size | 4 | Four images are processed together in each batch |
| Device | CPU | Training is done by the computer's processor |
| Seed | 42 | Helps make some random choices more repeatable |
| Early-stopping patience | 8 | Training may stop early if the monitored result does not improve for the configured number of epochs |
| Dataset config | `DataSet-1-detection/data.yaml` | Tells YOLO where the data and class names are |

Training can take a long time on a CPU. It is normal for epochs to take different amounts of time. The final model should be chosen and evaluated using the actual run output, not just the number of epochs completed.

### Why was the earlier run rejected?

The earlier run used the wrong label paths and produced warnings about a class ID outside the configured range. Because the model was not evaluated against the intended annotations, its metrics cannot be used as valid results for this project.

The corrected run is saved separately as `yolov8n-fixed` so the earlier run is not overwritten. The corrected run must still finish and be evaluated.

## 9. How will we know if the model works?

We will check both numbers and actual pictures.

### First: numerical evaluation

After corrected training, the best checkpoint should be evaluated on the test split. We will record:
- Precision
- Recall
- mAP@50
- mAP@50–95
- Results for each of the three classes

These metrics describe different aspects of performance. For example, a model might find most larvae but also produce many false alarms. Looking only at one number can hide that problem.

### Second: visual review

We will run the model on individual images and inspect:
- Did it find the object?
- Did it draw the box in the right place?
- Did it choose the expected class?
- Was its confidence score reasonable?
- Did it mistake a leaf mark, shadow, or another object for a target?
- Did it miss a small or partly hidden object?

Examples of correct and incorrect predictions should be recorded in `TEST-RESULTS.md`.

### Third: realistic testing

A dataset score does not guarantee good performance in a field. Later tests should include different lighting, backgrounds, camera distances, and plant conditions. If possible, a knowledgeable agriculture specialist should help confirm the identity of the target pest and review difficult examples.

## 10. How will the alert work?

The software alert will be implemented only after the model's predictions have been examined.

A possible first version is:

1. The model predicts a target class.
2. The program checks whether the confidence score reaches a configurable threshold.
3. The program may require the target to appear in multiple consecutive frames.
4. If the rule is satisfied, the program creates one alert event.
5. A cooldown prevents the same continuing detection from activating the buzzer repeatedly.
6. The program records the alert so it can be reviewed later.

A confidence threshold is a setting, not a guarantee of correctness. The best threshold should be chosen after reviewing test results and false alarms.

## 11. How will Arduino fit in?

An Arduino is a small programmable board used to control electronic components. A buzzer can make a sound when the board receives the right command.

The planned connection is:

**Python detection program → message sent over USB/serial → Arduino program → buzzer**

Before combining everything, each part should be tested on its own:
1. Test the buzzer and Arduino with a simple known signal.
2. Test that Python can send a message to the board.
3. Test that the Arduino responds correctly.
4. Connect the message to the model's alert event.
5. Test repeated detections, disconnects, and restarts.

The exact wiring depends on the board and buzzer. Check voltage and current requirements and use suitable driver components when necessary. Have a teacher or experienced electronics supervisor review the circuit.

## 12. Project folders explained

```text
bollworm-guard-ai/
├── DataSet-1/                 # Original dataset; keep unchanged
├── DataSet-1-detection/       # Prepared dataset and labels
├── src/
│   ├── prepare_dataset.py     # Prepares annotations and dataset
│   └── train.py               # Training script
├── runs/
│   └── bullguard/             # Training and evaluation outputs
├── yolov8n.pt                 # Starting pretrained weights
├── README.md                  # Short project introduction
└── docs/
    ├── README.md              # Documentation index
    ├── DOCUMENTATION.md       # This beginner-friendly guide
    ├── MVP-ROADMAP.md         # Development stages and checklists
    └── TEST-RESULTS.md        # Measured results and test logs
```

Some files or output folders may appear only after the relevant step has been run. The trained checkpoint is expected under `runs/bollworm-guard/yolov8n-fixed/weights/` after the corrected run completes.

## 13. How to contribute safely

- Do not change the original dataset when preparing a new version.
- Keep dataset labels and class IDs consistent with `data.yaml`.
- Run the validation script after changing prepared images or labels.
- Do not use test results from the invalid earlier run.
- Record exact settings when training or evaluating a model.
- Do not put passwords, API keys, or private information in code or documentation.
- Keep the dataset attribution with any public presentation or release.
- Describe features as planned until they have been tested.
- Ask for help if a hardware circuit or voltage rating is unclear.

## 14. Glossary

| Word | Plain-language meaning |
|---|---|
| AI | Computer systems that perform tasks such as pattern recognition |
| Annotation | A label showing what an image contains and where |
| Arduino | A small programmable electronics board |
| Batch | A group of images processed together during training |
| Bounding box | A rectangle around a detected object |
| Class | A category the model can predict |
| Confidence | The model's score for a prediction |
| Dataset | A collection of examples used to train or test a model |
| Epoch | One pass through the training examples |
| False negative | A target object that the model misses |
| False positive | A detection that should not have been made |
| Inference | Using a trained model to make a prediction |
| mAP | A summary measure for object-detection performance |
| Model | A learned system that makes predictions from input |
| MVP | The smallest version that demonstrates the main idea |
| Precision | How many predictions are correct |
| Recall | How many labeled objects are found |
| Serial communication | A way for two devices to exchange messages |
| Transfer learning | Starting from an already-trained model and adapting it |
| Validation | Checking model behavior during development |
| Test set | Held-out examples used for final evaluation |
| YOLO | A family of object-detection models |

## 15. What should happen next?

The next actions, in order, are:

1. Finish the corrected YOLOv8 training run.
2. Confirm that the validation output includes all three classes and no class-ID 3 warnings.
3. Evaluate the best checkpoint on the test split.
4. Record the real metrics in `TEST-RESULTS.md`.
5. Inspect individual predictions and record mistakes.
6. Implement and test software alert rules.
7. Add live camera processing.
8. Integrate the Arduino and buzzer when the hardware is available.
9. Test the complete system and update all documentation.

The goal is not just to make the program produce a detection. The goal is to understand what it detects, measure how well it works, recognize its limits, and demonstrate each part safely and honestly.

## MVP Feature: Controlled Spray Assistance

The assembled Bollworm Guard AI hardware includes a Logitech 1080p camera, an Arduino board, and a spray component. The MVP goal is to connect verified pest detections to controlled spray commands while retaining visual and audible alerts and appropriate safety controls. Hardware assembly is complete; software integration and operational testing remain.

The planned system has three main outputs:
- **Visual detection:** Display the predicted object and its location in the camera image.
- **Audible alert:** Activate a buzzer when the configured detection conditions are met.
- **Controlled spray:** Operate a small pump or valve when spraying has been explicitly enabled and all safety checks pass.

### Spray integration and validation

Begin with a software dry run that logs proposed spray commands without activating the mechanism. Next, verify communication between the software and Arduino. Test the assembled spray component using water only, under controlled and supervised conditions.

Before enabling physical spraying, verify manual enable/disable, an emergency stop, bounded spray duration, detection confirmation, cooldown, and event logging. Do not use pesticides until the system has undergone appropriate safety and reliability review.

The software must distinguish pest-related detections from healthy corn and must not treat every detected object as a reason to spray. Because image predictions can be wrong, human verification is required before any pesticide application.

**Current status:** The camera and spray hardware are assembled. Arduino communication, software-controlled spray activation, safety interlocks, and end-to-end spraying have not yet been verified. Keep spraying disabled until those checks pass.
