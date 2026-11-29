"""Conservative source-photo preparation for CAWForge neutral face scans.

Corrects mild color casts and lighting without changing geometry, expression,
teeth, eyewear or piercings. This is NOT facial expression synthesis.
Requires Pillow. Does not contact a model/server.
"""
import argparse
import json
from pathlib import Path
from PIL import Image, ImageEnhance, ImageOps, ImageStat

def require_distinct_paths(*paths):
    """Reject aliases before writing any output, including existing hard links."""
    paths = [Path(p) for p in paths]
    for i, left in enumerate(paths):
        for right in paths[i + 1:]:
            if left.resolve() == right.resolve() or (
                left.exists() and right.exists() and left.samefile(right)
            ):
                raise ValueError("Source, output and report paths must be distinct")

def prepare_reference(source, destination, *, strength=0.35):
    if not 0 <= strength <= 1:
        raise ValueError("strength must be between 0 and 1")
    source, destination = Path(source), Path(destination)
    require_distinct_paths(source, destination)
    with Image.open(source) as original:
        img = ImageOps.exif_transpose(original).convert("RGB")
    if min(img.size) < 512:
        raise ValueError("Photo is too small: minimum dimension must be 512 pixels")
    # Avoid aggressive local retouching; preserve tiny accessories, skin and teeth.
    means = ImageStat.Stat(img.resize((min(img.width, 256), min(img.height, 256)))).mean
    average = sum(means) / 3
    # Apply gentle white-balance gains, clamped to avoid introducing odd skin tones.
    gains = [max(0.9, min(1.1, (average / max(1, m)) ** (strength * 0.5))) for m in means]
    channels = img.split()
    balanced = Image.merge("RGB", tuple(ch.point(lambda x, gain=g: min(255, round(x * gain))) for ch,g in zip(channels,gains)))
    balanced = ImageEnhance.Contrast(balanced).enhance(1 + 0.05*strength)
    destination.parent.mkdir(parents=True, exist_ok=True)
    balanced.save(destination, "PNG")
    # Global photo diagnostics only: not a substitute for facial landmark inspection.
    grayscale = ImageOps.grayscale(img)
    luminance = ImageStat.Stat(grayscale).mean[0]
    histogram = grayscale.histogram()
    pixels = img.width * img.height
    dark_fraction = sum(histogram[:12]) / pixels
    bright_fraction = sum(histogram[244:]) / pixels
    warnings = []
    if luminance < 65:
        warnings.append("Image is globally dark; consider a more evenly lit source")
    if luminance > 205:
        warnings.append("Image is globally bright; skin highlights may be lost")
    if dark_fraction > 0.25:
        warnings.append("Substantial near-black clipping; shadow details may be unrecoverable")
    if bright_fraction > 0.25:
        warnings.append("Substantial highlight clipping; lost detail cannot be reconstructed faithfully")
    report = {
        "source": str(source), "output": str(destination),
        "size": list(img.size), "strength": strength,
        "white_balance_gains": [round(v, 5) for v in gains],
        "global_luminance": round(luminance, 2),
        "dark_clipping_fraction": round(dark_fraction, 4),
        "bright_clipping_fraction": round(bright_fraction, 4),
        "quality_warnings": warnings,
        "limitations": [
            "Expression is not changed. A neutral-expression reference is required for accurate neutral geometry.",
            "Lighting normalization cannot recover clipped highlights, deep shadow detail or out-of-focus features.",
            "No face detection or identity verification is performed."
        ]
    }
    return report

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("output")
    parser.add_argument("--strength", type=float, default=0.35)
    parser.add_argument("--report", help="optional quality-report JSON path")
    args = parser.parse_args()
    if args.report:
        require_distinct_paths(args.source, args.output, args.report)
    report = prepare_reference(args.source, args.output, strength=args.strength)
    if args.report:
        Path(args.report).write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))

if __name__ == "__main__":
    main()
