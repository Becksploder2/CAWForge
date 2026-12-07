"""Conservative accessories and fringe cleanup using the bundled 19-class face parser.

Only segmented glasses (class 6) and small hair incursions (class 17)
can be locally retouched without inventing face anatomy. Piercings have
no class in this parser and cannot be reliably detected/removed.
This is not generative face reconstruction.
"""
import cv2
import numpy as np


def clean_visible_obstructions(source, face_rect, model_path=None, *, labels=None):
    if source.dtype != np.uint8 or source.ndim!=3 or source.shape[2]!=3:
        raise ValueError("Face cleanup expects RGB uint8 input")
    result=source.copy()
    report={"glasses":"not-detected","bangs":"not-detected",
            "piercings":"unsupported-no-detector",
            "neutral_expression":"handled-separately"}
    if labels is None:
        if model_path is None:
            report["glasses"]=report["bangs"]="model-unavailable"
            return result,report
        from face_parsing_backend import _run_face_parser
        labels=_run_face_parser(source,model_path,face_rect=face_rect)
    if labels.shape != source.shape[:2]:
        raise ValueError("Face cleanup class map must match photo")
    x,y,w,h=map(int,face_rect)
    H,W=labels.shape
    def roi(rx0,ry0,rx1,ry1):
        region=np.zeros((H,W),np.uint8)
        a=max(0,int(x+w*rx0));b=max(0,int(y+h*ry0))
        c=min(W,int(x+w*rx1));d=min(H,int(y+h*ry1))
        if c>a and d>b:region[b:d,a:c]=1
        return region
    # Limited inpainting only for thin glasses frames classified as eye_g;
    # broad sunglasses/occluded eyes cannot be reconstructed faithfully.
    glasses=((labels==6).astype(np.uint8)*roi(.08,.18,.92,.63))
    n=int(np.count_nonzero(glasses))
    if n>max(12,int(w*h*.0002)):
        if n>int(w*h*.035):
            report["glasses"]="too-much-occlusion-review-needed"
        else:
            glasses=cv2.dilate(glasses,cv2.getStructuringElement(
                cv2.MORPH_ELLIPSE,(5,5)),iterations=1)
            bgr=cv2.cvtColor(result,cv2.COLOR_RGB2BGR)
            result=cv2.cvtColor(cv2.inpaint(bgr,glasses,3,cv2.INPAINT_TELEA),
                                cv2.COLOR_BGR2RGB)
            report["glasses"]="local-inpaint-applied"
    # Hair overlapping forehead only. Very large bangs cover missing facial
    # content; do not hallucinate that skin. Thin isolated strands are safe
    # for local interpolation provided some existing forehead skin remains.
    forehead=roi(.16,.02,.84,.34)
    hair=((labels==17).astype(np.uint8)*forehead)
    n=int(np.count_nonzero(hair))
    area=max(1,int(np.count_nonzero(forehead)))
    if n>max(12,int(area*.004)):
        if n>area*.13:
            report["bangs"]="too-much-occlusion-review-needed"
        else:
            hair=cv2.dilate(hair,cv2.getStructuringElement(
                cv2.MORPH_ELLIPSE,(5,5)),iterations=1)
            result=cv2.cvtColor(cv2.inpaint(cv2.cvtColor(result,cv2.COLOR_RGB2BGR),
                                             hair,4,cv2.INPAINT_TELEA),
                                cv2.COLOR_BGR2RGB)
            report["bangs"]="thin-strands-inpainted"
    return result,report
