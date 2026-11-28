# Neutral-detail face scan trial (experimental branch)

This prototype is separate from the current CAWForge Face Texture button and is **not** a verified SmartAdapt integration. SmartAdapt source/API has not been identified, so no claim of SmartAdapt inference is made.

## Trial goals
- Natural neutral expression, mouth relaxed, front-facing head
- Soft, even neutral lighting with no dramatic shadow
- Natural skin color, high-frequency detail, and faithful facial structure
- Preserve visible braces, piercings, glasses, moles, scars and other defining details
- Respect WWE 2K26's calibrated face UV layout
- Retain a reference photo and flag low-quality inputs rather than fabricate facial details

## What is implemented
1. `neutral_face_reference.py`: mild nondestructive white balance and contrast only; no cropping, skin smoothing, face reconstruction or expression change. Requires `Pillow`.
2. `qwen_backend.py --neutral-scan`: adds a detailed neutral-scan preservation prompt to a configured two-image ComfyUI Qwen workflow.
3. Tests `test_neutral_face_reference.py` and `test_qwen_backend.py` included in experimental Windows CI.

## Trial commands
```powershell
py -3 -m pip install Pillow
py -3 -m unittest -v test_neutral_face_reference test_qwen_backend
py -3 neutral_face_reference.py "C:\\Photos\\reference.jpg" "C:\\Photos\\neutral-reference.png" --report "C:\\Photos\\scan-report.json"
```

To use the Qwen preset, add `--neutral-scan` to your existing configured `qwen_backend.py` command, with the mandatory `--workflow`, `--input` (UV template), `--reference` (source portrait), `--input-node`, `--reference-node`, `--prompt-node`, `--prompt` and `--output` arguments.

## Known limits
- The neutralizer cannot change an expression. Neutral expression synthesis via Qwen is requested but may alter identity and must be reviewed; use a truly neutral reference for best fidelity.
- Repeated photo upscaling does not create genuine photographic detail that wasn't captured.
- A 820×820 texture is a UV export format, not a guarantee of full input detail preservation.
- This is not yet connected to the main face-generation button in the Windows GUI; no in-game WWE 2K26 test or verified ComfyUI generation has been performed.
- Braces and piercings may be 3D accessories, not facial UV texture features. Preserve/reference them separately rather than painting them onto the diffuse map.
- No actual SmartAdapt integration until a verified engine interface/source is available.
