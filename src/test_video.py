
import argparse
from pathlib import Path

from ultralytics import YOLO


def main():
    parser = argparse.ArgumentParser(
        description="Run YOLOv8 detection on a video."
    )
    parser.add_argument(
        "video",
        help="Path to the input video file",
    )
    parser.add_argument(
        "--confidence",
        type=float,
        default=0.25,
        help="Minimum detection confidence (default: 0.25)",
    )
    args = parser.parse_args()

    video_path = Path(args.video).expanduser()

    if not video_path.is_file():
        raise SystemExit(f"Video file not found: {video_path}")

    if not 0.0 <= args.confidence <= 1.0:
        raise SystemExit("Confidence must be between 0 and 1.")

    print("Loading YOLOv8 nano model...")
    model = YOLO("yolov8n.pt")

    print(f"Input video: {video_path.resolve()}")
    print("Running detection on CPU...")

    results = model.predict(
        source=str(video_path.resolve()),
        device="cpu",
        imgsz=640,
        conf=args.confidence,
        save=True,
        project="runs/video-test",
        name="output",
        exist_ok=True,
        verbose=True,
    )

    if results:
        print(f"\nAnnotated video saved to: {results[0].save_dir}")
    else:
        print("\nNo frames were processed.")


if __name__ == "__main__":
    main()
