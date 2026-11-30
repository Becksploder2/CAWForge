# Face Texture Studio — detector-backed template trial

This update **replaces the old centered-photo oval** for the standard Generate 820×820 Face Texture button.

## Using it on Windows
1. Download the successful `CAWForge-Windows-Test` artifact from the GitHub Actions run for the `experiment/smartadapt-face-scan-trial` branch (if CI succeeds). Extract the entire ZIP.
2. Keep your existing templates in `assets/templates/Female/F1.png` through `F20.png` or `assets/templates/Male/M1.png` through `M20.png` (JPG/JPEG also supported).
3. Install Python 3, open PowerShell in the extracted CAWForge folder and run `powershell -ExecutionPolicy Bypass -File .\\setup_face_scanner.ps1`. This creates an isolated `.face-scan-venv` next to CAWForge; no global package changes are needed.
4. Open CAWForge, choose **MALE** or **FEMALE**, select the numbered template (e.g. F10), import a frontal reference photo, then choose **Generate 820 x 820 Face Texture**.
5. Review the face texture preview and try it in WWE 2K26; the scanner does not alter your original photo or template.

## What it now does
- Detect the **largest visible face** in the original photograph even if it is off-center. Reject close-sized multiple faces and indistinct/small faces.
- Load the **selected installed template** instead of synthesizing a blank skin sheet.
- Detect the face location in that template or use a calibrated template sidecar.
- Map the reference's detected facial rectangle to the template facial rectangle with a feathered mask and preserve all pixels outside that region.
- Export an 820×820 PNG; report meaningful errors instead of silently falling back to a bad crop.
- Include offline geometry, error and end-to-end synthetic tests in Windows CI.

## Templates with flattened face UVs
OpenCV face detection works on frontal portraits and some front-facing template photos, **but often cannot detect a face in an unfolded UV map**. For those templates supply a sidecar `F10.anchors.json` next to `F10.png` (or the chosen M/F template). Format:

```json
{ "face_rect": [0.23, 0.17, 0.53, 0.61] }
```

**Those numbers are only an example, not calibrated coordinates.** The four values are normalized left, top, width, and height of the face region on the user's actual template. Incorrect values create bad alignments. Each template should get its own verified coordinates. The scan fails with a sidecar instruction if template face detection cannot run.

## Limits and release gate
- The compositor aligns face **rectangles**, not calibrated eyes/nose/mouth landmarks; it is not a final game-ready UV guarantee.
- It does not recreate invisible features, hair or 3D accessories, or synthesize a truly matching skin layer in areas without face pixels.
- This is **not yet SmartAdapt inference**. SmartAdapt interface/source is still missing. Qwen is not required for this standard button.
- Face detection requires Python/OpenCV/Pillow/numpy on Windows. Missing dependencies cause explicit errors.
- The repository does **not** contain the user's F/M template image pack; users need to keep their existing folder.
- A Windows build, actual target UV alignment, and in-game testing are still required before merging into main.
