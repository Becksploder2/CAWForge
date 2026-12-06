"""Non-destructive cleanup of ear details from realistic face UV bases.

Input: full-color user UV template only; original image never overwritten.
A real 19-class ONNX face parser locates ear classes (7, 8, 9).
For images where the parser cannot identify ears, no pixels are invented:
the export remains unchanged and the report says so. Gray morph references
are outside this workflow.
"""
import cv2
import numpy as np

EAR_CLASSES=(7,8,9)

def remove_template_ears(template, target_rect, model_path=None, *, labels=None):
    """Return (cleaned RGB template, report), preserving original in memory."""
    if template.ndim!=3 or template.shape[2]!=3 or template.dtype!=np.uint8:
        raise ValueError("Ear cleanup requires RGB uint8 template")
    result=template.copy()
    report={"applied":False,"status":"unchanged","pixels":0}
    if labels is None:
        if not model_path:
            report["status"]="model-unavailable"
            return result,report
        from face_parsing_backend import _run_face_parser
        labels=_run_face_parser(template,model_path,face_rect=target_rect)
    if labels.shape!=template.shape[:2]:
        raise ValueError("Ear class map dimensions mismatch template")
    tx,ty,tw,th=(int(v) for v in target_rect)
    height,width=template.shape[:2]
    # Restrict modification to two lateral, head-height strips. Do not
    # accidentally inpaint eyebrow, nose, lips or the background UV corners.
    limits=np.zeros((height,width),np.uint8)
    top=max(0,ty-int(.16*th))
    bottom=min(height,ty+th+int(.15*th))
    left_end=max(0,min(width,tx+int(.17*tw)))
    right_start=max(0,min(width,tx+int(.83*tw)))
    limits[top:bottom,:left_end]=1
    limits[top:bottom,right_start:]=1
    ear=np.isin(labels,EAR_CLASSES).astype(np.uint8)*limits
    count=int(np.count_nonzero(ear))
    report["pixels"]=count
    # A few pixels are likely false-positive labels; do not retouch.
    if count<max(12,int(tw*th*.00015)):
        report["status"]="no-confident-ear-mask"
        return result,report
    # Inpaint slightly beyond the edge, using neighboring template skin.
    kernel=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(9,9))
    cleaned_mask=cv2.dilate(ear,kernel,iterations=2)
    # Only inpaint the connected regions around detected ears. Very large
    # unexpected regions indicate parser failure and must not be erased.
    if cv2.countNonZero(cleaned_mask)>tw*th*.28:
        report["status"]="ear-mask-too-large"
        return result,report
    bgr=cv2.cvtColor(template,cv2.COLOR_RGB2BGR)
    restored=cv2.inpaint(bgr,cleaned_mask,7,cv2.INPAINT_TELEA)
    result=cv2.cvtColor(restored,cv2.COLOR_BGR2RGB)
    report.update(applied=True,status="ear-details-neutralized")
    return result,report
