# Install the replacement WWE face-base library

The five male and five female images were supplied in the user's file
`WWE Face Texture Templates.zip`. This repository intentionally does not
pretend that missing binary images are bundled in GitHub's build artifact.
Use the **CAWForge-Real-Face-Templates.zip** replacement pack provided
alongside the implementation, or install directly from the original ZIP:

```powershell
cd "C:\Users\Rich\Desktop\Games and Apps\CAW Forge"
py -3 install_uploaded_face_templates.py "C:\path\to\WWE Face Texture Templates.zip" --app-dir .
```

If Python lacks Pillow, install it first in the invoked Python environment
(`py -3 -m pip install Pillow`). Alternatively, merge the replacement
pack's `assets` directory into the folder containing CAWForge.exe.

Restart CAWForge. **Face Creator now shows five bases per library**,
corresponding to the user-supplied `Skin Templates.txt`, and the
legacy 20-slot gray-grid importer is no longer shown. The default is F1,
and the male/female selection updates the skin-base descriptions.
Old images are not destructively removed by the installer; overwritten
F1-F5/M1-M5 resources are backed up. Legacy F6-F20/M6-M20 files
may remain on disk but are no longer selected or indexed.

This supports the same target image in Face Creator, live Face Texture Studio,
matching and **Export Selected Template (No Photo)**. There is no
procedural gray fallback when a required reference file is absent.

The supplied PNGs are already 820×820, and the pack includes
`.anchors.json` files containing per-image **detected bounding rectangles**.
They are not calibrated five-point UV landmarks. This replacement does
not yet implement real hair/neck removal, automatic tone-matched
skin synthesis or identity-preserving inpainting.
