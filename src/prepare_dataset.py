from pathlib import Path
import yaml

SOURCE = Path("DataSet-1").resolve()
OUTPUT = Path("DataSet-1-detection").resolve()

# Original class IDs: 0=signs, 1=eggs, 2=larva, 3=healthy maize
CLASS_MAP = {0: 0, 2: 1, 3: 2}
CLASS_NAMES = {
    0: "armyworm signs",
    1: "fall armyworm larva",
    2: "healthy mais",
}

if not (SOURCE / "data.yaml").is_file():
    raise SystemExit(f"Dataset not found: {SOURCE / 'data.yaml'}")

if OUTPUT.exists() and any(OUTPUT.iterdir()):
    raise SystemExit(
        f"{OUTPUT} already contains files. "
        "Inspect it before rerunning; refusing to overwrite."
    )

for split in ("train", "valid", "test"):
    source_images = SOURCE / split / "images"
    source_labels = SOURCE / split / "labels"
    output_images = OUTPUT / split / "images"
    output_labels = OUTPUT / split / "labels"

    if not source_images.is_dir() or not source_labels.is_dir():
        raise SystemExit(f"Missing images or labels for split: {split}")

    output_images.parent.mkdir(parents=True, exist_ok=True)
    output_labels.mkdir(parents=True, exist_ok=True)

    # Reuse downloaded images without duplicating the image files.
    output_images.symlink_to(source_images, target_is_directory=True)

    converted_polygons = 0
    excluded_objects = 0
    output_objects = 0

    for label_file in source_labels.glob("*.txt"):
        converted_lines = []

        for line_number, line in enumerate(
            label_file.read_text().splitlines(), start=1
        ):
            parts = line.split()
            if not parts:
                continue

            try:
                original_class = int(parts[0])
                coords = [float(value) for value in parts[1:]]
            except ValueError as exc:
                raise SystemExit(
                    f"Invalid annotation: {label_file}:{line_number}"
                ) from exc

            if original_class not in range(4):
                raise SystemExit(
                    f"Unexpected class ID: {label_file}:{line_number}"
                )

            if original_class not in CLASS_MAP:
                excluded_objects += 1
                continue

            if not all(0 <= value <= 1 for value in coords):
                raise SystemExit(
                    f"Coordinates outside 0-1: {label_file}:{line_number}"
                )

            if len(coords) == 4:
                xc, yc, width, height = coords
                if width <= 0 or height <= 0:
                    raise SystemExit(
                        f"Invalid box size: {label_file}:{line_number}"
                    )
            elif len(coords) >= 6 and len(coords) % 2 == 0:
                # Convert normalized polygon points to a YOLO bounding box.
                xs = coords[0::2]
                ys = coords[1::2]
                xmin, xmax = min(xs), max(xs)
                ymin, ymax = min(ys), max(ys)
                width, height = xmax - xmin, ymax - ymin

                if width <= 0 or height <= 0:
                    raise SystemExit(
                        f"Invalid polygon: {label_file}:{line_number}"
                    )

                xc = (xmin + xmax) / 2
                yc = (ymin + ymax) / 2
                converted_polygons += 1
            else:
                raise SystemExit(
                    f"Unexpected coordinate count: "
                    f"{label_file}:{line_number}"
                )

            new_class = CLASS_MAP[original_class]
            converted_lines.append(
                f"{new_class} {xc:.8f} {yc:.8f} "
                f"{width:.8f} {height:.8f}"
            )
            output_objects += 1

        (output_labels / label_file.name).write_text(
            "\n".join(converted_lines) + ("\n" if converted_lines else "")
        )

    print(
        f"{split}: converted polygons={converted_polygons}, "
        f"excluded egg objects={excluded_objects}, "
        f"retained objects={output_objects}"
    )

config = {
    "path": str(OUTPUT),
    "train": "train/images",
    "val": "valid/images",
    "test": "test/images",
    "names": CLASS_NAMES,
    "nc": len(CLASS_NAMES),
}

(OUTPUT / "data.yaml").write_text(
    yaml.safe_dump(config, sort_keys=False)
)

print(f"\nPrepared dataset: {OUTPUT}")
print(f"Configuration: {OUTPUT / 'data.yaml'}")
