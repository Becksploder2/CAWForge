"""Conservative, automatic mouth-expression relaxation for CAWForge.

Uses the *actual* 19-class face-parsing model to locate lips (classes 11-13).
Only small raised/dropped mouth-corner differences are softened. No facial
identity synthesis, jaw reconstruction, teeth generation or promises of
fully neutral expressions. Returns an explicit diagnostic on every call.
"""
import cv2
import numpy as np

LIP_CLASSES = (11, 12, 13)


def neutralize_mild_expression(source, face_rect, model_path=None, *, labels=None):
    """Return (RGB image, diagnostic) without modifying the input array.

    labels is an optional full-resolution face-class map, useful in deterministic
    tests; otherwise the bundled 19-class model is required for detection.
    """
    if source.ndim != 3 or source.shape[2] != 3 or source.dtype != np.uint8:
        raise ValueError("Expression neutralizer requires an 8-bit RGB photograph")
    x,y,w,h = (int(v) for v in face_rect)
    diagnostic = {"applied": False, "method": "19-class mouth-parsing",
                  "status": "unchanged", "note": ""}
    if min(w,h)<90:
        diagnostic["note"]="Face too small for safe expression correction"
        return source.copy(),diagnostic
    if labels is None:
        if not model_path:
            diagnostic["note"]="No face-parsing model; expression has not been changed"
            return source.copy(),diagnostic
        from face_parsing_backend import _run_face_parser
        labels = _run_face_parser(source, model_path, face_rect=face_rect)
    if labels.shape != source.shape[:2]:
        raise ValueError("Expression parsing mask dimensions do not match photo")
    lip = np.isin(labels,LIP_CLASSES)
    region=np.zeros_like(lip)
    region[max(0,y+int(.44*h)):min(lip.shape[0],y+int(1.13*h)),
           max(0,x):min(lip.shape[1],x+w)]=True
    yy,xx=np.nonzero(lip&region)
    if len(xx)<max(35,w*h*.0012):
        diagnostic["note"]="Mouth anatomy not confidently detected; original expression preserved"
        return source.copy(),diagnostic
    left,right=np.percentile(xx,[3,97])
    top,bottom=np.percentile(yy,[3,97])
    mouth_w=right-left
    if mouth_w<.15*w or mouth_w>.85*w or bottom-top>.20*h:
        diagnostic["note"]="Large/open or unclear mouth expression; use a neutral frontal photo"
        return source.copy(),diagnostic

    # Compare the center of the lip contour with the corners, rather than
    # trying to synthesize missing mouth/teeth detail.
    def center_line(lo,hi):
        subset=yy[(xx>=lo)&(xx<=hi)]
        return float(np.median(subset)) if len(subset)>5 else None
    mid=center_line(left+.40*mouth_w,left+.60*mouth_w)
    l=center_line(left,left+.17*mouth_w)
    r=center_line(right-.17*mouth_w,right)
    if mid is None or l is None or r is None:
        diagnostic["note"]="Mouth corners could not be localized reliably"
        return source.copy(),diagnostic

    # Avoid modifying near-neutral photos; never warp mouth anatomy by more
    # than 3.5% of face height, even if the measured expression is extreme.
    left_shift=np.clip((mid-l)*.70,-.035*h,.035*h)
    right_shift=np.clip((mid-r)*.70,-.035*h,.035*h)
    if max(abs(left_shift),abs(right_shift))<.009*h:
        diagnostic["status"]="already-near-neutral"
        diagnostic["note"]="Mouth corners already nearly level; no geometry changed"
        return source.copy(),diagnostic

    cx0=max(0,int(left-.21*w));cx1=min(source.shape[1],int(right+.21*w)+1)
    cy0=max(0,int(top-.17*h));cy1=min(source.shape[0],int(bottom+.17*h)+1)
    grid_y,grid_x=np.mgrid[cy0:cy1,cx0:cx1].astype(np.float32)
    sig_x=max(5.0,.17*mouth_w)
    sig_y=max(5.0,.13*h)
    influence_y=np.exp(-.5*((grid_y-mid)/sig_y)**2)
    influence_left=np.exp(-.5*((grid_x-left)/sig_x)**2)
    influence_right=np.exp(-.5*((grid_x-right)/sig_x)**2)
    # Inverse warp: sample from opposite of intended physical displacement.
    displacement=influence_y*(influence_left*left_shift+
                              influence_right*right_shift)
    # Fade the deformation completely to zero at all crop boundaries.
    # Otherwise even a correct local lip correction can create a faint
    # horizontal/vertical seam where the remapped patch meets the photo.
    edge=max(5.0,min(18.0,.07*h))
    taper_x=np.minimum(np.minimum(grid_x-cx0,cx1-1-grid_x)/edge,1.0)
    taper_y=np.minimum(np.minimum(grid_y-cy0,cy1-1-grid_y)/edge,1.0)
    taper=np.clip(taper_x,0,1)*np.clip(taper_y,0,1)
    taper=taper*taper*(3-2*taper)
    displacement*=taper
    # Clamp sampling to the source image, not the local patch, to prevent
    # visible straight-line patch seams.
    map_y=np.ascontiguousarray(np.clip(grid_y-displacement,0,source.shape[0]-1).astype(np.float32))
    map_x=np.ascontiguousarray(grid_x.astype(np.float32))
    remapped=cv2.remap(source,map_x,map_y,interpolation=cv2.INTER_LINEAR,
                       borderMode=cv2.BORDER_REFLECT_101)
    result=source.copy()
    result[cy0:cy1,cx0:cx1]=remapped
    diagnostic.update(applied=True,status="mild-mouth-corners-relaxed",
                      note="Mouth corners softly leveled; this is not full AI neutral-expression synthesis",
                      left_shift_px=round(float(left_shift),2),
                      right_shift_px=round(float(right_shift),2))
    return result,diagnostic
