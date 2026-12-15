# FATER user guide

**Fast Technical Render 1.9.1** for Blender 5.3 or later

[Installation](#installation) · [First render](#first-render) · [Studios](#studios) · [Passes](#passes) · [Animation and video](#animation-and-video) · [Troubleshooting](#troubleshooting)

## Installation

1. Open the [latest release](https://github.com/Magyarman/FATER/releases/latest). Under **Assets**, download the file named `FATER_<version>.zip`. Leave it zipped. GitHub's automatic source archives are for developers.
2. In Blender, open **Edit → Preferences → Add-ons**. Choose **Install from Disk** from the menu in the upper right and select the ZIP.
3. Check that **FATER (Fast Technical Render)** is enabled. Move the pointer over the 3D Viewport, press **N** and select the **FATER** tab.

## First render

For a quick topology review, try three images of the same pose.

1. **Subject** — Select your model in the viewport. For a character, select its armature to include the visible meshes bound to it. Enable **All visible models** to include the whole visible subject regardless of selection.
2. **Studio** — Keep **Studio** for the first render. FATER automatically frames a three-quarter view. Enable **Use scene camera** before opening the studio to start with your own composition.
3. **Passes** — Leave **Combined**, **Clay** and **Wireframe** enabled and turn off the others. All eight are enabled initially.
4. **Background** — Keep **Transparent background** enabled if you plan to place the images over a layout.
5. **Render Override** — Start with the default 64 samples. Raise **Samples** if the lit surfaces look grainy.
6. **Output** — Choose a folder or leave the field blank. FATER defaults to a `Presentation` folder beside your saved project, or in your home folder for an unsaved project.
7. Click **Render Current Frame**. When **PROCESS FINISHED** appears, click **Open Output**. Compare the three PNGs to review materials, shape and edge flow.

## Studios

Choose **Studio**, **Indoor** or **Outdoor** from the studio menu. Click **Show Studio** to inspect the separate preview scene. **Edit Studio** reopens an existing setup. Adjust the lights, camera and world there, then click **Return to Model** to continue working in the original scene.

| Goal | Control |
| --- | --- |
| Make a reusable variation | Click **+**, enter a name, choose a **Start from** template and confirm. Save your Blender project to retain it. |
| Switch environments | Open the studio menu and select another studio. |
| Discard studio edits | Click **Reset to** followed by the template name. This rebuilds the preview from that template and discards its custom adjustments. |
| Delete a custom studio | Select it and click the trash icon. The three built-in studios are protected. |

FATER uses the project's Cycles viewport denoising settings for rendered preview and render denoising settings for final Cycles renders. Check both the scene and view layer if render denoising is off. The UV layout is drawn separately.

## Passes

| Pass | What to look for |
| --- | --- |
| Combined | The finished model with materials and studio lighting. |
| Clay | Silhouette, proportions and surface transitions under neutral shading. |
| Wireframe | Edge flow and polygon density over the shaded model. |
| Viewport | A working view of the model. Toggle **Viewport grid and rig** to include those overlays. |
| Metallic | Which parts of the material read as metal. |
| Roughness | Changes in surface roughness across the model. |
| Normal | Normal detail from the material, shown in color. |
| UV | A 4096 × 4096 layout of the mesh's UVs, independent of camera framing. |

## Animation and video

1. Set the scene's frame range, frame step, resolution and frame rate. Use a frame step of **1** for a video that preserves the original timing.
2. Preview the framing at the extremes of the motion. Automatic framing stays fixed during animation.
3. Choose your passes and click **Render Animation**. FATER writes numbered PNGs to a separate folder for each pass.
4. Click **Video from sequence**. Choose the render folder containing the pass folders to encode them all, or choose one pass folder to encode just that pass.
5. Find the silent H.264 MP4 in each pass's `_video` folder. Encoding uses the scene's output dimensions and frame rate. The original PNGs remain available.

For example, a project named `Robot.blend` with two passes can produce this folder structure.

```text
Presentation/
  Robot_001/
    Combined/
      Robot_Combined_0001.png
      Robot_Combined_0002.png
      _video/
        Robot_Combined.mp4
    Clay/
      Robot_Clay_0001.png
      Robot_Clay_0002.png
      _video/
        Robot_Clay.mp4
```

Use **Cancel render** or **Cancel encoding** to stop a running job. Check that the frame sequence is complete before encoding.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Unexpected objects appear | Turn off **All visible models** and explicitly select the intended geometry. Check that it is visible and enabled for rendering. |
| The studio camera is missing | Assign a camera in the studio preview or reset the studio to its template. |
| The UV image is empty | Open the mesh in the UV Editor and verify that it has an unwrapped UV map. |
| No numbered PNGs found | Choose the numbered render folder or an individual pass folder. A current-frame render produces stills without sequence numbers. |
| H.264 rejects the resolution | Set both output dimensions to even pixel counts after resolution scaling. |

[Back to FATER](README.md) · [Browse releases](https://github.com/Magyarman/FATER/releases)
