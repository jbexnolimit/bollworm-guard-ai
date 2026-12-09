import os
from roboflow import Roboflow

api_key = os.environ.get("ROBOFLOW_API_KEY")

if not api_key:
    raise SystemExit("ROBOFLOW_API_KEY is not set.")

rf = Roboflow(api_key=api_key)

project = rf.workspace("dataanalytics-iroal").project("dataset-dbdo0")
dataset = project.version(1).download("yolov8")

print("\nDataset downloaded successfully!")
print(f"Dataset location: {dataset.location}")
