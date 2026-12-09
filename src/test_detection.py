from pathlib import Path

from ultralytics import YOLO
from ultralytics.utils import ASSETS

def main():
    print("Loading YOLOv8 nano model...")
    model = YOLO("yolov8n.pt")

    image_path = Path(ASSETS) / "bus.jpg"

    print(f"Testing image: {image_path}")

    results = model.predict(
        source=str(image_path),
        device="cpu",
        imgsz=640,
        conf=0.25,
        save=True,
        project="runs",
        name="initial-test",
        exist_ok=True,
    )

    print("\nDetection results:")
    for result in results:
        for box in result.boxes:
            class_id = int(box.cls[0])
            confidence = float(box.conf[0])
            class_name = result.names[class_id]

            print(
                f"Detected: {class_name} "
                f"| Confidence: {confidence:.2%}"
            )

    print("\nAnnotated image saved in runs/initial-test/")

if __name__ == "__main__":
    main()