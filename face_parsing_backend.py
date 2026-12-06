"""Optional genuine face-parsing backend for CAWForge.

Requires a locally installed compatible ONNX face-parsing network and onnxruntime.
Contract: RGB 512x512 ImageNet-normalized NCHW input, output logits NCHW
with 19 BiSeNet-style face-parsing classes. A missing/incompatible model fails.
No fabricated hair-removal fallback.
"""
from pathlib import Path
import cv2
import numpy as np

# Keep facial features but never copy source ear skin/rings into the UV.
# Ear classes (7,8,9) are handled independently on the template skin base.
FACE_CLASSES = tuple(i for i in range(1,14) if i not in (7,8,9))
HAIR_CLASS = 17
NECK_CLASSES = (14, 15)


def _run_face_parser(image, model_path, session_factory=None, face_rect=None):
    model = Path(model_path)
    if not model.is_file():
        raise RuntimeError("Hair/neck removal requires an installed ONNX face-parsing model; choose a compatible face_parsing.onnx or turn off removal.")
    if session_factory is None:
        try:
            import onnxruntime as ort
        except ImportError as exc:
            raise RuntimeError("Install onnxruntime in the CAWForge face-scanner Python environment to enable genuine hair/neck segmentation") from exc
        session_factory = lambda p: ort.InferenceSession(str(p), providers=["CPUExecutionProvider"])
    session = session_factory(model)
    inputs = session.get_inputs()
    if len(inputs) != 1:
        raise RuntimeError("Unsupported face parser: expected one image input")
    shape = inputs[0].shape
    if len(shape) != 4 or (isinstance(shape[1], int) and shape[1] != 3):
        raise RuntimeError("Unsupported face parser: expected NCHW RGB input")
    height, width = image.shape[:2]
    # The scanner's face is often off-center or small. Parse a face-centered
    # crop instead of reducing the entire photograph to 512x512.
    # Caller supplies the rough detected box; default to full image only
    # when running the raw helper directly.
    if face_rect is None:
        crop_x0,crop_y0,crop_x1,crop_y1 = 0,0,width,height
    else:
        fx,fy,fw,fh = face_rect
        crop_x0=max(0,round(fx-fw*.35))
        crop_y0=max(0,round(fy-fh*.40))
        crop_x1=min(width,round(fx+fw*1.35))
        crop_y1=min(height,round(fy+fh*1.30))
    crop=image[crop_y0:crop_y1,crop_x0:crop_x1]
    if crop.size == 0:
        raise ValueError("Invalid face crop for segmentation")
    resized = cv2.resize(crop, (512, 512), interpolation=cv2.INTER_AREA)
    data = resized.astype(np.float32) / 255.0
    data = (data - np.array([.485,.456,.406],np.float32)) / np.array([.229,.224,.225],np.float32)
    data = data.transpose(2, 0, 1)[None, ...]
    outputs = session.run(None, {inputs[0].name: data})
    if not outputs:
        raise RuntimeError("Face parser returned no output")
    logits = np.asarray(outputs[0])
    if logits.ndim != 4 or logits.shape[0] != 1 or logits.shape[1] != 19:
        raise RuntimeError("Unsupported face parser output: expected 19-channel [1,19,H,W] logits")
    classes = np.argmax(logits[0], axis=0).astype(np.uint8)
    restored=cv2.resize(classes,(crop_x1-crop_x0,crop_y1-crop_y0),
                         interpolation=cv2.INTER_NEAREST)
    full=np.zeros((height,width),np.uint8)
    full[crop_y0:crop_y1,crop_x0:crop_x1]=restored
    return full


def make_face_detail_mask(source, face_rect, model_path, session_factory=None):
    """Return a real class-segmented foreground mask, excluding hair and neck.

    Fail closed if model predicts too little facial anatomy, or its labels do
    not overlap the OpenCV-detected face. Forehead/ear edges are feathered.
    """
    classes = _run_face_parser(source, model_path, session_factory=session_factory, face_rect=face_rect)
    x, y, w, h = (int(v) for v in face_rect)
    region = np.zeros(classes.shape, np.uint8)
    pad = round(w * .08)
    x0, y0 = max(0, x-pad), max(0, y-pad)
    x1 = min(classes.shape[1], x+w+pad)
    # Haar's box already covers the chin on a frontal face. The previous
    # 12%-of-height extension below the chin admitted collars, colored
    # accessories, neck and background when segmentation mislabeled them.
    # Allow a narrow 2% margin for detector rounding, not an extra neck band.
    y1 = min(classes.shape[0], y+h+max(2,round(h*.02)))
    region[y0:y1, x0:x1] = 1
    keep = (np.isin(classes, FACE_CLASSES) & (region > 0)).astype(np.float32)
    if keep.sum() < max(100, w*h*.15):
        raise ValueError("Face parser could not confidently isolate facial details. No texture exported.")
    # The face parser can return disconnected noise. Keep anatomy near center.
    count, components, stats, _ = cv2.connectedComponentsWithStats(keep.astype(np.uint8), 8)
    if count <= 1:
        raise ValueError("Face parser did not produce a connected facial region")
    main = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    skin_main = (components == main)
    # Brows, eyelids, eyes, nose and lips can be disconnected from the
    # skin component. Preserve those class-labelled pixels separately,
    # but only inside the detected facial rectangle (not loose hair).
    detail_classes = np.isin(classes, [2,3,4,5,6,10,11,12,13])
    details = detail_classes & (region > 0)
    keep = (skin_main | details).astype(np.float32)
    # Near-boundary smoothing only, not an ellipse pasted over hair.
    keep = cv2.GaussianBlur(keep, (0,0), sigmaX=2.0, sigmaY=2.0)
    return np.clip(keep, 0, 1)


def soften_face_cutout_edge(coverage, target_width):
    """Erase fringe pixels and fade the silhouette without blurring face RGB.

    Uses distance inside a real/ellipse foreground mask so the pasted image
    becomes fully transparent at its outermost edge; interior facial detail
    remains at full strength. Produces no halo outside the segmentation.
    """
    alpha=np.clip(np.asarray(coverage,dtype=np.float32),0,1)
    if alpha.ndim!=2:
        raise ValueError("Face coverage must be two-dimensional")
    interior=(alpha>.35).astype(np.uint8)
    if not interior.any():
        return np.zeros_like(alpha)
    distance=cv2.distanceTransform(interior,cv2.DIST_L2,5)
    # Remove a narrow fringe first, then make a gradual, natural UV skin fade.
    inset=max(1.0,min(5.0,float(target_width)*.006))
    fade=max(8.0,min(38.0,float(target_width)*.070))
    strength=np.clip((distance-inset)/fade,0,1)
    strength=strength*strength*(3-2*strength)
    result=alpha*strength
    return np.clip(result,0,1)

def masked_composite(source, template, source_rect, target_rect, mask):
    """Affine-warp a genuine face-parser mask with the facial photo."""
    sx,sy,sw,sh = source_rect
    tx,ty,tw,th = target_rect
    if mask.shape != source.shape[:2]:
        raise ValueError("Face parser mask dimensions must match source photo")
    if min(sw,sh,tw,th) < 48:
        raise ValueError("Detected face region too small")
    # Fit the visible face skin to the full calibrated UV face area rather
    # than blindly scaling the coarse Haar detector rectangle. This moves
    # the photo, never the UV layout or the underlying template features.
    from face_fit_geometry import face_fit_transform, warp_photo_and_mask
    matrix, fitted_rect = face_fit_transform(
        source_rect,target_rect,mask,source_shape=source.shape)
    warped, coverage = warp_photo_and_mask(
        source,template.shape,matrix,mask)
    # Remove the photo cutout edge; leave the center fully detailed.
    coverage=soften_face_cutout_edge(coverage,tw)
    output = warped.astype(np.float32)*coverage[:,:,None] + template.astype(np.float32)*(1-coverage[:,:,None])
    return np.clip(np.rint(output),0,255).astype(np.uint8)
