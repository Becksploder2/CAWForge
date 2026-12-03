# CAWForge: gray morph references and realistic face textures (separate libraries)

**Both libraries are retained and serve different purposes.** Never replace
original morphing templates with textured facial UV images. Stable `main`
is unchanged until the experimental build is verified.

## Gray morphing reference library: M1-M20 / F1-F20

Install the original gray screenshots/crops at:

```text
CAWForge/
  assets/
    morph-templates/
      Male/
        M1.png ... M20.png
      Female/
        F1.png ... F20.png
```

The **Morph Settings** tab uses only this directory for:
- 20-slot male/female reference selection;
- photo-to-gray-reference comparison;
- heuristic morph slider suggestions;
- morph sheet reference identification and preview.

The **Import Male Gray Grid** and **Import Female Gray Grid** buttons restore
the 5-row x 4-column cropped grid importer. A grid import writes to
`assets/morph-templates`, NEVER to the face UV texture library.
Use **Refresh Morph Library** to re-index after import.

The gray image files themselves are **not currently present in the GitHub
repository**, so the application does not fabricate them or replace the
originals with generic placeholders. If you still have your previous gray
templates, copy them into the paths above. The app does not overwrite
these files when importing or installing new skin-tone UV templates.

## Realistic Face Texture library: F1-F5 / M1-M5

The `Face Texture` tab uses independently selected skin-tone UV templates:

```text
CAWForge/
  assets/
    templates/
      Male/
        M1.png ... M5.png
        M1.anchors.json ... M5.anchors.json
      Female/
        F1.png ... F5.png
        F1.anchors.json ... F5.anchors.json
```

Face Texture Studio uses the supplied full-color reference template,
automatic skin matching, optional ONNX hair/neck segmentation, live stage
previews, and 820x820 export. A separate five-item **Manual face skin
base** dropdown applies only to texture generation. The **Auto-pick skin
base** toggle uses the same five-source UV library. Neither changes the
selected gray morph reference.

No-photo template export likewise exports a full-color F/M1-5 face UV
template, not a gray morphing reference.

## Upgrading from the old layout

Previous CAWForge versions stored gray and color references in overlapping
`assets/templates/Male` and `assets/templates/Female` paths. Some gray
files may still exist as `M6.png-M20.png`/`F6.png-F20.png` in those older
folders, or in prior version backups. **Do not blindly rename/copy
`assets/templates/F1.png-F5.png`**: those are now skin-tone UV images.
Restore gray F1-F5/M1-M5 from your original screenshots, original 5x4 grids,
or backups if available.

An experimental installer installs new UV images separately and leaves
pre-existing `assets/morph-templates` alone. It cannot embed gray images
that have not been provided for packaging.
