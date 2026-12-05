"""Deterministic template-face coverage transforms for CAWForge.

The final 820x820 UV template remains fixed. The reference face is scaled
and translated to occupy its calibrated face rectangle, never stretched to
the entire UV canvas. A segmentation mask can supply more accurate visible
face bounds than OpenCV's coarse detector rectangle.
"""
import numpy as np
import cv2


def face_fit_transform(source_rect, target_rect, mask=None, *, source_shape=None):
    """Return a 2x3 float32 affine transform and selected source face bounds.

    Uses robust visible-skin bounds when present; limits the model-derived
    fit to the detector neighbourhood so background/hair cannot set the
    scale. Fails rather than mapping an implausibly small face to the UV.
    """
    sx, sy, sw, sh = (float(v) for v in source_rect)
    tx, ty, tw, th = (float(v) for v in target_rect)
    if min(sw, sh, tw, th) < 48:
        raise ValueError("Source or template face area too small to fit")
    x, y, w, h = sx, sy, sw, sh
    if mask is not None:
        if source_shape is not None and mask.shape != tuple(source_shape[:2]):
            raise ValueError("Face mask does not match photo dimensions")
        if mask.ndim != 2:
            raise ValueError("Face mask must be a 2D array")
        height, width = mask.shape
        x0 = max(0, int(sx - sw * .12))
        y0 = max(0, int(sy - sh * .15))
        x1 = min(width, int(sx + sw * 1.12))
        y1 = min(height, int(sy + sh * 1.10))
        crop = mask[y0:y1, x0:x1]
        row, col = np.where(crop > .5)
        if len(col) > max(150, sw * sh * .10):
            lo_x, hi_x = np.percentile(col, [1, 99])
            lo_y, hi_y = np.percentile(row, [1, 99])
            visible_w = hi_x-lo_x
            visible_h = hi_y-lo_y
            # Accept only credible face geometry. If the segmentation is
            # incomplete keep the detector fit rather than overscaling.
            if (.55*sw <= visible_w <= 1.20*sw and
                    .52*sh <= visible_h <= 1.28*sh):
                x = float(x0 + lo_x)
                y = float(y0 + lo_y)
                w = float(visible_w)
                h = float(visible_h)

    # Preserve facial proportions. Independent X/Y scaling distorted lips,
    # cheeks, eyebrows and eyes on mismatched UV face rectangles.
    # Fit the full visible face inside the calibrated UV facial region;
    # leave uncovered areas to the already matched underlying skin.
    scale = min(tw / w, th / h)
    face_center_x, face_center_y = x + w/2., y + h/2.
    target_center_x, target_center_y = tx + tw/2., ty + th/2.
    transform = np.array([[scale, 0., target_center_x - face_center_x*scale],
                          [0., scale, target_center_y - face_center_y*scale]],
                         dtype=np.float32)
    return transform, (x, y, w, h)


def warp_photo_and_mask(source, template_shape, transform, mask=None):
    """Warp the full face, keeping all pixels outside the photo footprint out."""
    height, width = template_shape[:2]
    warped = cv2.warpAffine(source, transform, (width, height),
                            flags=cv2.INTER_CUBIC,
                            borderMode=cv2.BORDER_REFLECT_101)
    valid = cv2.warpAffine(np.ones(source.shape[:2], np.float32),
                           transform, (width, height), flags=cv2.INTER_LINEAR,
                           borderMode=cv2.BORDER_CONSTANT)
    if mask is not None:
        coverage = cv2.warpAffine(mask.astype(np.float32), transform,
                                  (width, height), flags=cv2.INTER_LINEAR,
                                  borderMode=cv2.BORDER_CONSTANT)
        valid *= np.clip(coverage, 0, 1)
    return warped, np.clip(valid, 0, 1)
