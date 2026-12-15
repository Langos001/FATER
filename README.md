# FATER (Fast Technical Render)

A Blender 5.3+ add-on for rendering model presentations in a separate studio while preserving the original scene.

## Quick start

1. Download the `FATER_*.zip` asset from the [latest release](https://github.com/Magyarman/FATER/releases/latest) and use **Install from Disk** in Blender Preferences. Keep the ZIP intact.
2. Select your model, press **N** in the 3D Viewport and open **FATER**.
3. Choose Studio, Indoor or Outdoor. Preview and adjust the camera and lighting as needed.
4. Choose an output folder and passes, then render the current frame or the animation.

Available passes include Combined, Clay, Wireframe, Viewport, Metallic, Roughness, Normal and UV. **Video from sequence** creates a silent H.264 video in each pass folder's `_video` subfolder.

## Source

The extension lives in `model_pass_studio`. Package its Python files, binary animation assets and manifest at the ZIP root. The two top-level Python scripts generate the father animations using Pillow.

License: GPL-3.0-or-later
