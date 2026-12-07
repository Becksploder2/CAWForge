"""CAWForge template-locked face compositor.

Uses OpenCV face detection, optional template anchor metadata, and a masked
affine warp. No generative AI or hallucinated facial details. A failed scan
never falls back to a centered oval or fabricates a UV layout.
Dependencies: numpy, opencv-python-headless (or opencv-python), Pillow.
"""
import argparse
import json
from pathlib import Path
import sys
import os

import cv2
import numpy as np
from PIL import Image, ImageOps

SIZE = 820
MAX_PIXELS = 35_000_000


def focus_face_preview(image, face_rect, *, margin=0.20):
    """Crop preview around the face, not the person's torso or background.

    Preserve some forehead/chin context; retain the true face rectangle in
    the cropped coordinate system. Does not alter the source used for export.
    """
    height,width=image.shape[:2]
    x,y,w,h=map(float,face_rect)
    side=max(w,h)*(1+2*margin)
    cx=x+w/2
    cy=y+h*.48
    left=max(0,round(cx-side/2))
    top=max(0,round(cy-side/2))
    right=min(width,round(cx+side/2))
    bottom=min(height,round(cy+side/2))
    if right<=left or bottom<=top:
        return image,(x,y,w,h)
    return image[top:bottom,left:right],(x-left,y-top,w,h)


def emit_progress(progress_dir, stage, percent, image=None, rect=None):
    """Publish an actual completed processing stage, atomically, for the live viewer.

    No timer-driven or fabricated progress values: percentages describe
    completed pipeline stages, not elapsed time.
    """
    if progress_dir is None:
        return
    folder = Path(progress_dir)
    folder.mkdir(parents=True, exist_ok=True)
    event = {"stage": stage, "percent": int(percent)}
    if image is not None:
        picture = np.ascontiguousarray(image)
        if rect is not None:
            # Show the face at useful size in the live preview; processing
            # continues from the original full-resolution photo.
            picture,rect = focus_face_preview(picture,rect)
        # Stage screenshots are previews, not duplicate full-resolution input
        # photos. Limit preview encoding cost and memory for 35-MP sources.
        height, width = picture.shape[:2]
        scale = min(1.0, 820.0 / max(height, width))
        if scale < 1.0:
            picture = cv2.resize(picture, (max(1, round(width*scale)),
                                           max(1, round(height*scale))),
                                 interpolation=cv2.INTER_AREA)
        if rect is not None:
            picture = picture.copy()
            x, y, w, h = [round(float(v)*scale) for v in rect]
            cv2.rectangle(picture, (x, y), (x+w, y+h), (255, 190, 40),
                          max(1, round(3*scale)))
        filename = f"stage_{int(percent):03d}.png"
        temp_image = folder / (filename + ".tmp.png")
        Image.fromarray(picture).save(temp_image, format="PNG")
        os.replace(temp_image, folder / filename)
        event["preview"] = str((folder / filename).resolve())
    state = folder / "progress.json"
    tmp_state = folder / "progress.json.tmp"
    tmp_state.write_text(json.dumps(event), encoding="utf-8")
    os.replace(tmp_state, state)


def load_rgb(path):
    with Image.open(path) as src:
        if src.width * src.height > MAX_PIXELS:
            raise ValueError("image exceeds 35 megapixels")
        return np.asarray(ImageOps.exif_transpose(src).convert("RGB")).copy()


def _create_face_detector():
    """Report missing OpenCV native features rather than an AttributeError."""
    classifier = getattr(cv2, "CascadeClassifier", None)
    if classifier is None:
        raise RuntimeError(
            "OpenCV face detector is unavailable: cv2.CascadeClassifier is missing. "
            "Check for a local cv2.py/cv2 directory shadowing OpenCV and reinstall "
            "opencv-python-headless in the active Python environment.")
    data = getattr(cv2, "data", None)
    cascade_dir = getattr(data, "haarcascades", None)
    if not cascade_dir:
        raise RuntimeError("OpenCV Haar cascade data directory is unavailable")
    cascade = classifier(str(Path(cascade_dir) / "haarcascade_frontalface_default.xml"))
    if cascade.empty():
        raise RuntimeError("OpenCV frontal-face cascade XML could not be loaded")
    return cascade


def detect_face(image, *, cascade=None):
    if cascade is None:
        cascade = _create_face_detector()
    if cascade.empty():
        raise RuntimeError("OpenCV face detector is unavailable")
    grey = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
    # Equalize luminance for detection only; do not alter original skin pixels.
    candidates = cascade.detectMultiScale(
        cv2.equalizeHist(grey), scaleFactor=1.08, minNeighbors=5,
        minSize=(max(24, image.shape[1] // 60), max(24, image.shape[0] // 60)))
    if len(candidates) == 0:
        raise ValueError("No face detected in source photograph. Use a clear frontal photo.")
    # Select largest face, not image center. Prevent near-tied group photos
    # from silently picking the wrong person.
    faces = sorted((tuple(int(v) for v in face) for face in candidates),
                   key=lambda f: f[2] * f[3], reverse=True)
    if len(faces) > 1 and faces[1][2] * faces[1][3] > faces[0][2] * faces[0][3] * 0.6:
        raise ValueError("Multiple faces detected. Crop/select the intended person.")
    x, y, w, h = faces[0]
    if min(w, h) < 90:
        raise ValueError("Detected face is too small for detailed texture generation")
    return (x, y, w, h)


def parse_anchors(path, template_shape):
    """Accept calibrated target face rectangle as normalized 0..1 values."""
    info = json.loads(Path(path).read_text(encoding="utf-8"))
    box = info.get("face_rect")
    if not isinstance(box, list) or len(box) != 4:
        raise ValueError("Template sidecar needs face_rect [x,y,width,height]")
    if any(not isinstance(v, (int, float)) or not np.isfinite(v) for v in box):
        raise ValueError("Invalid face_rect coordinates")
    x, y, w, h = map(float, box)
    if x < 0 or y < 0 or w <= 0 or h <= 0 or x+w > 1 or y+h > 1:
        raise ValueError("face_rect must fit within normalized 0..1 template")
    height, width = template_shape[:2]
    return (round(x*width), round(y*height), round(w*width), round(h*height))


def locate_target(template, template_path):
    sidecar = Path(template_path).with_suffix(".anchors.json")
    if sidecar.exists():
        return parse_anchors(sidecar, template.shape), "calibrated sidecar"
    try:
        return detect_face(template), "detected template face"
    except ValueError as exc:
        raise ValueError(
            "Selected template has no detectable frontal face. "
            "For a flattened UV map, add TEMPLATE.anchors.json with calibrated "
            'face_rect [x,y,width,height] (0..1). No output produced.') from exc


def _cheek_skin_lab(image, face_rect):
    """Robust cheek samples, avoiding eyes, brows, lips, hair and image edges."""
    x, y, w, h = (int(v) for v in face_rect)
    if min(w, h) < 48:
        raise ValueError("Face region too small to sample skin tone")
    lab = cv2.cvtColor(image, cv2.COLOR_RGB2LAB).astype(np.float32)
    samples = []
    # Cheeks below eyes and above mouth, on both sides of the face.
    for cx, cy in ((.25, .57), (.75, .57), (.31, .66), (.69, .66)):
        px, py = x + round(cx*w), y + round(cy*h)
        radius = max(2, round(min(w, h)*.035))
        left, right = max(0,px-radius), min(image.shape[1],px+radius+1)
        top, bottom = max(0,py-radius), min(image.shape[0],py+radius+1)
        patch = lab[top:bottom,left:right,:].reshape(-1,3)
        if len(patch) < 12:
            continue
        luminance = patch[:,0]
        lo, hi = np.percentile(luminance, [25,75])
        useful = patch[(luminance >= lo) & (luminance <= hi)]
        if len(useful) > 10:
            samples.append(np.median(useful,axis=0))
    if len(samples) < 2:
        raise ValueError("Unable to sample clean cheek skin; choose a clearer face photograph")
    return np.median(np.stack(samples),axis=0)


def match_template_skin(source, template, source_rect, target_rect):
    """Harmonize the entire template's underlying skin with the source cheeks.

    Unlike the previous +/-35-LAB adjustment, this transfers the *measured*
    skin palette more completely. It preserves local pore/shadow contrast and
    protects makeup, lips, brows and other non-skin details with a soft mask.
    It does not invent skin texture or replace genuine hair segmentation.
    """
    source_lab = _cheek_skin_lab(source, source_rect)
    target_lab = _cheek_skin_lab(template, target_rect)
    if not np.isfinite(source_lab).all() or not np.isfinite(target_lab).all():
        raise ValueError("Invalid cheek skin color samples")
    lab = cv2.cvtColor(template, cv2.COLOR_RGB2LAB).astype(np.float32)

    # Skin is identified relative to *this* template's own cheek tone.
    # A wide, chroma-first match also picks up outer UV skin areas with
    # different illumination rather than retaining a mismatched brown base.
    chroma_distance = np.linalg.norm(lab[:, :, 1:] - target_lab[1:], axis=2)
    brightness_distance = np.abs(lab[:, :, 0] - target_lab[0])
    chroma_gate = np.clip((70.0 - chroma_distance) / 36.0, 0.0, 1.0)
    brightness_gate = np.clip((125.0 - brightness_distance) / 65.0, 0.0, 1.0)
    skin = chroma_gate * brightness_gate

    # Do not repaint very dark non-skin detail, even when the chroma resembles
    # the face palette. Shadows in facial pores still retain some adjustment.
    skin *= np.clip((lab[:, :, 0] - 34.0) / 40.0, 0.0, 1.0)
    skin = cv2.GaussianBlur(skin.astype(np.float32), (0, 0),
                            sigmaX=4.0, sigmaY=4.0)
    skin = np.clip(skin, 0.0, 1.0)

    # LAB is stored in OpenCV 8-bit units. Transfer the actual source/target
    # cheek difference instead of truncating the change at +/-35. Protect
    # natural shading by transferring only 90% of the L-channel difference.
    delta = source_lab - target_lab
    delta[0] *= .90
    adjusted = np.clip(lab + skin[:, :, None] * delta[None, None, :],
                       0, 255)
    return cv2.cvtColor(np.rint(adjusted).astype(np.uint8),
                        cv2.COLOR_LAB2RGB)


def select_best_skin_base(source, source_rect, template_dir, gender):
    """Select closest measured cheek palette among the ten user templates.

    This compares colors, not gender identity or inferred demographic traits.
    Gender here selects the user's explicitly chosen F/M template library.
    """
    if gender not in ("F", "M"):
        raise ValueError("Select F or M template library")
    template_dir = Path(template_dir)
    folder = template_dir / ("Female" if gender == "F" else "Male")
    sample = _cheek_skin_lab(source, source_rect)
    ranked = []
    for slot in range(1, 6):
        template_path = folder / f"{gender}{slot}.png"
        if not template_path.is_file():
            continue
        base = load_rgb(template_path)
        rect, _ = locate_target(base, template_path)
        try:
            cheek = _cheek_skin_lab(base, rect)
        except ValueError:
            continue
        # CIELAB cheek distance; lightness weighted less strongly to reduce
        # shadows choosing the wrong base. No fabricated confidence percentage.
        diff = cheek - sample
        score = float(np.sqrt((.6*diff[0])**2 + diff[1]**2 + diff[2]**2))
        ranked.append((score, template_path))
    if not ranked:
        raise ValueError("No usable F1-F5/M1-M5 template bases found; install the supplied template pack")
    ranked.sort(key=lambda item: item[0])
    score, path = ranked[0]
    gap = (ranked[1][0] - score) if len(ranked) > 1 else None
    return path, {"candidate_count": len(ranked), "color_distance": round(score,2),
                  "runner_up_gap": (round(gap,2) if gap is not None else None),
                  "low_confidence": (score > 28 or (gap is not None and gap < 3))}


def composite(source, template, source_rect, target_rect):
    """Map detected source facial region into template, retaining external UV pixels."""
    sx, sy, sw, sh = source_rect
    tx, ty, tw, th = target_rect
    if min(sw, sh, tw, th) < 48:
        raise ValueError("Face region insufficient for high-quality alignment")
    # Use the face bounding geometry rather than assuming the source face
    # occupies the center of the original photograph.
    from face_fit_geometry import face_fit_transform, warp_photo_and_mask
    transform, _ = face_fit_transform(source_rect, target_rect,
                                      source_shape=source.shape)
    warped, valid = warp_photo_and_mask(source,template.shape,transform)
    height, width = template.shape[:2]
    mask = np.zeros((height, width), dtype=np.float32)
    cx, cy = tx+tw/2, ty+th/2
    cv2.ellipse(mask, (round(cx), round(cy)),
                (max(1, round(tw*.49)), max(1, round(th*.50))),
                0, 0, 360, 1, -1)
    mask = cv2.GaussianBlur(mask, (0, 0), sigmaX=max(3,tw*.065),
                            sigmaY=max(3,th*.065))
    mask *= valid
    from face_parsing_backend import soften_face_cutout_edge
    mask=soften_face_cutout_edge(mask,tw)
    # Keep UV template pixel data elsewhere untouched.
    result = (warped.astype(np.float32)*mask[:,:,None] +
              template.astype(np.float32)*(1-mask[:,:,None]))
    return np.clip(result, 0, 255).astype(np.uint8)


def read_landmarks(path, shape):
    """Five explicitly calibrated points, in image-left to image-right order."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    points = np.asarray(data.get("landmarks"), dtype=np.float32)
    if points.shape != (5, 2) or not np.isfinite(points).all() or (points < 0).any() or (points > 1).any():
        raise ValueError("landmarks must contain five normalized [x,y] pairs: left eye, right eye, nose, left mouth, right mouth")
    points *= np.array([shape[1], shape[0]], dtype=np.float32)
    if points[0,0] >= points[1,0] or points[3,0] >= points[4,0] or points[:2,1].mean() >= points[3:,1].mean():
        raise ValueError("landmark order is invalid")
    return points


def landmark_composite(source, template, source_points, target_points, target_rect,
                       segmented_mask=None):
    """Fit actual calibrated facial features, reject inconsistent alignment."""
    matrix, _ = cv2.estimateAffinePartial2D(source_points, target_points, method=cv2.LMEDS)
    if matrix is None or not np.isfinite(matrix).all():
        raise ValueError("Cannot align facial landmarks")
    projected = cv2.transform(source_points[None,:,:], matrix)[0]
    error = np.linalg.norm(projected-target_points, axis=1)
    if error.max() > max(5, target_rect[2]*.075):
        raise ValueError("Landmark alignment residual too high; recalibrate or use a frontal photo")
    height, width = template.shape[:2]
    from texture_quality import warp_face_high_quality
    warped = warp_face_high_quality(source,matrix,template.shape)
    valid = cv2.warpAffine(np.ones(source.shape[:2],np.float32), matrix, (width,height))
    x,y,w,h = target_rect
    mask = np.zeros((height,width),np.float32)
    cv2.ellipse(mask,(x+w//2,y+h//2),(w//2,h//2),0,0,360,1,-1)
    mask = cv2.GaussianBlur(mask,(0,0),max(3,w*.045))*valid
    if segmented_mask is not None:
        if segmented_mask.shape != source.shape[:2]:
            raise ValueError("Segmentation mask must match source dimensions")
        detail = cv2.warpAffine(segmented_mask.astype(np.float32),matrix,
                                 (width,height),flags=cv2.INTER_LINEAR)
        mask *= np.clip(detail,0,1)
    bounded = np.zeros_like(mask)
    bounded[max(0,y):y+h,max(0,x):x+w] = 1
    mask *= bounded
    from face_parsing_backend import soften_face_cutout_edge
    mask=soften_face_cutout_edge(mask,w)
    return np.rint(warped*mask[:,:,None]+template*(1-mask[:,:,None])).clip(0,255).astype(np.uint8)


def generate(photo, template_path, output, report=None, progress_dir=None,
             auto_template_dir=None, template_gender=None, face_parser_model=None):
    original = Path(photo).resolve()
    target = Path(template_path).resolve()
    destination = Path(output).resolve()
    sidecar = Path(template_path).with_suffix(".anchors.json").resolve()
    if destination in (original, target, sidecar):
        raise ValueError("Output must not overwrite original photo, template, or calibration")
    source = load_rgb(original)
    src_box = detect_face(source)
    source_sidecar = original.with_suffix(".landmarks.json")
    rotation={"applied":False,"degrees":0.0,"status":"manual-landmarks"}
    if not source_sidecar.exists():
        from face_rotation import auto_level_face
        source,rotation=auto_level_face(source,src_box)
        emit_progress(progress_dir,"Eye-line preparation: "+rotation["status"],
                      8,source,src_box)
    obstruction={"glasses":"model-unavailable","bangs":"model-unavailable",
                 "piercings":"unsupported-no-detector"}
    if face_parser_model is not None:
        from face_obstruction_cleanup import clean_visible_obstructions
        source,obstruction=clean_visible_obstructions(
            source,src_box,face_parser_model)
        emit_progress(progress_dir,"Accessory and fringe preprocessing: "+
                      obstruction["glasses"]+", "+obstruction["bangs"],
                      9,source,src_box)
    expression = {"applied": False, "status": "not-requested",
                  "note": "Expression geometry was not changed"}
    # Source expressions are relaxed *before* skin-base choice and alignment
    # so the result uses a single processed reference throughout. This is a
    # limited, class-mask-based mouth corner correction (NOT full generative
    # neutralization). A missing model leaves the source unmodified.
    if face_parser_model is not None:
        from expression_neutralizer import neutralize_mild_expression
        source, expression = neutralize_mild_expression(
            source, src_box, face_parser_model)
        emit_progress(progress_dir, "Conservative expression preparation: " +
                      expression["status"], 10, source, src_box)
    auto_match = None
    if auto_template_dir is not None:
        chosen, auto_match = select_best_skin_base(source, src_box,
                                                   auto_template_dir, template_gender)
        target = chosen.resolve()
        sidecar = chosen.with_suffix(".anchors.json").resolve()
    template = load_rgb(target)
    if template.shape[0] < 256 or template.shape[1] < 256:
        raise ValueError("Selected template is too small")
    emit_progress(progress_dir, "Source face detected", 20, source, src_box)
    target_box, mode = locate_target(template, target)
    emit_progress(progress_dir, "Selected " + target.stem + " template inspected", 40, template, target_box)
    # Work at fixed WWE export dimensions; source/template geometries scaled.
    height, width = template.shape[:2]
    scaled_target = (round(target_box[0]*SIZE/width), round(target_box[1]*SIZE/height),
                     round(target_box[2]*SIZE/width), round(target_box[3]*SIZE/height))
    from texture_quality import resize_uv_template,source_quality_report
    scaled_template = resize_uv_template(template,SIZE)
    # Remove visible ear details from the realistic UV base without touching
    # original PNGs or the independent gray morph library. A missing parser
    # never triggers a guessed or fabricated cleanup.
    ear_cleanup={"applied":False,"status":"model-unavailable","pixels":0}
    if face_parser_model is not None:
        from template_cleanup import remove_template_ears
        scaled_template,ear_cleanup = remove_template_ears(
            scaled_template,scaled_target,face_parser_model)
    target_info = json.loads(sidecar.read_text(encoding="utf-8")) if sidecar.exists() else {}
    matched_template = match_template_skin(source, scaled_template, src_box, scaled_target)
    emit_progress(progress_dir, "Under-skin auto-matched to reference cheeks", 60, matched_template)
    if source_sidecar.exists() and "landmarks" in target_info:
        source_points = read_landmarks(source_sidecar, source.shape)
        target_points = read_landmarks(sidecar, scaled_template.shape)
        detail_mask = None
        if face_parser_model is not None:
            from face_parsing_backend import make_face_detail_mask
            detail_mask = make_face_detail_mask(source, src_box, face_parser_model)
            preview = np.repeat((detail_mask*255).astype(np.uint8)[:,:,None],3,axis=2)
            emit_progress(progress_dir, "Hair/neck segmentation completed", 70, preview)
        rendered = landmark_composite(source, matched_template, source_points, target_points,
                                      scaled_target, segmented_mask=detail_mask)
        mode = ("ONNX face parsing and calibrated landmarks" if detail_mask is not None
                else "five-point calibrated alignment")
    elif source_sidecar.exists() or "landmarks" in target_info:
        raise ValueError("Both source .landmarks.json and template .anchors.json must supply landmarks")
    elif face_parser_model is not None:
        from face_parsing_backend import make_face_detail_mask, masked_composite
        skin_mask = make_face_detail_mask(source, src_box, face_parser_model)
        mask_preview = np.stack([skin_mask*255]*3, axis=2).astype(np.uint8)
        emit_progress(progress_dir, "Hair/neck segmentation completed", 70, mask_preview)
        rendered = masked_composite(source, matched_template, src_box, scaled_target, skin_mask)
        mode = "ONNX face parsing and rectangle alignment"
    else:
        rendered = composite(source, matched_template, src_box, scaled_target)
    emit_progress(progress_dir, "Face aligned and blended onto template", 80, rendered)
    destination.parent.mkdir(parents=True, exist_ok=True)
    # Do not create a partially written file on failure.
    temporary = destination.with_name(destination.stem + ".tmp.png")
    try:
        Image.fromarray(rendered).save(temporary, "PNG",compress_level=6)
        temporary.replace(destination)
        emit_progress(progress_dir, "820 x 820 face texture exported", 100, rendered)
    finally:
        temporary.unlink(missing_ok=True)
    result = {"output": str(destination), "source_face_rect": src_box,
              "template_face_rect": scaled_target, "template_mode": mode,
              "selected_template": str(target), "auto_template": auto_match,
              "hair_neck_removed": bool(face_parser_model is not None and mode.startswith("ONNX")),
              "expression_preparation": expression,
              "photo_auto_rotation": rotation,
              "texture_quality": source_quality_report(src_box,scaled_target),
              "obstruction_cleanup": obstruction,
              "template_ear_cleanup": ear_cleanup,
              "size": [SIZE, SIZE],
              "warning": (("Five-point calibration used. " if mode == "five-point calibrated alignment" else "Face-rectangle mapping is not eye/nose/mouth landmark calibration. ") + 
                          "Skin underlayer auto-matched from cheek samples (not generative inpainting). Inspect in WWE 2K26; 3D accessories require separate assets. "
                          "SmartAdapt inference is not enabled.")}
    if report:
        report_path = Path(report).resolve()
        if report_path in (original, target, sidecar, destination):
            raise ValueError("Report path conflicts with an input or output")
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--photo", required=True)
    parser.add_argument("--template", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--report")
    parser.add_argument("--progress-dir", help="Optional live stage previews for CAWForge GUI")
    parser.add_argument("--auto-template-dir", help="Use closest of installed F1-F5/M1-M5 skin bases")
    parser.add_argument("--template-gender", choices=["F","M"], help="Chosen F/M library for automatic skin-base selection")
    parser.add_argument("--face-parser-model", help="Compatible 19-class ONNX face parser; required for actual hair/neck removal")
    args = parser.parse_args()
    try:
        print(json.dumps(generate(args.photo, args.template, args.output, args.report,
                                  args.progress_dir, args.auto_template_dir,
                                  args.template_gender, args.face_parser_model)))
    except (ValueError, RuntimeError, OSError, cv2.error) as exc:
        parser.exit(1, "Face scan failed: " + str(exc) + "\n")


if __name__ == "__main__":
    main()
