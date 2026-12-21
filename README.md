# FATER (Fast Technical Render)

Make a technical render fast, setup your own studio environment or pick one from the pre-made ones without changing the original scene. Avoid the tedious setup of a separate technical render environment, you can use the remaining time to be productive and focus on creating something amazing.

**Blender 5.3+** · [Illustrated guide for 1.16.6](Documentation.md) · [Changelog](CHANGELOG.md) | [All releases](https://github.com/Langos001/FATER/releases)

## Quick start

1. Download **FATER_1.25.0_universal.zip** or the ZIP for your operating system and processor from the [latest release](https://github.com/Langos001/FATER/releases/latest) and use **Install from Disk** in Blender Preferences. Keep the ZIP intact.
2. Press **N** in the 3D Viewport and open **FATER**. Fast mode, all visible models and the scene camera are enabled by default. Turn off **All visible models** to render only your selection.
3. Choose Studio, Indoor or Outdoor. Preview and adjust the camera and lighting as needed.
4. Choose an output folder and passes, then render the current frame or the animation.

Available passes include Combined, Clay, Wireframe, Viewport, Color, Metallic, Roughness, Normal and UV. **Video from sequence** creates a silent H.264 video in each pass folder's `_video` subfolder.

## FATER 1.25.0

The universal ZIP includes offline encoders for Windows x64, Linux x64 and ARM64, and macOS Apple Silicon. Install only one ZIP. The GitHub source archives do not include the executables. Hardware encoding depends on drivers and OS support. Blender provides a CPU fallback. Windows encoding was tested locally. Linux and macOS packages still need native runtime testing.

Use **Background** to apply a preset to all passes or override individual passes. **Use current scene as Studio** uses your camera, lights and world. Consecutive stills reuse a background Blender process for up to 60 seconds between renders.

## Source

The extension lives in `FATER`. To rebuild the ZIPs, copy the encoder executables from the matching universal release into the corresponding subfolders in `FATER/tools/` and run `python build_fater.py` with Python 3.11 or newer. The script checks the hashes recorded in the third-party notices. The two top-level Python scripts generate the father animations using Pillow.

License: GPL-3.0-or-later
