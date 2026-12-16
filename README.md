# FATER (Fast Technical Render)

Make a technical render fast, setup your own studio environment or pick one from the pre-made ones without changing the original scene. Avoid the tedious setup of a separate technical render environment, you can use the remaining time to be productive and focus on creating something amazing.

**Blender 5.3+** · [Documentation](Documentation.md) · [Changelog](CHANGELOG.md) | [Changelog](CHANGELOG.md) | [All releases](https://github.com/Langos001/FATER/releases)

## Quick start

1. Download the `FATER_*.zip` asset from the [latest release](https://github.com/Langos001/FATER/releases/latest) and use **Install from Disk** in Blender Preferences. Keep the ZIP intact.
2. Press **N** in the 3D Viewport and open **FATER**. Fast mode, all visible models and the scene camera are enabled by default. Turn off **All visible models** to render only your selection.
3. Choose Studio, Indoor or Outdoor. Preview and adjust the camera and lighting as needed.
4. Choose an output folder and passes, then render the current frame or the animation.

Available passes include Combined, Clay, Wireframe, Viewport, Color, Metallic, Roughness, Normal and UV. **Video from sequence** creates a silent H.264 video in each pass folder's `_video` subfolder.

## Source

The extension lives in `FATER`. Package its Python files, binary animation assets and manifest at the ZIP root. The two top-level Python scripts generate the father animations using Pillow.

License: GPL-3.0-or-later
