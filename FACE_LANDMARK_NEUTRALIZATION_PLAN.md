# CAWForge — facial landmark and neutral-expression roadmap

## Decision
Integrate Google MediaPipe Face Landmarker *locally* as the landmark and
expression-measurement backend. Do **not** bring back ComfyUI or require an
online inference server.

Official documentation:
https://developers.google.com/edge/mediapipe/solutions/vision/face_landmarker

Model bundle (official Google storage, FP16):
https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task

The task reports 478 3D landmarks and 52 expression blendshape coefficients.
Download the model in GitHub Actions, pin its actual SHA-256 after a verified
download, validate runtime outputs on sample frontal photographs, and bundle
the model beside the frozen scanner. The user must never be asked to manually
install Python, the landmark model or another UI service.

## Required implementation stages
1. Install and freeze a compatible MediaPipe runtime on Windows alongside the
   existing OpenCV/ONNX runtime. Verify Python/PyInstaller/platform compatibility
   and distribution licensing prior to packaging.
2. Add a landmark analysis stage that returns actual image-space eye, brow,
   lip, nose, cheek and jaw positions and expression blendshapes. Detect and
   reject multiple/side-on/low-confidence faces. Log diagnostics, not photos.
3. Register landmarks to the UV template's calibrated control points; estimate
   robust geometry rather than the current face rectangle scale only.
4. Define an *identity-conserving neutral template* for relaxed lip corners,
   closed natural mouth, eyes and brows. Calculate bounded local displacement
   fields from measured landmarks/blendshapes, never blanket-retouch makeup or
   synthesize missing teeth or unseen anatomy.
5. Warp and blend with 19-class hair/neck segmentation and improved matching of
   skin palette across the complete UV base. Inspect output on user-supplied
   photos, then visually test inside WWE 2K26.
6. Make the UI default to 'Auto neutral expression' with honest per-export
   status: Applied / Already near neutral / Not confident — unchanged.
   Preserve original input, allow disable and compare before/after.
7. Add deterministic geometry tests, model-runtime smoke tests, PNG export
   verification and a clean Windows installation test. Only then publish.

## What exists today
- Real 19-class hair/neck ONNX segmentation.
- Small, conservative lip-corner adjustment using segmentation class labels.
- Automatic skin palette matching and template selection.
- **NOT** a general landmark-based neutral-expression conversion.
- The old neutral_face_reference.py only normalizes lighting and color.
- Original gray morph references stay separate from skin-tone face UV bases.

Do not claim true full automatic neutrality or final release until the runtime
is integrated, packaged and real-photo validated.
