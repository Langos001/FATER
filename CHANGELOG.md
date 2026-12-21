# FATER changelog

[Download the latest installer](https://github.com/Langos001/FATER/releases/latest) | [Installation guide](Documentation.md#installation)

## FATER

### [1.25.0](https://github.com/Langos001/FATER/releases/tag/v1.25.0)

Added universal and platform-specific packages with offline video encoders for Windows x64, Linux x64 and ARM64, and macOS Apple Silicon. Windows encoding and CPU fallback were tested. Native Linux and macOS execution remains unverified.

### [1.24.0](https://github.com/Langos001/FATER/releases/tag/v1.24.0)

Bundled FFmpeg for Windows x64 hardware encoding. Blender handles CPU encoding if hardware encoding is unavailable.

### [1.23.0](https://github.com/Langos001/FATER/releases/tag/v1.23.0)

Reused the Blender worker for consecutive stills, overlapped UV encoding with rendering and added GPU wire reduction. Fixed tile calibration lookup.

### [1.22.2](https://github.com/Langos001/FATER/releases/tag/v1.22.2)

Displayed the installed version in the panel header using the extension manifest.

### [1.22.1](https://github.com/Langos001/FATER/releases/tag/v1.22.1)

Reduced memory copies when averaging supersampled Wireframe pixels.

### [1.22.0](https://github.com/Langos001/FATER/releases/tag/v1.22.0)

Moved solid backgrounds into the compositor and optimized UV and Wireframe output. Legacy solid blending remains available.

### [1.21.3](https://github.com/Langos001/FATER/releases/tag/v1.21.3)

Fixed white fringes around partially transparent edges on solid backgrounds.

### [1.21.2](https://github.com/Langos001/FATER/releases/tag/v1.21.2)

Fixed an extra color conversion when applying backgrounds to technical passes.

### [1.21.1](https://github.com/Langos001/FATER/releases/tag/v1.21.1)

Added Custom Image backgrounds with centered cropping, alpha support and saved image paths.

### [1.21.0](https://github.com/Langos001/FATER/releases/tag/v1.21.0)

Added global and per-pass backgrounds, four built-in presets and saved pass selections.

### [1.20.1](https://github.com/Langos001/FATER/releases/tag/v1.20.1)

Restored the World background in Combined and Clay when transparency is disabled.

### [1.20.0](https://github.com/Langos001/FATER/releases/tag/v1.20.0)

Added Use current scene as Studio and Add current scene as Studio for the scene camera, lights and world.

### [1.19.1](https://github.com/Langos001/FATER/releases/tag/v1.19.1)

Made viewport wires black and separated wire opacity from thickness.

### [1.19.0](https://github.com/Langos001/FATER/releases/tag/v1.19.0)

Switched Wireframe to the native Blender viewport overlay with tiled antialiasing and a Grease Pencil fallback.

### [1.18.3](https://github.com/Langos001/FATER/releases/tag/v1.18.3)

Improved stroke depth and opacity on curved, densely triangulated surfaces.

### [1.18.2](https://github.com/Langos001/FATER/releases/tag/v1.18.2)

Adjusted stroke width and opacity for projected edge spacing and camera distance.

### [1.18.1](https://github.com/Langos001/FATER/releases/tag/v1.18.1)

Added Wireframe thickness to Render Override and adjusted stroke width for camera distance.

### [1.18.0](https://github.com/Langos001/FATER/releases/tag/v1.18.0)

Switched Wireframe to Grease Pencil strokes along evaluated mesh edges.

### [1.17.2](https://github.com/Langos001/FATER/releases/tag/v1.17.2)

Aligned wireframe offsets for particle systems and regular meshes to reduce spikes.

### [1.17.1](https://github.com/Langos001/FATER/releases/tag/v1.17.1)

Excluded non-mesh strands from Wireframe while keeping emitter meshes and mesh particles visible.

### [1.17.0](https://github.com/Langos001/FATER/releases/tag/v1.17.0)

Added hair, fur and mesh particle support to studio previews and render passes.

### [1.16.6](https://github.com/Langos001/FATER/releases/tag/v1.16.6)

Restored the green PROCESS FINISHED heading when the tile calibration notice is visible. Removed the stray two-color marker.

### [1.16.5](https://github.com/Langos001/FATER/releases/tag/v1.16.5)

Removed the duplicate tile result below PROCESS FINISHED. The result remains under Tile Size, and elapsed time stays below the heading.

### [1.16.4](https://github.com/Langos001/FATER/releases/tag/v1.16.4)

Kept the green confirmation visible while the selected resolution has a saved test.

### [1.16.3](https://github.com/Langos001/FATER/releases/tag/v1.16.3)

Changed the calibration button to Retest PC for best tile size when the resolution is already known.

### [1.16.2](https://github.com/Langos001/FATER/releases/tag/v1.16.2)

Added persistent resolution history and a five-second confirmation when returning to a tested resolution.

### [1.16.1](https://github.com/Langos001/FATER/releases/tag/v1.16.1)

Added a yellow warning when output dimensions change after calibration. The check accounts for resolution percentage.

### [1.16.0](https://github.com/Langos001/FATER/releases/tag/v1.16.0)

Added Test PC for best tile size under Auto. The test warms up Cycles, compares candidate sizes and saves the winner locally. Cancelling preserves the previous result.

### [1.15.1](https://github.com/Langos001/FATER/releases/tag/v1.15.1)

Organized Tile Size into Auto, Current scene and Manual. Manual reveals a separate pixel-size selector. Existing fixed sizes carry over.

### [1.15.0](https://github.com/Langos001/FATER/releases/tag/v1.15.0)

Added adaptive Cycles tile sizing. Auto learns from completed stills and keeps one size throughout an animation. Scene and fixed-size overrides are available.

### [1.14.0](https://github.com/Langos001/FATER/releases/tag/v1.14.0)

Switched the Viewport pass to Blender Workbench with Basic Bright MatCap, random object colors and black outlines. Kept optional grid, rig and transparency controls.

### [1.13.3](https://github.com/Langos001/FATER/releases/tag/v1.13.3)

Applied 512 px tiles, automatic texture caching and persistent render data to Pixel Perfect while retaining full sample counts.

### [1.13.2](https://github.com/Langos001/FATER/releases/tag/v1.13.2)

Made Fast, All visible models and Scene camera on create/reset the defaults for new settings.

### [1.13.1](https://github.com/Langos001/FATER/releases/tag/v1.13.1)

Restored separate material layers in Fast mode so each can use denoising. Added 512 px tiles, texture cache generation and persistent render data. Clay uses up to 16 samples and other technical layers up to 8.

### [1.13.0](https://github.com/Langos001/FATER/releases/tag/v1.13.0)

Introduced Pixel Perfect and Fast quality modes. This first Fast implementation shared material AOVs and capped technical samples.

### [1.12.4](https://github.com/Langos001/FATER/releases/tag/v1.12.4)

Added elapsed time in seconds to the completion panel for stills, animations and video. Timing includes preparation and ends when output finishes.

### [1.12.3](https://github.com/Langos001/FATER/releases/tag/v1.12.3)

Cached identical UV layouts across animation frames, sped up transparent UV pixel processing and skipped unnecessary rig evaluation.

### [1.12.2](https://github.com/Langos001/FATER/releases/tag/v1.12.2)

Moved device selectors above their action buttons and clarified which render each selector controls.

### [1.12.1](https://github.com/Langos001/FATER/releases/tag/v1.12.1)

Added full-width device selectors with individual labels below the action buttons.

### [1.12.0](https://github.com/Langos001/FATER/releases/tag/v1.12.0)

Added separate device choices for stills, animation and video. Added GPU UV drawing and hardware H.264 encoding through external FFmpeg, with software fallback.

### [1.11.0](https://github.com/Langos001/FATER/releases/tag/v1.11.0)

Added GPU-first Cycles rendering and compositing, OptiX preference, Vulkan requests and automatic CPU retry after an accelerated worker fails.

### [1.10.0](https://github.com/Langos001/FATER/releases/tag/v1.10.0)

Added the unlit Color pass for stills and animation. It reads Principled Base Color or a linked Color shader AOV.

### [1.9.1](https://github.com/Langos001/FATER/releases/tag/v1.9.1)

Changed the sidebar animation to cycle through eight scenes as overall progress advances.

### [1.9.0](https://github.com/Langos001/FATER/releases/tag/v1.9.0)

Added H.264 video export from PNG sequences, encoding progress and new sidebar animations.

### [1.8.1](https://github.com/Langos001/FATER/releases/tag/v1.8.1)

Matched sidebar animations to the active render pass.

### [1.8.0](https://github.com/Langos001/FATER/releases/tag/v1.8.0)

Introduced selectable animated render indicators and four illustrated scenes.

### [1.7.1](https://github.com/Langos001/FATER/releases/tag/v1.7.1)

Clarified the Render Current Frame and Render Animation button labels.

### [1.7.0](https://github.com/Langos001/FATER/releases/tag/v1.7.0)

Added numbered PNG sequences, frame progress and automatic framing across the animation range.

### [1.6.11](https://github.com/Langos001/FATER/releases/tag/v1.6.11)

Updated the sidebar title to FATER (Fast Technical Render).

### [1.6.10](https://github.com/Langos001/FATER/releases/tag/v1.6.10)

Revised Blender operator and panel registration.

### [1.6.9](https://github.com/Langos001/FATER/releases/tag/v1.6.9)

Expanded the add-on description in Blender.

### [1.6.8](https://github.com/Langos001/FATER/releases/tag/v1.6.8)

Renamed the extension, sidebar and generated studio scenes to FATER.

## Model Pass Studio

Earlier builds used the Model Pass Studio name.

### 1.6.7

Cleared the status line when processing completed.

### 1.6.6

Added green coloring to the completion heading.

### 1.6.5

Paired the completion text with a green check mark.

### 1.6.4

Revised spacing and lettering in the completion banner.

### 1.6.3

Updated the packaged completion artwork.

### 1.6.2

Added an illustrated completion indicator.

### 1.6.1

Adjusted progress display for quiet or cancelled jobs.

### 1.6.0

Added an animated progress indicator and feedback when render updates pause.

### 1.5.0

Added progress tracking based on render layers and Cycles samples.

### 1.4.0

Grouped sidebar controls into sections and clarified the scene camera option for studio creation and reset.

### 1.3.0

Added a studio library and support for reusing edited cameras, lights and worlds.

### 1.2.0

Inherited project denoising settings and rendered material maps on separate layers for native denoising.

### 1.1.0

Added sample controls, improved model selection for rigs and introduced studio setup and denoising improvements.

### 1.0.0

Initial Model Pass Studio package with background rendering, technical passes, viewport presentation and UV export.
