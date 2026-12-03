"""Install only the ten reference templates from a user-supplied WWE ZIP.

The original ZIP is never modified. Do not interpret Haar rectangles as calibrated
five-point landmarks. Keep the user's non-default resources intact.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import shutil
import sys
import time
import zipfile
from PIL import Image

MAPPING = {
    "F1": ("Female/Female Template 1.png", "Caucasian (White)", (105, 136, 613, 613)),
    "F2": ("Female/Female Template 2.png", "Caucasian (White, Tan)", (106, 134, 618, 618)),
    "F3": ("Female/Female Templlate 3.png", "African American", (100, 125, 624, 624)),
    "F4": ("Female/Female Skintone 4.png", "Asian", (105, 137, 614, 614)),
    "F5": ("Female/Female Template 5.png", "Light Skinned African American", (122, 139, 587, 587)),
    "M1": ("Male/Male Template 1.png", "Caucasian", (112, 139, 603, 603)),
    "M2": ("Male/Male Template 2.png", "Caucasian (Tan)", (103, 135, 620, 620)),
    "M3": ("Male/Male Template 3.png", "African American", (110, 137, 606, 606)),
    "M4": ("Male/Male Template 4.png", "Light Skinned African American", (109, 136, 611, 611)),
    "M5": ("Male/Male Face Template 5.png", "Asian", (134, 159, 560, 560)),
}
PREFIX = "WWE Face Texture Templates/"


def install(archive, app_dir):
    archive = Path(archive).resolve()
    app_dir = Path(app_dir).resolve()
    template_dir = app_dir / "assets" / "templates"
    # Read and validate EVERY input before changing the application directory.
    verified = {}
    with zipfile.ZipFile(archive) as zipped:
        for slot, (filename, label, box) in MAPPING.items():
            entry = PREFIX + filename
            info = zipped.getinfo(entry)
            if info.file_size > 10_000_000:
                raise ValueError(f"{slot} unexpectedly large")
            data = zipped.read(info)
            try:
                with Image.open(io.BytesIO(data)) as image:
                    if image.format != "PNG" or image.size != (820, 820):
                        raise ValueError(f"{slot}: expected an 820x820 PNG")
                    image.verify()
            except (OSError, SyntaxError) as exc:
                raise ValueError(f"{slot}: invalid or corrupt PNG image") from exc
            verified[slot] = (data, label, box, filename)

    backup = template_dir / "backups" / ("before-real-templates-" + time.strftime("%Y%m%d-%H%M%S"))
    backup_made = False
    manifest = {"version": 1, "source_archive": archive.name,
                "excluded": ["Female/pixnova-raw_6bb556f09a0b2a8fd6e711a8009c86d6.png"],
                "entries": {}}
    for slot, (data, label, box, original) in verified.items():
        gender = "Female" if slot.startswith("F") else "Male"
        folder = template_dir / gender
        folder.mkdir(parents=True, exist_ok=True)
        target = folder / (slot + ".png")
        anchors = folder / (slot + ".anchors.json")
        for existing in (target, anchors):
            if existing.exists() and existing.read_bytes() != (data if existing == target else b""):
                relative = existing.relative_to(template_dir)
                destination = backup / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(existing, destination)
                backup_made = True
        temp = folder / (slot + ".tmp.png")
        temp.write_bytes(data)
        temp.replace(target)
        # Face-region coordinates were measured on the supplied image via a
        # detector; they are NOT verified WWE-specific five-point landmarks.
        sidecar = {
            "face_rect": [round(float(x)/820, 6) for x in box],
            "region_source": "Haar face box estimate, NOT calibrated landmarks",
            "note": "Accurate facial features still need per-template UV landmark calibration",
        }
        new_sidecar = json.dumps(sidecar, indent=2) + "\n"
        temp_sidecar = folder / (slot + ".tmp.json")
        temp_sidecar.write_text(new_sidecar, encoding="utf-8")
        temp_sidecar.replace(anchors)
        manifest["entries"][slot] = {
            "skin_label_from_source": label,
            "original_filename": original,
            "sha256": hashlib.sha256(data).hexdigest(),
            "template": str(target.relative_to(app_dir)),
            "size": [820, 820],
        }
    manifest_path = template_dir / "face_template_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    index = template_dir / "calibration_index.json"
    if index.exists():
        index.unlink()  # Force fresh thumbnail matching, not cached gray references.
    print("Installed F1-F5 and M1-M5 from uploaded templates.")
    if backup_made:
        print("Prior files backed up under:", backup)
    print("Restart CAWForge and refresh the template library.")
    print("Note: face boxes are approximate; no hair removal or skin resynthesis is claimed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zip", help="Original WWE Face Texture Templates.zip")
    parser.add_argument("--app-dir", required=True,
                        help="Folder containing CAWForge_Studio_Windows.exe")
    args = parser.parse_args()
    try:
        install(args.zip, args.app_dir)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as error:
        parser.exit(1, f"Template installation failed: {error}\n")


if __name__ == "__main__":
    main()
