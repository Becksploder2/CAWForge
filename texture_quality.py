"""820x820 lossless texture sampling helpers.

Preserve actual source detail, avoid low-quality interpolation on downsampling,
and never use fictional AI detail or an aggressive global sharpen filter.
"""
import cv2
import numpy as np

EXPORT_SIZE=820

def resize_uv_template(template, size=EXPORT_SIZE):
    if template.ndim!=3 or template.shape[2]!=3:
        raise ValueError("RGB UV template required")
    h,w=template.shape[:2]
    if min(h,w)<1:
        raise ValueError("UV template has invalid dimensions")
    if h==size and w==size:
        return template.copy()
    # Area averaging is antialiased for reduction; Lanczos retains detail
    # when enlarging without inventing new facial geometry.
    interpolation=cv2.INTER_AREA if max(size/w,size/h)<1 else cv2.INTER_LANCZOS4
    return cv2.resize(template,(size,size),interpolation=interpolation)

def warp_face_high_quality(source,matrix,output_shape):
    h,w=output_shape[:2]
    scale_x=float(np.hypot(matrix[0,0],matrix[1,0]))
    scale_y=float(np.hypot(matrix[0,1],matrix[1,1]))
    if not np.isfinite(matrix).all() or min(scale_x,scale_y)<=0:
        raise ValueError("Invalid face transform")
    # For downscaling, prefilter in SOURCE space before the affine warp.
    # Lanczos alone undersamples high-frequency pores/makeup on reduction.
    reduction=min(scale_x,scale_y)
    prepared=source
    transform=np.asarray(matrix,dtype=np.float64).copy()
    if reduction<.8:
        blur_sigma=min(3.5,max(.35,.45/reduction))
        prepared=cv2.GaussianBlur(source,(0,0),sigmaX=blur_sigma,sigmaY=blur_sigma)
    result=cv2.warpAffine(prepared,transform,(w,h),
                  flags=cv2.INTER_LANCZOS4,
                  borderMode=cv2.BORDER_REFLECT_101)
    return result

def source_quality_report(source_rect,target_rect):
    sw,sh=float(source_rect[2]),float(source_rect[3])
    tw,th=float(target_rect[2]),float(target_rect[3])
    effective=min(sw,sh)
    scale=min(tw/sw,th/sh) if min(sw,sh)>0 else 0.
    low=effective<240 or scale>2.0
    return {"size":[EXPORT_SIZE,EXPORT_SIZE],"format":"lossless-png",
            "source_face_width":round(sw),"source_face_height":round(sh),
            "estimated_scale":round(scale,3),
            "source_detail_warning":("Low source face resolution; export stays 820x820 but missing detail cannot be recovered"
                                     if low else "")}
