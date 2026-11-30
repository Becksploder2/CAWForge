# Face Texture Studio: use an installed UV template (experimental)

The normal **Generate 820 x 820 Face Texture** button now uses the **existing Male/Female template selector** at the top of CAWForge. Choose M1–M20 or F1–F20 before generating.

## Template lookup
The application searches `assets/templates/Male/M1.png` through `M20.png` or `assets/templates/Female/F1.png` through `F20.png`, with .jpg and .jpeg alternatives. It also checks the root of `assets/templates`. A missing template produces a clear error instead of silently generating a fabricated blank layout.

Output uses the selected image as a fixed 820×820 UV canvas, then overlays the photograph's central face region with feathered edges. Outside the overlay the original template pixels remain. The output filename includes the chosen template ID.

**Limitations:** This is a deliberately minimal template-backed replacement for the previous freeform oval/flat-skin generator. It does NOT detect the actual facial bounding box, perform landmark alignment, verify game UV coordinates, generate a true matching skin layer, or run SmartAdapt AI. A full-body or off-center photograph can still produce a bad result. Use a centered close-up frontal reference for this experimental build. UV likeness needs an actual WWE 2K26 test. Existing local AI option remains separate.

This work is on `experiment/smartadapt-face-scan-trial`, not main. Build/install only after successful Windows CI and back up current executable and reference images.
