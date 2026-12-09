import os
import signal
import sys
import time
from queue import Empty, Queue
from datetime import datetime
from pathlib import Path

import cv2
import serial
from serial.tools import list_ports
from ultralytics import YOLO

from PySide6.QtCore import QThread, Signal, Qt, QTimer
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


def application_resource_root():
    """Locate resources in PyInstaller, Nuitka, or source mode."""

    # PyInstaller standalone application.
    if getattr(sys, "frozen", False):
        bundle_root = getattr(sys, "_MEIPASS", None)
        if bundle_root:
            return Path(bundle_root)

    # Nuitka standalone application.
    try:
        return Path(__compiled__.python_runtime_dir)
    except NameError:
        pass

    # Normal source development.
    return Path(__file__).resolve().parent.parent


ROOT = application_resource_root()

MODELS = {
    "Hard-negative curated v1 (evaluation candidate)": (
        ROOT / "models/hardneg-curated-v1.pt"
    ),
    "Hard-negative curated v2 (evaluation candidate)": (
        ROOT / "models/hardneg-curated-v2.pt"
    ),
    "Fine-tuned candidate": (
        ROOT / "models/finetuned-candidate.pt"
    ),
    "Hard-negative model (exp1)": (
        ROOT / "models/hardneg-exp1.pt"
    ),
    "Baseline model": (
        ROOT / "models/baseline.pt"
    ),
}

DEFAULT_VIDEO = ROOT / "data/videos/fall-armyworm-farm-test.mp4"

# Initial alert rules for software testing, not field-validated thresholds.
TARGET_CLASS = "fall armyworm larva"
ALERT_CONFIDENCE = 0.50
REQUIRED_FRAMES = 3
COOLDOWN_SECONDS = 10
REARM_FRAMES = 30
DUPLICATE_WINDOW_SECONDS = 2.5
MAX_ALERT_HISTORY = 100

def select_inference_device():
    """Select CUDA, Apple MPS, or CPU based on runtime availability."""
    import torch

    if torch.cuda.is_available():
        return 0

    mps_backend = getattr(torch.backends, "mps", None)
    if mps_backend is not None and mps_backend.is_available():
        return "mps"

    return "cpu"




class HardwareMonitor(QThread):
    """Read-only Arduino health monitor. Never controls the pump or relay."""

    status_changed = Signal(str)
    alert_test_result = Signal(str)
    detection_alert_result = Signal(str)

    def __init__(self):
        super().__init__()
        self._stopping = False
        self._last_status = None
        self._command_requests = Queue()

    def request_alert_test(self):
        self._command_requests.put(("ALERT_TEST", "Manual test"))

    def request_detection_alert(self, alert_label):
        self._command_requests.put(("ALERT", alert_label))

    def stop(self):
        self._stopping = True

    def publish(self, message):
        if message != self._last_status:
            self._last_status = message
            self.status_changed.emit(message)

    def find_port(self):
        configured = os.environ.get("BOLLWORM_GUARD_ARDUINO_PORT", os.environ.get("BULLGUARD_ARDUINO_PORT", "")).strip()
        if configured:
            return configured

        if sys.platform.startswith("linux"):
            for candidate in (
                "/dev/serial/by-id/usb-1a86_USB2.0_Ser_-if00-port0",
                "/dev/ttyUSB0",
                "/dev/ttyACM0",
            ):
                if Path(candidate).exists():
                    return candidate
            return None

        if sys.platform == "darwin":
            ports = list(list_ports.comports())
            for port in ports:
                description = (
                    f"{port.device} {port.description or ''} "
                    f"{port.manufacturer or ''} {port.hwid or ''}"
                ).lower()
                if (
                    port.device.startswith("/dev/cu.")
                    and any(
                        term in description
                        for term in ("ch340", "wch", "usb serial", "arduino")
                    )
                ):
                    return port.device

        return None

    @staticmethod
    def exchange(connection, command, timeout=0.8):
        connection.write((command + "\n").encode("ascii"))
        connection.flush()
        deadline = time.monotonic() + timeout

        while time.monotonic() < deadline:
            response = connection.readline().decode(
                "utf-8", errors="replace"
            ).strip()
            if response:
                return response

        return ""

    def run(self):
        while not self._stopping:
            port = self.find_port()

            if not port:
                self.publish("Disconnected")
                time.sleep(1.5)
                continue

            try:
                with serial.Serial(
                    port=port,
                    baudrate=9600,
                    timeout=0.2,
                    write_timeout=0.5,
                ) as connection:
                    # Opening a Nano serial port may reset the board.
                    time.sleep(2.0)
                    if self._stopping:
                        break
                    connection.reset_input_buffer()

                    while not self._stopping:
                        pong = self.exchange(connection, "PING")
                        status = self.exchange(connection, "STATUS")

                        if pong != "PONG" or status != "STATUS:READY":
                            raise RuntimeError(
                                f"Handshake failed: PING={pong!r}, STATUS={status!r}"
                            )

                        self.publish(f"Connected: {port}")

                        # Safe manual test: blink the Nano onboard LED only.
                        # Never trigger the timer or pump from this test.
                        try:
                            command, label = self._command_requests.get_nowait()
                        except Empty:
                            pass
                        else:
                            timestamp = datetime.now().astimezone().strftime(
                                "%Y-%m-%d %H:%M:%S %Z"
                            )
                            if command == "ALERT_TEST":
                                response = self.exchange(connection, "ALERT_TEST", timeout=2.0)
                                if response != "ALERT_TEST_RECEIVED":
                                    self.alert_test_result.emit(
                                        "FAIL: Nano alert test response: "
                                        + (response or "(no response)")
                                    )
                                else:
                                    self.alert_test_result.emit(
                                        "PASS: Nano LED test succeeded; "
                                        "timer was not triggered."
                                    )
                            elif command == "ALERT":
                                # Trigger the timer only for a confirmed detection.
                                # Keep the pump physically disconnected during testing.
                                response = self.exchange(connection, "TIMER_TRIGGER")
                                if response == "TIMER_TRIGGERED":
                                    self.detection_alert_result.emit(
                                        f"{timestamp} | TIMER TRIGGERED | {label} | "
                                        "Nano acknowledged; pump remains disabled."
                                    )
                                else:
                                    self.detection_alert_result.emit(
                                        f"{timestamp} | TIMER TRIGGER FAILED | {label} | "
                                        f"Response: {response or '(no response)'}"
                                    )

                        # Poll every few seconds without busy-waiting.
                        for _ in range(6):
                            if self._stopping:
                                break
                            time.sleep(0.5)

            except (serial.SerialException, OSError, RuntimeError) as exc:
                self.publish(f"Disconnected: {exc}")
                for _ in range(4):
                    if self._stopping:
                        break
                    time.sleep(0.5)


class DetectionWorker(QThread):
    frame_ready = Signal(QImage)
    status_changed = Signal(str)
    stats_changed = Signal(str, str, str)
    alert_event = Signal(str)
    hardware_alert_requested = Signal(str)
    loop_event = Signal(str)
    error_occurred = Signal(str)

    def __init__(self, source, model_path, confidence=0.25):
        super().__init__()
        self.source = source
        self.model_path = model_path
        self.confidence = confidence
        self._stopping = False

        self.consecutive_frames = 0
        self.absent_frames = 0
        self.last_alert_time = None
        self.armed = True
        self.cooldown_notice_emitted = False
        self.alert_count = 0
        self.current_state = None
        self.video_loop = 0
        self.frame_index = 0
        self.alerted_video_positions = []

    def stop(self):
        self._stopping = True

    def set_state(self, state):
        if state != self.current_state:
            self.current_state = state
            self.status_changed.emit(state)

    def run(self):
        capture = None

        try:
            self.set_state("Loading AI model...")
            model = YOLO(str(self.model_path))
            self.inference_device = select_inference_device()

            if isinstance(self.source, int) and sys.platform.startswith("linux"):
                # WSL webcam: force MJPEG to avoid green/corrupted frames.
                capture = cv2.VideoCapture(self.source, cv2.CAP_V4L2)
                if capture.isOpened():
                    capture.set(
                        cv2.CAP_PROP_FOURCC,
                        cv2.VideoWriter_fourcc(*"MJPG"),
                    )
                    capture.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                    capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

            elif isinstance(self.source, int) and sys.platform == "darwin":
                # Native macOS camera capture through AVFoundation.
                capture = cv2.VideoCapture(
                    self.source,
                    cv2.CAP_AVFOUNDATION,
                )
                if capture.isOpened():
                    capture.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                    capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

            else:
                # Video files use OpenCV's automatically selected backend.
                capture = cv2.VideoCapture(self.source)

            if not capture.isOpened():
                raise RuntimeError(
                    "Could not open the selected video or camera. "
                    "Check the file path or camera access."
                )

            fps = capture.get(cv2.CAP_PROP_FPS)
            frame_count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
            is_video_file = isinstance(self.source, str)
            self.video_loop = 0
            self.frame_index = 0
            self.alerted_video_positions = []
            self.set_state("Monitoring")

            while not self._stopping:
                ok, frame = capture.read()

                if not ok:
                    if is_video_file and not self._stopping:
                        capture.set(cv2.CAP_PROP_POS_FRAMES, 0)
                        self.video_loop += 1
                        self.frame_index = 0
                        self.loop_event.emit(
                            f"VIDEO LOOP #{self.video_loop} started"
                        )
                        continue
                    break

                current_frame_index = self.frame_index
                self.frame_index += 1
                current_video_seconds = (
                    current_frame_index / fps
                    if is_video_file and fps > 0
                    else None
                )

                try:
                    result = model.predict(
                        source=frame,
                        device=self.inference_device,
                        imgsz=416,
                        conf=self.confidence,
                        verbose=False,
                    )[0]

                except (RuntimeError, NotImplementedError):
                    if self.inference_device != "mps":
                        raise

                    # Some model operations may not be supported by MPS.
                    # Retry on CPU instead of terminating detection.
                    self.inference_device = "cpu"
                    self.status_changed.emit(
                        "MPS inference failed; switched to CPU fallback."
                    )

                    result = model.predict(
                        source=frame,
                        device="cpu",
                        imgsz=416,
                        conf=self.confidence,
                        verbose=False,
                    )[0]

                # Show only pest-related classes in the monitoring UI.
                # Keep the trained model unchanged; filter its predictions.
                visible_names = {"armyworm signs", TARGET_CLASS}
                visible_class_ids = {
                    class_id
                    for class_id, class_name in result.names.items()
                    if class_name in visible_names
                }

                if result.boxes is not None:
                    keep_indices = [
                        i
                        for i, box in enumerate(result.boxes)
                        if int(box.cls[0]) in visible_class_ids
                    ]
                    result.boxes = result.boxes[keep_indices]

                annotated = result.plot()
                rgb = cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB)
                height, width, channels = rgb.shape

                image = QImage(
                    rgb.data,
                    width,
                    height,
                    channels * width,
                    QImage.Format.Format_RGB888,
                ).copy()

                self.frame_ready.emit(image)

                counts = {}
                max_confidence = 0.0
                target_confidence = 0.0

                for box in result.boxes:
                    class_id = int(box.cls[0])
                    score = float(box.conf[0])
                    name = result.names[class_id]

                    counts[name] = counts.get(name, 0) + 1
                    max_confidence = max(max_confidence, score)

                    if name == TARGET_CLASS:
                        target_confidence = max(target_confidence, score)

                total = sum(counts.values())
                summary = (
                    ", ".join(
                        f"{name}: {count}" for name, count in counts.items()
                    )
                    if counts
                    else "No objects detected"
                )

                self.stats_changed.emit(
                    str(total),
                    f"{max_confidence:.1%}" if total else "—",
                    summary,
                )

                # Live-camera alerts stay disabled until false positives are validated.
                target_found = (
                    is_video_file
                    and target_confidence >= ALERT_CONFIDENCE
                )

                if not target_found:
                    self.cooldown_notice_emitted = False
                    self.consecutive_frames = 0
                    self.absent_frames += 1

                    if self.absent_frames >= REARM_FRAMES:
                        self.armed = True
                        self.set_state("Monitoring")

                else:
                    self.absent_frames = 0
                    self.consecutive_frames += 1

                    if self.current_state != "Alert":
                        self.set_state("Detection")

                    if (
                        self.armed
                        and self.consecutive_frames >= REQUIRED_FRAMES
                    ):
                        now = time.monotonic()
                        cooldown_complete = (
                            self.last_alert_time is None
                            or now - self.last_alert_time >= COOLDOWN_SECONDS
                        )

                        if not cooldown_complete:
                            # Keep the event eligible; do not disarm it
                            # before the cooldown has finished.
                            if not self.cooldown_notice_emitted:
                                timestamp = datetime.now().astimezone().strftime(
                                    "%Y-%m-%d %H:%M:%S %Z"
                                )
                                self.alert_event.emit(
                                    f"{timestamp} | ALERT HELD | "
                                    f"{TARGET_CLASS} | "
                                    f"Confidence: {target_confidence:.1%} | "
                                    "Cooldown active; waiting to retry."
                                )
                                self.cooldown_notice_emitted = True
                        else:
                            self.armed = False
                            self.cooldown_notice_emitted = False
                            timestamp = datetime.now().astimezone().strftime(
                                "%Y-%m-%d %H:%M:%S %Z"
                            )
                            duplicate = False
                            if (
                                is_video_file
                                and current_video_seconds is not None
                                and self.video_loop > 0
                            ):
                                duplicate = any(
                                    old_loop < self.video_loop
                                    and abs(old_position - current_video_seconds)
                                    <= DUPLICATE_WINDOW_SECONDS
                                    for old_loop, old_position
                                    in self.alerted_video_positions
                                )

                            if duplicate:
                                self.alert_event.emit(
                                    f"{timestamp} | DUPLICATE SUPPRESSED | "
                                    f"{TARGET_CLASS} | "
                                    f"Video position: {current_video_seconds:.1f}s | "
                                    "Previously alerted in an earlier loop."
                                )
                                self.set_state("Detection")
                            else:
                                if (
                                    is_video_file
                                    and current_video_seconds is not None
                                ):
                                    self.alerted_video_positions.append(
                                        (self.video_loop, current_video_seconds)
                                    )
                                self.last_alert_time = now
                                self.alert_count += 1
                                self.set_state("Alert")
                                self.alert_event.emit(
                                    f"{timestamp} | ALERT #{self.alert_count} | "
                                    f"{TARGET_CLASS} | "
                                    f"Confidence: {target_confidence:.1%} | "
                                    "Inspect plant; verify detection. "
                                    "Pump disabled."
                                )
                                self.hardware_alert_requested.emit(
                                    f"ALERT #{self.alert_count} | "
                                    f"{TARGET_CLASS} | "
                                    f"Confidence: {target_confidence:.1%}"
                                )

                # Match recorded video playback to its source frame rate,
                # capped at 30 FPS to avoid unnecessary CPU usage.
                if is_video_file and fps > 0:
                    self.msleep(max(1, int(1000 / min(fps, 30))))

            if not self._stopping:
                self.set_state("Ready")

        except Exception as exc:
            self.error_occurred.emit(f"{type(exc).__name__}: {exc}")
            self.set_state("Error")

        finally:
            if capture is not None:
                capture.release()


class BollwormGuardWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Bollworm Guard AI | Monitoring Station")
        self.resize(1180, 900)

        self.worker = None
        self.source = str(DEFAULT_VIDEO) if DEFAULT_VIDEO.is_file() else None
        self.last_error = False

        root = QWidget()
        root.setStyleSheet("""
            QWidget {
                background-color: #101714;
                color: #e6eee8;
                font-size: 14px;
            }
            QLabel#subtitle { color: #9eafa4; }
            QLabel#video {
                background-color: #080c0a;
                border: 1px solid #34463b;
                border-radius: 10px;
            }
            QLabel#metric {
                background-color: #1b2720;
                border: 1px solid #34463b;
                border-radius: 8px;
                padding: 12px;
            }
            QLabel#section_title {
                color: #a5e6ad;
                font-weight: 700;
                font-size: 15px;
            }
            QListWidget {
                background-color: #141e18;
                border: 1px solid #34463b;
                border-radius: 8px;
                padding: 6px;
            }
            QPushButton {
                background-color: #294b35;
                border: 1px solid #42694d;
                border-radius: 6px;
                padding: 9px 14px;
            }
            QPushButton:hover { background-color: #365f43; }
            QPushButton:disabled {
                color: #738077;
                background-color: #202923;
            }
            QComboBox {
                background-color: #1b2720;
                border: 1px solid #34463b;
                border-radius: 6px;
                padding: 8px;
            }
        """)

        layout = QVBoxLayout(root)
        layout.setContentsMargins(22, 18, 22, 18)
        layout.setSpacing(12)

        header = QHBoxLayout()
        title_col = QVBoxLayout()

        title = QLabel("BOLLWORM GUARD AI")
        title.setStyleSheet(
            "font-size: 27px; font-weight: 700; color: #a5e6ad;"
        )
        subtitle = QLabel("Crop monitoring and armyworm detection")
        subtitle.setObjectName("subtitle")

        title_col.addWidget(title)
        title_col.addWidget(subtitle)
        header.addLayout(title_col)
        header.addStretch()

        self.status = QLabel("READY")
        self.status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status.setStyleSheet(
            "background:#263a2b; color:#a5e6ad; padding:8px 14px;"
            "border-radius:8px; font-weight:700;"
        )
        header.addWidget(self.status)
        layout.addLayout(header)

        self.subtitle_path = QLabel()
        self.subtitle_path.setStyleSheet("color:#9eafa4;")
        layout.addWidget(self.subtitle_path)
        self.update_source_label()

        controls = QHBoxLayout()

        self.model_combo = QComboBox()
        for label, path in MODELS.items():
            self.model_combo.addItem(label, str(path))
        self.model_combo.setMinimumWidth(280)

        controls.addWidget(QLabel("AI model"))
        controls.addWidget(self.model_combo, 2)

        self.video_button = QPushButton("Choose video")
        self.video_button.clicked.connect(self.choose_video)
        controls.addWidget(self.video_button)

        self.camera_button = QPushButton("Use camera 0")
        self.camera_button.clicked.connect(self.use_camera)
        controls.addWidget(self.camera_button)
        layout.addLayout(controls)

        self.video_label = QLabel(
            "Choose a video and press Start monitoring"
        )
        self.video_label.setObjectName("video")
        self.video_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.video_label.setMinimumSize(640, 320)
        self.video_label.setScaledContents(False)
        layout.addWidget(self.video_label, 1)

        metrics = QGridLayout()
        self.detection_metric = self.make_metric("DETECTIONS", "—")
        self.confidence_metric = self.make_metric(
            "HIGHEST CONFIDENCE", "—"
        )
        self.summary_metric = self.make_metric(
            "DETECTION SUMMARY", "Waiting to start"
        )

        metrics.addWidget(self.detection_metric, 0, 0)
        metrics.addWidget(self.confidence_metric, 0, 1)
        metrics.addWidget(self.summary_metric, 0, 2)
        layout.addLayout(metrics)

        alert_heading = QHBoxLayout()
        alert_title = QLabel("ALERT HISTORY")
        alert_title.setObjectName("section_title")
        alert_heading.addWidget(alert_title)
        alert_heading.addStretch()

        self.clear_alerts_button = QPushButton("Clear history")
        self.clear_alerts_button.clicked.connect(self.clear_alert_history)
        alert_heading.addWidget(self.clear_alerts_button)
        layout.addLayout(alert_heading)

        self.alert_history = QListWidget()
        self.alert_history.setMinimumHeight(100)
        self.alert_history.setMaximumHeight(155)
        self.alert_history.addItem(
            "No alerts yet. Start monitoring to evaluate detections."
        )
        layout.addWidget(self.alert_history)

        rules = QLabel(
            "Alert rule: target confidence ≥ 50% for 3 consecutive frames. "
            "Cooldown: 10 seconds. Rearm after 30 absent frames. "
            "Repeated detections near the same position in a looping test "
            "video are suppressed. Pump remains disabled."
        )
        rules.setWordWrap(True)
        rules.setStyleSheet("color:#9eafa4; font-size:12px;")
        layout.addWidget(rules)

        buttons = QHBoxLayout()
        self.start_button = QPushButton("Start monitoring")
        self.start_button.clicked.connect(self.start_monitoring)

        self.stop_button = QPushButton("Stop monitoring")
        self.stop_button.clicked.connect(self.stop_monitoring)
        self.stop_button.setEnabled(False)

        buttons.addWidget(self.start_button)
        buttons.addWidget(self.stop_button)
        layout.addLayout(buttons)

        self.hardware_label = QLabel(
            "HARDWARE: Not connected  |  PUMP: DISABLED"
        )
        self.hardware_label.setStyleSheet(
            "color:#e9c77b; padding:8px; background:#29251a;"
            "border-radius:6px;"
        )
        self.hardware_connected = False
        hardware_row = QHBoxLayout()
        hardware_row.addWidget(self.hardware_label, 1)

        self.test_alert_button = QPushButton("Test Alert")
        self.test_alert_button.setToolTip(
            "LED-only test: blinks the Nano built-in LED. "
            "Does not trigger the timer output or pump."
        )
        self.test_alert_button.setEnabled(False)
        self.test_alert_button.clicked.connect(self.run_manual_alert_test)
        hardware_row.addWidget(self.test_alert_button)
        layout.addLayout(hardware_row)

        self.alert_test_status = QLabel(
            "Manual alert test has not been run."
        )
        self.alert_test_status.setWordWrap(True)
        self.alert_test_status.setStyleSheet(
            "color:#9eafa4; padding:4px; font-size:12px;"
        )
        layout.addWidget(self.alert_test_status)

        self.setCentralWidget(root)

        # Hardware status is monitored independently of camera inference.
        self.hardware_monitor = HardwareMonitor()
        self.hardware_monitor.status_changed.connect(
            self.update_hardware_status
        )
        self.hardware_monitor.alert_test_result.connect(
            self.update_alert_test_result
        )
        self.hardware_monitor.detection_alert_result.connect(
            self.add_alert_event
        )
        self.hardware_monitor.start()

    def update_hardware_status(self, status):
        self.hardware_connected = status.startswith("Connected:")
        self.test_alert_button.setEnabled(
            self.hardware_connected and not self.test_alert_button.property("test_pending")
        )
        if self.hardware_connected:
            self.hardware_label.setText(
                f"HARDWARE: {status}  |  PUMP: DISABLED"
            )
            self.hardware_label.setStyleSheet(
                "color:#a5e6ad; padding:8px; background:#203a30;"
                "border-radius:6px;"
            )
        else:
            self.hardware_label.setText(
                f"HARDWARE: {status}  |  PUMP: DISABLED"
            )
            self.hardware_label.setStyleSheet(
                "color:#e9c77b; padding:8px; background:#29251a;"
                "border-radius:6px;"
            )

    def request_detection_alert(self, alert_label):
        if self.hardware_connected:
            self.hardware_monitor.request_detection_alert(alert_label)
        else:
            timestamp = datetime.now().astimezone().strftime(
                "%Y-%m-%d %H:%M:%S %Z"
            )
            self.add_alert_event(
                f"{timestamp} | NANO NOT CONNECTED | {alert_label} | "
                "Automatic command not sent."
            )

    def run_manual_alert_test(self):
        if not self.hardware_connected:
            self.alert_test_status.setText(
                "Cannot test: Arduino is not connected."
            )
            return

        self.test_alert_button.setProperty("test_pending", True)
        self.test_alert_button.setEnabled(False)
        self.alert_test_status.setText(
            "Test requested. Waiting for the Nano response..."
        )
        self.hardware_monitor.request_alert_test()

    def update_alert_test_result(self, result):
        self.test_alert_button.setProperty("test_pending", False)
        self.alert_test_status.setText(result)
        if result.startswith("PASS:"):
            self.alert_test_status.setStyleSheet(
                "color:#a5e6ad; padding:4px; font-size:12px;"
            )
        else:
            self.alert_test_status.setStyleSheet(
                "color:#e9c77b; padding:4px; font-size:12px;"
            )
        self.test_alert_button.setEnabled(self.hardware_connected)

    @staticmethod
    def make_metric(name, value):
        label = QLabel(f"{name}\n\n{value}")
        label.setObjectName("metric")
        label.setWordWrap(True)
        label.setMinimumHeight(75)
        return label

    def update_source_label(self):
        if self.source is None:
            text = "No video or camera selected"
        elif isinstance(self.source, int):
            text = f"Selected camera: index {self.source}"
        else:
            text = f"Selected test video: {Path(self.source).name}"
        self.subtitle_path.setText(text)

    def choose_video(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Choose a test video",
            str(ROOT / "data/videos"),
            "Video files (*.mp4 *.avi *.mov *.mkv);;All files (*)",
        )
        if path:
            self.source = path
            self.update_source_label()

    def use_camera(self):
        self.source = 0
        self.update_source_label()

    def start_monitoring(self):
        if self.worker is not None and self.worker.isRunning():
            return

        if self.source is None:
            QMessageBox.information(
                self,
                "Select input",
                "Choose a test video or camera first.",
            )
            return

        model_path = Path(self.model_combo.currentData())
        if not model_path.is_file():
            QMessageBox.critical(
                self,
                "Model not found",
                f"Trained model not found:\n{model_path}",
            )
            return

        self.last_error = False
        self.detection_metric.setText("DETECTIONS\n\n0")
        self.confidence_metric.setText("HIGHEST CONFIDENCE\n\n—")
        self.summary_metric.setText("DETECTION SUMMARY\n\nWaiting for detections")

        self.worker = DetectionWorker(self.source, model_path)
        self.worker.frame_ready.connect(self.show_frame)
        self.worker.status_changed.connect(self.update_status)
        self.worker.stats_changed.connect(self.update_stats)
        self.worker.alert_event.connect(self.add_alert_event)
        self.worker.hardware_alert_requested.connect(
            self.request_detection_alert
        )
        self.worker.loop_event.connect(self.add_alert_event)
        self.worker.error_occurred.connect(self.show_error)
        self.worker.finished.connect(self.on_worker_finished)

        self.model_combo.setEnabled(False)
        self.video_button.setEnabled(False)
        self.camera_button.setEnabled(False)
        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(True)

        self.update_status("Loading AI model...")
        self.worker.start()

    def stop_monitoring(self):
        if self.worker is not None and self.worker.isRunning():
            self.worker.stop()
            self.stop_button.setEnabled(False)
            self.update_status("Stopping...")

    def show_frame(self, image):
        pixmap = QPixmap.fromImage(image)
        self.video_label.setPixmap(
            pixmap.scaled(
                self.video_label.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )

    def update_stats(self, count, confidence, summary):
        self.detection_metric.setText(f"DETECTIONS\n\n{count}")
        self.confidence_metric.setText(
            f"HIGHEST CONFIDENCE\n\n{confidence}"
        )
        self.summary_metric.setText(f"DETECTION SUMMARY\n\n{summary}")

    def update_status(self, state):
        self.status.setText(state.upper())

        styles = {
            "Ready": "background:#263a2b; color:#a5e6ad;",
            "Monitoring": "background:#203a30; color:#a5e6ad;",
            "Detection": "background:#51451f; color:#f3d47b;",
            "Alert": "background:#632d24; color:#ffb09e;",
            "Error": "background:#632d24; color:#ffb09e;",
            "Loading AI model...": "background:#263a2b; color:#a5e6ad;",
            "Stopping...": "background:#383d39; color:#e6eee8;",
        }

        style = styles.get(state, "background:#263a2b; color:#a5e6ad;")
        self.status.setStyleSheet(
            f"{style} padding:8px 14px; border-radius:8px; font-weight:700;"
        )

    def add_alert_event(self, message):
        if self.alert_history.count() == 1 and self.alert_history.item(0).text().startswith(
            "No alerts yet."
        ):
            self.alert_history.clear()

        self.alert_history.insertItem(0, message)

        while self.alert_history.count() > MAX_ALERT_HISTORY:
            self.alert_history.takeItem(self.alert_history.count() - 1)

    def clear_alert_history(self):
        self.alert_history.clear()
        self.alert_history.addItem("Alert history cleared.")

    def show_error(self, message):
        self.last_error = True
        self.update_status("Error")
        QMessageBox.warning(self, "Monitoring error", message)

    def on_worker_finished(self):
        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.model_combo.setEnabled(True)
        self.video_button.setEnabled(True)
        self.camera_button.setEnabled(True)

        if not self.last_error:
            self.update_status("Ready")

    def closeEvent(self, event):
        if self.worker is not None and self.worker.isRunning():
            self.worker.stop()
            self.worker.wait(5000)

        if (
            hasattr(self, "hardware_monitor")
            and self.hardware_monitor.isRunning()
        ):
            self.hardware_monitor.stop()
            self.hardware_monitor.wait(5000)

        event.accept()


def main():
    app = QApplication(sys.argv)
    window = BollwormGuardWindow()
    window.show()

    # Let Qt periodically return control to Python so Ctrl+C can be handled.
    interrupt_timer = QTimer()
    interrupt_timer.setInterval(200)
    interrupt_timer.timeout.connect(lambda: None)
    interrupt_timer.start()
    signal.signal(signal.SIGINT, lambda *_: app.quit())
    app.aboutToQuit.connect(window.close)

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
