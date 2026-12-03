# CAWForge experimental — face texture quality and attire generation acceptance specification

Status: **implementation requirements, not a completed feature**. Maintain stable `main` untouched.
The current face scanner can detect a bounding rectangle and blend a source photo over a chosen image; that is not sufficient for WWE 2K26 UV-safe textures. The current "Offline Graphic Generator" is procedural pattern output, not a prompt-driven attire generation system.

## A. Face Texture Studio: remove hair and match exposed skin

### User workflow
1. Import a reference photo. Select an **uploaded WWE 2K26 face-scan UV template** or an installed F/M template.
2. Show the actual photo, face/skin/hair segmentation, skin-underlayer preview, UV alignment, blend, and final 820×820 PNG as **real completed stages**, not a simulated progress indicator.
3. Provide reversible toggles **Remove scalp/side hair** (default on), **Match underlying skin tone** (default on), and an adjustable blend/feather control. Keep eyebrows, eyelids, eyelashes, makeup, freckles, dimples, lips, nostrils and other defining features.
4. Export the 820×820 texture and (optionally) a side-by-side diagnostic PNG and alignment/skin-color metadata report. Do not overwrite originals.

### Implementation contract
- Hair removal requires **real image segmentation or inpainting**, not blurring a rectangular area, painting it flat, or automatically cropping away the forehead. The system must distinguish scalp/loose hair from eyebrows and eyelashes. If an adequate segmented mask cannot be produced, **stop with a clear error** and allow a manual mask correction; do not pretend that hair was removed.
- **Skin matching** should estimate representative facial skin samples from unobstructed cheek/forehead regions (exclude hair, eye makeup, lips, shadows, highlights). Match a skin-tone/undertone base to those samples, preserve texture and gradual shading, and avoid harsh UV seams. If meaningful skin samples cannot be found, show a blocking error or offer manual skin sampling.
- **UV alignment:** a supplied image alone does not guarantee eye/nose/mouth positions. Require validated target landmarks or explicit calibrated anchors for flattened UV templates lacking a detectable front-facing face. Auto-landmark inference requires a genuine landmark detector and measured reprojection checks; never claim it is calibrated merely because a face bounding box was found.
- Keep source image, template, landmark sidecars, masks and generated texture separate. Validate file types, size, path conflicts, and report failure without partial output.
- Preserve likeness: skin tone, eye placement, nose, lips, brows, freckles, expression, makeup and other recognizable details. Report when the input is oblique, low resolution, multiply faced, obscured, or incompatible.
- Do not mislabel OpenCV compositing as SmartAdapt image generation. Genuine inpainting/segmentation and identity-preserving image editing must be backed by a real model/runtime and must fail closed when unavailable.

### Acceptance checks
- Real reference photos with blonde/dark hair: scalp and side hair absent on UV export while eyebrows/lashes stay intact.
- Identity details remain visible and aligned; underlayer matches measured cheek skin rather than a generic brown/peach fill.
- No abrupt face oval, hair imprint, patchy tone, or foreign template skin color; 820×820 export displays correctly on a real WWE 2K26 CAW model.
- Out-of-focus, hair-obscured or poorly aligned photos return useful diagnostics, not a false-success texture.
- Unit tests for mask handling, representative-sample selection, tone continuity, anchor validation and atomic export; integration tests with real-photo fixtures and actual uploaded UV templates; human evaluation in-game before release.

## B. Attire / graphics generator: generate real usable assets or remove misleading UI

### User workflow when a genuine backend exists
- Accept prompts about garment style, fabric, colors, patterns, logos, placements and front/back design.
- Output **separate top, tights and waistband** textures, each using a supplied, documented garment UV layout, not a generic flat rectangle.
- Preserve correct front/back placement and provide export PNGs, previews and any necessary alpha/normal-mask layers supported by the actual target workflow.
- Keep generated colors/layout consistent with the prompt; support iterative edits without changing unrelated garment regions.
- Support safe asset naming and texture sizes driven by selected garment templates.

### Mandatory release gate
- A **genuine image-generation/editing backend** must receive the prompt and reference UV maps. The output must demonstrably depend on the semantic garment request, not a small library of stripes/plaid/stars.
- No claims of functional model generation without a connected backend and successful end-to-end tests.
- If a genuine attire backend is unavailable, **hide or clearly relabel** the current feature to **Basic Pattern/Graphic Maker (Procedural)**. Do not present it as an AI attire generator. No fake outputs or automatic striped fallback.
- Test unrelated prompts (e.g., asymmetric fire-themed gear, metallic geometric panels, embroidered floral tights) and verify distinctly appropriate top/tights/waistband outputs with correct UV placement; inspect on the in-game garments before promoting to production.

## Release gating / safety
- The *custom UV template* and *live stage preview* work already committed are separate from these new requirements.
- All new capabilities ship first on `experiment/smartadapt-face-scan-trial`. Keep existing stable `main` unchanged.
- Mark a feature complete only after green Windows compile + Python/Go tests + assembled downloadable bundle + independent manual in-game inspection.
- Missing model weights, runtimes, template calibration or artifacts must be surfaced as explicit setup/compatibility errors.
