"""Conservative face roll correction for CAWForge texture import.

Uses local OpenCV eye detection to estimate in-plane tilt (roll). This does
not estimate 3D head yaw/pitch and never invents hidden facial features.
When the eyes are ambiguous the original image is preserved. Separately
calibrated landmark photos are left unchanged by the caller.
"""
import math
import cv2
import numpy as np


def eye_roll_degrees(eyes, face_rect):
    """Estimate credible signed roll from eye bounding boxes in photo coords.

    Positive roll means the eye on image-right is lower. OpenCV's positive
    counterclockwise rotation levels that line in image coordinates.
    """
    fx,fy,fw,fh = (float(v) for v in face_rect)
    candidates=[]
    for ex,ey,ew,eh in eyes:
        cx=float(ex)+float(ew)/2
        cy=float(ey)+float(eh)/2
        if not (fx+.08*fw <= cx <= fx+.92*fw and
                fy+.12*fh <= cy <= fy+.60*fh):
            continue
        if not (.06*fw <= ew <= .40*fw and .06*fh <= eh <= .40*fh):
            continue
        candidates.append((cx,cy,ew*eh))
    best=None
    for i,a in enumerate(candidates):
        for b in candidates[i+1:]:
            left,right=sorted((a,b),key=lambda q:q[0])
            dx=right[0]-left[0]
            dy=right[1]-left[1]
            if not (.26*fw <= dx <= .78*fw and abs(dy) <= .16*fh):
                continue
            angle=math.degrees(math.atan2(dy,dx))
            if abs(angle)>12:
                continue
            midx=(left[0]+right[0])/2
            score=(abs(midx-(fx+fw/2))/fw+
                   abs(left[1]-right[1])/fh*.2+
                   abs(dx/fw-.46)*.2)
            if best is None or score < best[0]:
                best=(score,angle)
    return None if best is None else float(best[1])


def auto_level_face(source,face_rect,*,eye_detector=None):
    """Return a leveled RGB copy and truthful rotation diagnostics."""
    report={"applied":False,"degrees":0.0,"status":"unchanged"}
    if source.dtype != np.uint8 or source.ndim!=3 or source.shape[2]!=3:
        raise ValueError("Face rotation requires RGB uint8 source photo")
    x,y,w,h=map(int,face_rect)
    if min(w,h)<90:
        report["status"]="face-too-small"
        return source.copy(),report
    if eye_detector is None:
        eye_xml=cv2.data.haarcascades+"haarcascade_eye.xml"
        eye_detector=cv2.CascadeClassifier(eye_xml)
        if eye_detector.empty():
            report["status"]="eye-detector-unavailable"
            return source.copy(),report
    x0=max(0,x);y0=max(0,y)
    x1=min(source.shape[1],x+w);y1=min(source.shape[0],y+int(h*.64))
    if x1<=x0 or y1<=y0:
        report["status"]="invalid-face-region"
        return source.copy(),report
    gray=cv2.cvtColor(source[y0:y1,x0:x1],cv2.COLOR_RGB2GRAY)
    local=eye_detector.detectMultiScale(cv2.equalizeHist(gray),
                    scaleFactor=1.08,minNeighbors=5,
                    minSize=(max(12,w//12),max(12,h//12)))
    eyes=[(int(a+x0),int(b+y0),int(c),int(d)) for a,b,c,d in local]
    angle=eye_roll_degrees(eyes,face_rect)
    if angle is None:
        report["status"]="eyes-not-confident"
        return source.copy(),report
    if abs(angle)<.8:
        report["status"]="already-level"
        return source.copy(),report
    cx,cy=x+w/2.,y+h/2.
    matrix=cv2.getRotationMatrix2D((cx,cy),angle,1.0)
    leveled=cv2.warpAffine(source,matrix,
             (source.shape[1],source.shape[0]),
             flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101)
    report.update(applied=True,degrees=round(angle,2),status="eyes-leveled")
    return leveled,report
