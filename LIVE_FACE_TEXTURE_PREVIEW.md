# CAWForge — Live Face Texture Preview (experimental)

The **Generate 820 x 820 Face Texture** button now exposes actual
processing milestones in the native Face Texture workspace:
- **20%:** a real detected source face, with its bounding box shown
- **40%:** the selected template and its detected/calibrated facial region
- **80%:** the actual blended result rendered onto the selected template
- **100%:** the successfully exported 820×820 PNG

The progress bar shows completed steps of the image processing pipeline.
These four percentages are **milestones, not elapsed-time predictions**.
Intermediate previews are written to a per-run folder under the user's
temporary `CAWForge-FaceProgress` directory using atomically published PNG
and `progress.json` state files. The app checks for updated stages while
the Python face scanner runs and refreshes its existing 320×320 preview.
Superseded preview conversions are discarded to avoid older frames
replacing the final result. No external server or streaming service is used.

The **Export Selected Template (No Photo)** mode skips image analysis and
continues to show the final template export; its progress bar marks
completion when the file is successfully created.

**Not SmartAdapt AI generation:** This is visualization of the existing
OpenCV-based face detection / template compositing pipeline. It does not
create new facial features or produce a genuine skin synthesis process.
If the selected template is not calibrated or if no face is detected,
the process still fails with the original meaningful error. An incorrect
UV map is not made correct by displaying its construction.

The test suite includes stage-event JSON/image emission and different
preview-file checks. The Windows workflow builds the GUI and runs Go and
Python tests, but a successful Windows Actions run and in-game WWE 2K26
verification are still required before treating this as a release.
