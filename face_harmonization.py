"""Conservative face-to-UV skin harmonization at the final export resolution.

The source face is already aligned to the 820x820 template. Correct only low-
frequency skin-color mismatch near the outer face. Protect the central face
and low-light facial features (eyes, brows, lips), retain original pores, and
leave all UV pixels outside the alpha mask untouched. No generative claims.
"""
import cv2
import numpy as np


def harmonize_aligned_face(warped, template, alpha, face_rect):
    """Return skin-harmonized RGB photo layer, leaving template compositing to caller.

    Both images must be equal-size RGB uint8 images, alpha is float 0..1.
    Modifies a copy of the warped photo, never the full UV skin template.
    """
    if warped.shape != template.shape or warped.ndim != 3 or warped.shape[2] != 3:
        raise ValueError("Harmonization needs same-size RGB face and template")
    if warped.dtype != np.uint8 or template.dtype != np.uint8:
        raise ValueError("Harmonization requires uint8 RGB")
    if alpha.shape != warped.shape[:2] or not np.isfinite(alpha).all():
        raise ValueError("Harmonization alpha dimensions or values are invalid")
    a = np.clip(alpha.astype(np.float32), 0., 1.)
    if not np.any(a > .2):
        return warped.copy()
    x,y,w,h=(float(v) for v in face_rect)
    if min(w,h)<48:
        raise ValueError("Invalid target face rectangle")
    yy,xx=np.indices(a.shape,dtype=np.float32)
    rx=(xx-(x+w*.5))/max(1.,w*.5)
    ry=(yy-(y+h*.5))/max(1.,h*.5)
    radius=np.sqrt(rx*rx+ry*ry)
    # Center (identity, eyes/nose/mouth) is wholly preserved. Color adaptation
    # increases gradually toward jaw, forehead and temples.
    boundary_weight=np.clip((radius-.36)/.48,0,1)
    boundary_weight=boundary_weight*boundary_weight*(3-2*boundary_weight)
    source_lab=cv2.cvtColor(warped,cv2.COLOR_RGB2LAB).astype(np.float32)
    target_lab=cv2.cvtColor(template,cv2.COLOR_RGB2LAB).astype(np.float32)
    # Only skinlike/high-alpha pixels inform the color adjustment. The dark
    # eye, eyebrow and nostril pixels must not drive correction or be retinted.
    skin=(source_lab[:,:,0]>65)&(target_lab[:,:,0]>65)
    ring=(a>.18)&(a<.92)&(radius>.50)&(radius<1.05)&skin
    if np.count_nonzero(ring)<max(60,int(w*h*.001)):
        return warped.copy()
    delta=np.median((target_lab-source_lab)[ring],axis=0)
    # Keep a moderate chroma/exposure adjustment; never flatten all shadows.
    delta=np.clip(delta,np.array([-28.,-20.,-20.]),
                        np.array([28.,20.,20.])).astype(np.float32)
    # Smooth skin eligibility protects dark features from a colored fringe.
    skin_weight=cv2.GaussianBlur(skin.astype(np.float32),(0,0),
                                 sigmaX=2.5,sigmaY=2.5)
    # The blurred skin-weight mask only softens the *skin* transition:
    # non-skin pixels remain untouched, including dark eyes/brows/lips.
    # A pure LAB round-trip can shift RGB channels by one value even at
    # zero strength, so copy original bytes back wherever no correction
    # is allowed, instead of trusting the converted zero-delta pixels.
    strength=boundary_weight*skin_weight*skin.astype(np.float32)*np.clip(a*2.0,0,1)
    adjusted=np.clip(source_lab+strength[:,:,None]*delta,0,255)
    corrected=cv2.cvtColor(np.rint(adjusted).astype(np.uint8),cv2.COLOR_LAB2RGB)
    corrected[strength<=1e-5]=warped[strength<=1e-5]
    return corrected


def composite_harmonized(warped,template,alpha,face_rect):
    """Compose corrected face with the existing smooth alpha, not hard edges."""
    face=harmonize_aligned_face(warped,template,alpha,face_rect)
    a=np.clip(alpha.astype(np.float32),0,1)
    output=face.astype(np.float32)*a[:,:,None]+template.astype(np.float32)*(1-a[:,:,None])
    return np.clip(np.rint(output),0,255).astype(np.uint8)
