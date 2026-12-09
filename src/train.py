from pathlib import Path
from ultralytics import YOLO

project_root = Path(__file__).resolve().parent.parent
dataset_config = project_root / "DataSet-1-detection" / "data.yaml"
weights = project_root / "yolov8n.pt"

if not dataset_config.is_file():
    raise SystemExit(f"Dataset config not found: {dataset_config}")

print("Loading pretrained YOLOv8 nano model...")
model = YOLO(str(weights) if weights.is_file() else "yolov8n.pt")

print(f"Training with dataset: {dataset_config}")
print("Device: CPU")
print("Image size: 416")
print("Epochs: 30")

model.train(
    data=str(dataset_config),
    epochs=30,
    imgsz=416,
    batch=4,
    device="cpu",
    workers=2,
    patience=8,
    project=str(project_root / "runs" / "bullguard"),
    name="yolov8n",
    plots=True,
    cache=False,
    seed=42,
)

print("\nTraining finished.")
print(f"Best weights: {project_root / 'runs' / 'bullguard' / 'yolov8n' / 'weights' / 'best.pt'}")
