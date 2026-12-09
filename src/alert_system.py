import argparse
import time
from pathlib import Path

import cv2
from ultralytics import YOLO


ROOT = Path(__file__).resolve().parent.parent
MODEL_PATH = ROOT / "models" / "baseline.pt"
TARGET_CLASS = "fall armyworm larva"


class AlertMonitor:
    """Simulate alerts with consecutive detections and rearming."""

    def __init__(
        self,
        confidence=0.50,
        required_frames=3,
        cooldown_seconds=10,
        rearm_frames=5,
    ):
        self.confidence = confidence
        self.required_frames = required_frames
        self.cooldown_seconds = cooldown_seconds
        self.rearm_frames = rearm_frames
        self.consecutive_frames = 0
        self.absent_frames = 0
        self.last_alert_time = None
        self.armed = True
        self.alert_count = 0

    def process_frame(self, detections, timestamp=None):
        target_found = any(
            name == TARGET_CLASS and score >= self.confidence
            for name, score in detections
        )

        if not target_found:
            self.consecutive_frames = 0
            self.absent_frames += 1
            if self.absent_frames >= self.rearm_frames:
                self.armed = True
            return False

        self.absent_frames = 0
        self.consecutive_frames += 1

        if not self.armed or self.consecutive_frames < self.required_frames:
            return False

        self.armed = False
        now = time.monotonic() if timestamp is None else timestamp

        if (
            self.last_alert_time is not None
            and now - self.last_alert_time < self.cooldown_seconds
        ):
            print("Target detected, but alert skipped due to cooldown.")
            return False

        self.last_alert_time = now
        self.alert_count += 1
        print(
            f"\nSIMULATED ALERT #{self.alert_count}: "
            f"{TARGET_CLASS} detected in {self.required_frames} "
            "consecutive frames."
        )
        print("Action: Inspect the plant and verify the detection.")
        print("Hardware output: DISABLED")
        return True


def main():
    parser = argparse.ArgumentParser(
        description="Bollworm Guard AI detection and alert simulation."
    )
    parser.add_argument(
        "--model",
        type=Path,
        default=MODEL_PATH,
        help="Model weights path (default: baseline model).",
    )
    parser.add_argument(
        "--run-name",
        default="alert-simulation",
        help="Name of the output directory.",
    )
    parser.add_argument(
        "--source",
        required=True,
        help="Path to an image/video, or camera index such as 0.",
    )
    parser.add_argument(
        "--confidence",
        type=float,
        default=0.50,
        help="Minimum confidence for the target class (default: 0.50).",
    )
    parser.add_argument(
        "--frames",
        type=int,
        default=3,
        help="Consecutive frames required before alerting (default: 3).",
    )
    parser.add_argument(
        "--cooldown",
        type=float,
        default=10,
        help="Seconds between simulated alerts (default: 10).",
    )
    parser.add_argument(
        "--rearm-frames",
        type=int,
        default=5,
        help="Absent frames required before another alert (default: 5).",
    )
    args = parser.parse_args()

    if not 0.0 <= args.confidence <= 1.0:
        parser.error("--confidence must be between 0 and 1.")
    if args.frames < 1:
        parser.error("--frames must be at least 1.")
    if args.rearm_frames < 1:
        parser.error("--rearm-frames must be at least 1.")
    if args.cooldown < 0:
        parser.error("--cooldown cannot be negative.")

    if not args.model.is_file():
        raise SystemExit(
            f"Trained model not found: {args.model}\n"
            "Check that the corrected training run has finished."
        )

    source_path = Path(args.source).expanduser()
    if args.source != "0" and not source_path.is_file():
        raise SystemExit(
            f"Input file not found: {source_path}\n"
            "Use --source 0 for a camera, or provide an image/video path."
        )

    source = 0 if args.source == "0" else str(source_path.resolve())

    print(f"Loading trained model: {args.model}")
    model = YOLO(str(args.model.resolve()))

    monitor = AlertMonitor(
        confidence=args.confidence,
        required_frames=args.frames,
        cooldown_seconds=args.cooldown,
        rearm_frames=args.rearm_frames,
    )

    video_fps = None
    if source != 0:
        capture = cv2.VideoCapture(source)
        detected_fps = capture.get(cv2.CAP_PROP_FPS)
        capture.release()
        if detected_fps > 0:
            video_fps = detected_fps
            print(
                f"Offline video timing: {video_fps:.3f} FPS; "
                "cooldown uses video time."
            )

    print(f"Input source: {args.source}")
    print(f"Alert target: {TARGET_CLASS}")
    print(f"Confidence threshold: {args.confidence:.0%}")
    print(f"Required consecutive frames: {args.frames}")
    print(f"Alert cooldown: {args.cooldown:g} seconds")
    print("SIMULATION MODE: Arduino, buzzer, and spray are disabled.\n")

    results = model.predict(
        source=source,
        stream=True,
        device="cpu",
        imgsz=416,
        conf=args.confidence,
        save=True,
        project=str((Path(__file__).resolve().parent.parent / "runs" / "bullguard").resolve()),
        name=args.run_name,
        exist_ok=True,
        verbose=False,
    )

    frame_count = 0

    try:
        for result in results:
            frame_count += 1
            detections = []

            for box in result.boxes:
                class_id = int(box.cls[0])
                score = float(box.conf[0])
                class_name = result.names[class_id]
                detections.append((class_name, score))

            timestamp = (frame_count - 1) / video_fps if video_fps else None
            monitor.process_frame(detections, timestamp=timestamp)

            if frame_count % 150 == 0:
                print(f"Processed {frame_count} frames...")

    except KeyboardInterrupt:
        print("\nStopped by user.")

    print(f"\nFinished. Frames processed: {frame_count}")
    print(f"Simulated alerts triggered: {monitor.alert_count}")
    print("No physical hardware was activated.")


if __name__ == "__main__":
    main()
