# CAWForge self-contained Windows installer — experimental build

The **single Setup EXE** installs:
- Native Windows `CAWForge_Studio_Windows.exe` application
- Frozen `face-scanner/face-scanner.exe`, with Python 3.11, OpenCV, Pillow,
  NumPy and ONNX Runtime bundled by PyInstaller; **no Python/pip on the user's PC**
- SHA-256-verified 19-class face parsing ONNX model
- The ten original user-supplied F1-F5 / M1-M5 820x820 WWE face templates,
  plus face-region sidecars
- Reference photo import, automatic template selection, cheek-tone matching,
  hair/neck semantic segmentation, staged preview and final PNG export
- Shortcuts and uninstall via Inno Setup

The installed folder contains multiple bundled binaries and assets: **one
installer EXE** is self-contained, but the main Go EXE isn't a single-file
copy of the full ML stack. This design is faster and more stable than
repeatedly unpacking ~100MB of runtime at every app launch.

## One prerequisite for making the actual installer

The actual ten original user-provided image files are **not in this GitHub
branch**. They were supplied in a conversation attachment. The executable
builder must never silently replace them with generic gray faces.

Download the supplied `CAWForge-Real-Face-Templates.zip` from the project
conversation, and in GitHub:
1. Open `Becksploder2/CAWForge`, switch to
   `experiment/smartadapt-face-scan-trial`.
2. Open/create folder **`release-assets`**, choose **Add file → Upload files**.
3. Upload ZIP under the exact filename:
   **`release-assets/CAWForge-Real-Face-Templates.zip`**.
4. Commit directly to the experimental branch, not `main`.

The ZIP must have SHA-256
`09bfd02e8e67aa84ea9aaa50b5e4813d324fafeae8969146dbe0e6867e38fae9`.
The release-packaging workflow triggers automatically on that ZIP commit.
Alternatively, a workflow_dispatch run can receive an HTTPS-hosted original
pack URL, verified against the same SHA.

See the workflow at `.github/workflows/offline-installer.yml`. Only after
the workflow passes all checks, download the GitHub Actions artifact named
**`CAWForge-Full-Offline-Installer-Experimental`**. It contains the single
`CAWForge-Studio-Experimental-Setup.exe`.

## Release gates

The packaging workflow verifies:
1. Go GUI compiles and unit tests pass
2. Python/scanner/face parsing regression tests pass
3. Frozen Python scanner launches on a clean Windows runner
4. ONNX model checksum and 19-class runtime compatibility match
5. Exactly ten user originals exist and all have 820x820 dimensions
6. A **real end-to-end scan** executes with the frozen scanner and model
7. Inno Setup produces a single self-contained Setup EXE
8. A silent install includes app, frozen scanner, model, templates and manifest
9. The installed frozen scanner runs without a system Python install

**Not a final public release yet:** The executable still needs a clean VM
test on a machine without Python/Visual C++ Redistributable, user photo and
in-game WWE 2K26 texture QA, packaging of complete third-party dependency
license notices, and rights verification for public redistribution of the
user-provided WWE template images. The separate optional ComfyUI-based
generative face editor and future true AI attire model are not included.
Those are outside the current offline face-scanning installer.

The installer defaults to per-user
`%LOCALAPPDATA%\\Programs\\CAWForge Studio`, avoiding UAC and permitting
template indexing. Stable `main` remains unchanged.
