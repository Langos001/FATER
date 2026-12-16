# FATER user guide

**Fast Technical Render 1.10.0** for Blender 5.3 or later

[Install](#installation) · [Render a still](#first-render) · [Make a video](#animation-and-video) · [Studios](#studios) · [Passes](#passes) · [Troubleshooting](#troubleshooting)

Follow the FATER sidebar from top to bottom to make three matching views of a model. Then reuse those settings to export an animation. This example uses Blender’s Suzanne mesh with a teal material. Your own model works too.

## Installation

### 1. Install and enable FATER

Download the `FATER_<version>.zip` asset from [Releases](https://github.com/Magyarman/FATER/releases/latest). Keep it zipped. In **Edit → Preferences → Add-ons**, open the upper-right menu, choose **Install from Disk** and select the file. Search for **FATER** and check that its box is ticked.

![Blender Add-ons preferences with FATER enabled and the menu arrow at top right](docs/tutorial/install.png)

## First render

### 2. Select your subject and open the sidebar

In Object Mode, select the model. Press **N** with the pointer over the 3D Viewport and open **FATER**. Leave **All visible models** off to isolate your selection. For a character, selecting its armature includes the visible meshes bound to it.

![Suzanne selected in orange beside the FATER sidebar with All visible models off](docs/tutorial/subject.png)

### 3. Choose a studio

Choose **Studio** for neutral lighting. Leave **Scene camera on create / reset** off for automatic framing. To start from your own camera instead, enable it before creating or resetting the studio. Click **Show Studio**.

![Studio dropdown, scene camera option and Show Studio button](docs/tutorial/studio.png)

### 4. Check the preview and return to the model

Press **Numpad 0** to check the camera framing. Adjust the camera, lights or world in this separate scene. To discard those edits, click **Reset to Studio**. When ready, click **Return to Model**.

![Separate studio scene with Suzanne, a light, the camera selector, reset and return buttons](docs/tutorial/preview.png)

### 5. Choose the three passes

Keep **Combined**, **Clay** and **Wireframe** checked. Clear the other six boxes. This gives you the finished material, a neutral surface and the mesh edges from the same angle.

![Only Combined, Clay and Wireframe enabled](docs/tutorial/passes.png)

### 6. Set the background

Leave **Transparent background** checked to place the PNGs over a portfolio layout. Clear it if you want the studio background visible.

![Transparent background enabled](docs/tutorial/background.png)

### 7. Set the sample count

Under **Render Override**, enter **16** for a quick test. For a final render, start at **64** and raise the value if the lit surfaces still look grainy.

![Render Override with Samples set to 16](docs/tutorial/samples.png)

### 8. Choose where to save

Click the folder icon to choose a destination. A blank field uses the **Presentation** folder beside a saved project or in your home folder for an unsaved project. Each job gets a numbered subfolder.

![Output field with folder picker and Presentation home folder default](docs/tutorial/output.png)

### 9. Render the current frame

Move the timeline to your preferred pose. Click **Render Current Frame**, the upper button with a single rectangle.

![Render Current Frame above Render Animation](docs/tutorial/render.png)

### 10. Follow the render

The progress bar tracks the whole job. The caption shows the current operation. The father animation changes as the percentage advances. Use **Cancel render** if you need to change a setting.

![A render at 6 percent with Rendering Combined under the bar](docs/tutorial/progress.png)

### 11. Open the results

When **PROCESS FINISHED** appears, click **Open Output**. The stills are together in the job folder. Compare the same area, such as the ear, across the three views.

![Finished state with sleeping father and Open Output at the bottom](docs/tutorial/finished.png)

| Combined | Clay | Wireframe |
| --- | --- | --- |
| ![Teal Suzanne with studio lighting](docs/tutorial/Combined.png) | ![Neutral clay shading showing the forms](docs/tutorial/Clay.png) | ![Mesh edges following the ears and face](docs/tutorial/Wireframe.png) |

## Animation and video

### 12. Set a frame range

Use a model with animation. In Blender’s timeline set **Start** and **End**. The example uses frames **1–3** for a short test. In Output Properties, set the frame rate, choose even pixel dimensions and use a frame step of **1** to preserve timing. Check the framing at the extremes of the motion.

![Timeline with the start frame at 1 and end frame at 3](docs/tutorial/timeline.png)

### 13. Render the sequence

Keep the same passes and click **Render Animation**, marked with stacked rectangles. FATER writes a numbered PNG for each frame in each pass folder. Here **1/3** means the first of three frames.

![Render Animation with its stacked rectangle icon](docs/tutorial/render.png)

![Animation progress showing frame one of three while rendering Clay](docs/tutorial/animation.png)

### 14. Turn each sequence into a video

Once the animation finishes, click **Video from sequence** to encode the latest job. To choose another job or just one pass, **Shift-click** the button and select its folder. Wait for encoding to finish, then click **Open Output**.

![Video from sequence button with filmstrip icon above Open Output](docs/tutorial/video.png)

Each pass gets a silent H.264 MP4 in its own `_video` folder. FATER uses the scene’s output dimensions and frame rate and keeps the original PNGs. For example, the Combined video from the second job in this tutorial is at `Suzanne_002/Combined/_video/Suzanne_Combined.mp4`.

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
| Color | Unlit Principled BSDF Base Color, including textures, in sRGB. A linked Color shader AOV takes priority. |
| Metallic | Which parts of the material read as metal. |
| Roughness | Changes in surface roughness across the model. |
| Normal | Normal detail from the material, shown in color. |
| UV | A 4096 × 4096 layout of the mesh's UVs, independent of camera framing. |

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Unexpected objects appear | Turn off **All visible models** and explicitly select the intended geometry. Check that it is visible and enabled for rendering. |
| The studio camera is missing | Assign a camera in the studio preview or reset the studio to its template. |
| The UV image is empty | Open the mesh in the UV Editor and verify that it has an unwrapped UV map. |
| No numbered PNGs found | Choose the numbered render folder or an individual pass folder. A current-frame render produces stills without sequence numbers. |
| H.264 rejects the resolution | Set both output dimensions to even pixel counts after resolution scaling. |

[Back to FATER](README.md) · [Browse releases](https://github.com/Magyarman/FATER/releases)
