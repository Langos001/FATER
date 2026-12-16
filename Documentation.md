# FATER 1.16.6 user guide

**Fast Technical Render for Blender 5.3+** · [Download the installer](https://github.com/Langos001/FATER/releases/download/v1.16.6/FATER_1.16.6.zip) · [Release notes](https://github.com/Langos001/FATER/releases/tag/v1.16.6) · [Changelog](CHANGELOG.md)

Render a model with its finished materials, inspect its shape in clay, and show its topology from the same camera. FATER saves a separate PNG for each pass. This walkthrough uses Blender’s Suzanne mesh with a teal Principled BSDF material.

| Combined | Clay | Wireframe |
| :---: | :---: | :---: |
| ![Teal Suzanne under studio lighting](docs/1.16.6/Combined.png) | ![Suzanne with a neutral clay material](docs/1.16.6/Clay.png) | ![Suzanne with mesh edges visible](docs/1.16.6/Wireframe.png) |

[Install](#installation) · [First render](#first-render) · [Passes](#passes) · [Quality and devices](#quality-and-devices) · [Tile calibration](#tile-calibration) · [Animation and video](#animation-and-video) · [Troubleshooting](#troubleshooting)

## Installation

1. Download **FATER_1.16.6.zip** from the link above. Keep the ZIP intact. GitHub’s separate source archives contain the repository.
2. In Blender, open **Edit → Preferences → Add-ons**. Open the arrow menu at the upper right, choose **Install from Disk**, and select the installer.
3. Search for **FATER**. Check the box beside **FATER (Fast Technical Render)** if necessary.

![Blender Add-ons preferences filtered to FATER, with the add-on enabled](docs/1.16.6/install.png)

## First render

### 1. Choose what appears in the image

Save the Blender project. In Object Mode, select the model, move the pointer over the 3D Viewport and press **N**. Open the **FATER** tab on the right.

| New scene defaults | One selected model | Inside the studio |
| :---: | :---: | :---: |
| ![Default subject, camera and nine pass settings](docs/1.16.6/start.png) | ![Both subject and camera checkboxes cleared](docs/1.16.6/subject.png) | ![Studio camera, Reset to Studio and Return to Model](docs/1.16.6/studio.png) |

For the example, clear **All visible models** and **Scene camera on create / reset**. The first change limits the render to your selection. The second lets FATER frame it automatically. For a rigged character, selecting the armature includes its visible bound meshes.

Leave **All visible models** enabled for an entire set. Keep **Scene camera on create / reset** enabled when you have an active camera and want its framing.

### 2. Check the studio

Click **Show Studio** to preview the default setup. Use the lighting menu to choose **Studio**, **Outdoor** or **Indoor**. The **+** button creates a custom studio. The trash button removes a custom studio.

Adjust the camera, lights or world in the studio scene. Click **Return to Model** when ready. **Edit Studio** reopens the setup. Changing the scene camera checkbox affects creation and reset. Resetting rebuilds the studio from its template and can replace your edits.

### 3. Choose passes and render

| Passes | Render Override | Output and actions |
| :---: | :---: | :---: |
| ![Combined, Clay and Wireframe enabled](docs/1.16.6/passes.png) | ![Fast quality with 64 samples and Auto tile size](docs/1.16.6/defaults.png) | ![Folder and separate device controls above each action](docs/1.16.6/devices.png) |

1. Keep **Combined**, **Clay** and **Wireframe** checked. Clear the other six passes.
2. Enable **Transparent background** for PNGs with alpha. Set the image dimensions and percentage in Blender’s **Output Properties**. The example uses 1280 × 720 at 100%.
3. Leave **Quality** on **Fast** and **Tile Size** on **Auto**. Use 16 samples for a quick check or keep the default 64.
4. Choose a folder under **Output**. An empty field uses a `Presentation` folder beside the saved project, or in your home folder for an unsaved project.
5. Leave **Current Frame Render Device** on **Auto** and click **Render Current Frame**. Click **Open Output** after the green completion message appears.

| During rendering | Finished |
| :---: | :---: |
| ![Render progress at five percent on Combined](docs/1.16.6/busy.png) | ![Green PROCESS FINISHED heading, elapsed seconds and Open Output](docs/1.16.6/done.png) |

FATER renders a temporary snapshot in another Blender process. Changes made after launch apply to the next job. The **Took** line measures elapsed seconds including preparation. Each job gets a numbered directory, so rerendering keeps earlier results.

```text
Presentation/
  Suzanne_001/
    Suzanne_Combined.png
    Suzanne_Clay.png
    Suzanne_Wireframe.png
    render.log
```

## Passes

| Pass | What the image shows |
| --- | --- |
| Combined | The model’s materials under studio lighting. |
| Clay | A neutral surface for inspecting shapes and silhouettes. |
| Wireframe | Mesh edges over the neutral surface. |
| Viewport | Workbench with Basic Bright MatCap, random object colors and black outlines. **Viewport grid and rig** adds the grid and available deform bones. |
| Color | Unlit Base Color, including linked textures, exported in sRGB. |
| Metallic | The material’s metallic input as grayscale. |
| Roughness | The roughness input as grayscale. |
| Normal | The color input of a connected Normal Map node. Areas without a supported map use a neutral normal. |
| UV | A 4096 × 4096 layout independent of camera resolution. Missing or unusable UVs get a box-projection preview. This does not unwrap the original mesh. |

| Color | Viewport |
| :---: | :---: |
| ![Unlit teal Base Color without studio highlights](docs/1.16.6/Color.png) | ![Workbench MatCap and outline with the grid switched off](docs/1.16.6/Viewport.png) |

For a complex shader, connect the desired data to a Shader AOV named **Color**, **Metallic**, **Roughness** or **Normal**. FATER checks linked matching AOVs before reading the first unmuted Principled BSDF. This is useful when a node group hides the input.

## Quality and devices

**Quality** applies to both stills and animations. Both modes keep the scene’s output resolution and percentage. Each Cycles layer can use the project’s denoising settings.

| Setting | Fast (default) | Pixel Perfect |
| --- | --- | --- |
| Combined | Requested samples | Requested samples |
| Clay | Up to 16 | Requested samples |
| Wireframe and material maps | Up to 8 | Requested samples |
| Viewport anti-aliasing | 8 samples | 32 samples |

Use **Pixel Perfect** when fine edges or texture details need more samples. GPU results can vary slightly across repeated renders. The Viewport pass uses Workbench and the graphics device even when Cycles runs on CPU.

Each action has a separate device menu. Changing **Current Frame Render Device** leaves **Animation Render Device** and **Video Encoding Render Device** unchanged.

| Device | Behavior |
| --- | --- |
| Auto | Tries compatible GPU acceleration first, with CPU fallback. |
| GPU | Uses compatible GPUs without adding the CPU to Cycles. Software fallback remains available. |
| CPU | Uses CPU Cycles, compositing, UV drawing and software video encoding. |
| GPU + CPU | Combines supported Cycles devices. For video, the CPU prepares frames for hardware encoding. |
| Use current | Follows the scene’s Cycles device, samples, bounce limits, compositor and denoising settings. UV and video follow the Cycles device choice. |

**Use current** takes the scene sample count instead of the FATER override. Fast’s technical sample caps still apply. Accelerated rendering prefers OptiX, then CUDA, HIP, oneAPI or Metal. FATER requests Vulkan on Windows and Linux. If the accelerated worker fails, FATER can retry the job from the beginning on CPU.

## Tile calibration

Tile size controls how Cycles divides an image for rendering. It does not change image dimensions, UV export, Workbench or video encoding.

| Auto after a test | Changed resolution | Current scene | Manual |
| :---: | :---: | :---: | :---: |
| ![Retest button and saved 1024 px result for Fast](docs/1.16.6/known.png) | ![Yellow warning for untested dimensions](docs/1.16.6/warning.png) | ![Current scene uses Blender’s tile setting](docs/1.16.6/current.png) | ![Manual mode with 512 px selected](docs/1.16.6/manual.png) |

**For a quick still**, leave **Tile Size → Auto** alone. Comparable still jobs try up to three candidate sizes, one per job. FATER compares recent median render times. Animations keep one size through the sequence.

**Before a long animation**, you can test the intended settings explicitly.

1. Choose a representative frame. Set the final resolution, percentage, quality, samples and passes. Enable at least one Cycles pass.
2. Set **Current Frame Render Device** to the device you intend to use for the animation. Calibration uses this menu.
3. Select **Auto → Test PC for best tile size**. FATER warms up before comparing multiple candidates. It removes the temporary test images afterward.
4. Read **Last test** beneath the button. The example measured 1024 px for Fast. Your result may differ. Cancelling leaves the previous successful calibration intact.

A green confirmation and **Retest PC for best tile size** mean the effective resolution has been tested. A yellow warning means the dimensions changed to an untested size. The resolution check includes percentage scaling. A 3840 × 2160 scene at 50% outputs 1920 × 1080.

The notice checks resolution only. Automatic reuse also requires a matching profile, including device, quality, samples, selected models and Cycles passes. Retest after changing those settings. Results persist locally across restarts. Tests before 1.16.1 did not store resolution.

Choose **Current scene** to follow Blender’s Cycles tile size. **Manual** reveals a second selector from 128 to 4096 px. Smaller tiles can help when memory is limited.

## Animation and video

1. Set **Start**, **End**, **Step** and frame rate in Blender. For a short test, use frames 1–3 with step 1. Animate the model between frames 1 and 3.
2. Select the passes, choose **Animation Render Device**, and click **Render Animation**. Each pass gets a numbered PNG sequence.
3. After rendering, choose **Video Encoding Render Device** and click **Video from Sequence**. FATER uses the most recent sequence folder. **Shift-click** to select another job or a single pass folder.
4. Click **Open Output**. Look inside each pass folder’s `_video` directory for a silent H.264 MP4. Keep the PNGs if you need transparency.

| Frame 1 of 3 | Video export complete |
| :---: | :---: |
| ![Frame counter and progress during animation](docs/1.16.6/sequence.png) | ![Completed encoding with Open Output available](docs/1.16.6/encoded.png) |

```text
Suzanne_002/
  Combined/
    Suzanne_Combined_0001.png
    Suzanne_Combined_0002.png
    Suzanne_Combined_0003.png
    _video/
      Suzanne_Combined.mp4
  Clay/
  Wireframe/
  render.log
  video.log
  .fater.json
```

The hidden `.fater.json` stores output size, pixel aspect and frame rate. Keep it with the sequence folder. Encoding uses each available image once, so a larger frame step shortens playback at the same frame rate.

Hardware H.264 encoding requires a compatible FFmpeg executable on PATH or the Windows imageio-ffmpeg package under `%LOCALAPPDATA%/FATER/tools`. FATER can use NVENC, Quick Sync, AMF, VideoToolbox or Linux VAAPI. Blender’s software encoder is the fallback.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| FATER tab missing | Enable the add-on in Preferences. Move the pointer over a 3D Viewport and press **N**. |
| Camera or selection error | Choose an active scene camera or clear **Scene camera on create / reset**. Select a visible renderable model in Object or Pose Mode. |
| Extra objects appear | Clear **All visible models**, select the subject and check the studio preview again. |
| Tile test disabled | Enable a Cycles pass such as Combined. Viewport and UV alone do not use Cycles tiles. |
| Missing map detail | Check the Principled input or provide a linked Shader AOV with the matching pass name. |
| No numbered PNGs found | Choose a **Render Animation** output folder. Single-frame stills lack frame numbers. |
| H.264 rejects the image size | Use even output dimensions after percentage scaling, then render the sequence again. |
| Render or encoding incomplete | Open `render.log` or `video.log` in the job directory. Check device selection, fallback messages and the last error. |

[Return to the repository](README.md) · [Download FATER 1.16.6](https://github.com/Langos001/FATER/releases/tag/v1.16.6)
