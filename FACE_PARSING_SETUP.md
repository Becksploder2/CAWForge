# CAWForge face parsing setup (experimental)

**Auto-pick skin base** works with the ten replacement F1-F5/M1-M5 templates
and the standard local Python face scanner. You do not need an AI backend for
this color-distance recommendation; select the proper F/M template library,
import a frontal reference photograph and leave "Auto-pick skin base: ON".
Clicking a specific skin base switches it to manual override.

**Remove hair/neck (ONNX)** requires real face parsing. The experimental app
deliberately defaults it to **OFF until a real model has been installed**.
It must not claim to remove hair while using the older oval compositor.

## Enable hair/neck removal on Windows

**Simplest option:** after extracting `CAWForge-Windows-Test`, double-click
`Enable Hair Removal.cmd` once. It installs ONNX Runtime, downloads the
published ResNet18 model, verifies its GitHub release SHA-256, validates the
19-class ONNX input/output contract, and places it in
`assets/models/face_parsing.onnx`. Restart CAWForge. The removal toggle
should then start **ON**. This requires network access for installation.

The steps below are an alternative manual method:

1. Install CAWForge-Windows-Test (the full test artifact) in a new folder, and
   copy the ten reference images from the previously supplied
   CAWForge-Real-Face-Templates.zip into its assets/templates folders.
2. Install the Python face scanner dependencies with `setup_face_scanner.ps1`.
3. Install ONNX Runtime in the *same* scanner venv:
   ```powershell
   & ".\.face-scan-venv\Scripts\python.exe" -m pip install "onnxruntime>=1.17,<2"
   ```
4. Obtain a **19-class CelebAMask-HQ face-parsing ONNX model**, compatible with
   BiSeNet RGB normalized (ImageNet mean/std) 512x512 NCHW input and
   [1,19,H,W] logits output. One possible upstream project is:
   https://github.com/yakhyo/face-parsing/releases
   Review the model's licensing and instructions before using it. CAWForge
   does **not** currently ship the model, nor has a specific downloadable
   checkpoint been end-to-end verified in this build.
5. Place the model at `assets/models/face_parsing.onnx` beside the CAWForge
   executable and restart. Enable "Remove hair/neck (ONNX): ON".
6. Load reference photo, select F/M library, generate. The live preview
   shows detected face, chosen skin base, matched skin, segmentation mask,
   blend, and finished 820x820 texture.

**When you see a failure**, preserve the error message and do not use an
old "CompileOnly" build. For the source photo and any model masks, verify
you have rights to use them. Some hair strands, transparent regions, and
occluded eyebrows may still need retouching even when the model succeeds.

This is not a generative inpainting system. The model performs semantic
segmentation; base skin tone is matched with LAB cheek sampling. Full
face/eye/nose/mouth UV landmarks and in-game review are still required for
release-quality WWE 2K26 face textures.

The **Basic Pattern/Graphic Maker** remains procedural; it is not a genuine
prompt-driven attire generator.
