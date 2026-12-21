# SPDX-License-Identifier: GPL-3.0-or-later
"""UV presentation sheets. Read-only, headless and independent of scene color management."""
import struct
import zlib
from math import ceil, sqrt

import numpy as np


def _read(items, prop, width=1, dtype=np.float32):
    values = np.empty(len(items) * width, dtype=dtype)
    items.foreach_get(prop, values)
    return values.reshape(-1, width) if width > 1 else values


def _box_preview(mesh, starts):
    """Project loops into six panels. A diagnostic view, never an unwrap."""
    points = _read(mesh.vertices, "co", 3)
    points -= points.min(0)
    points /= max(float(points.max()), 1e-12)
    points = points[_read(mesh.loops, "vertex_index", dtype=np.int32)]
    normals = _read(mesh.polygons, "normal", 3)
    axis = np.abs(normals).argmax(1)
    back = normals[np.arange(len(axis)), axis] < 0
    counts = np.diff(np.append(starts, len(points)))
    axis = np.repeat(axis, counts)
    back = np.repeat(back, counts)
    rows = np.arange(len(points))
    u = points[rows, (axis + 1) % 3]
    v = points[rows, (axis + 2) % 3]
    return np.column_stack(((np.where(back, 1 - u, u) * .94 + .03 + axis) / 3,
                            (v * .94 + .53 + back) / 3)).astype(np.float32)


def _layout(mesh):
    starts = _read(mesh.polygons, "loop_start", dtype=np.int32)
    layer = next((uv for uv in mesh.uv_layers if uv.active_render), mesh.uv_layers.active)
    uv = _read(layer.uv, "vector", 2) if layer else None
    preview = (uv is None or not len(uv) or not np.isfinite(uv).all()
               or np.ptp(uv, axis=0).min() < 1e-10)
    if preview:
        uv = _box_preview(mesh, starts)

    # Keep a normal UV tile in its original coordinates. Frame tiled and
    # negative UVs together without changing their aspect or wrapping them.
    lo, hi = uv.min(0), uv.max(0)
    fitted = bool((lo < -.0001).any() or (hi > 1.0001).any())
    if fitted:
        span = float((hi - lo).max())
        uv = (uv - (lo + hi) / 2) / span + .5

    # Connect UV corners around each polygon, never across UV seams.
    ends = np.append(starts[1:], len(uv)) - 1
    other = np.roll(uv, -1, axis=0)
    other[ends] = uv[starts]
    return np.stack((uv, other), axis=1), preview, fitted


def _draw(canvas, edges, reach):
    """Analytic distance to each segment, in bounded batches of candidate pixels."""
    size = len(canvas)
    # Step along the longer axis. Sort endpoints to keep step counts positive.
    flip = np.abs(edges[:, 1, 0] - edges[:, 0, 0]) < np.abs(edges[:, 1, 1] - edges[:, 0, 1])
    edges[flip] = edges[flip, :, ::-1]
    reverse = edges[:, 0, 0] > edges[:, 1, 0]
    edges[reverse] = edges[reverse, ::-1]
    # The same edge can be shared by two polygons or many stacked UV islands.
    keys = np.ascontiguousarray(edges).reshape(-1, 4).view("V16").ravel()
    unique = np.unique(keys, return_index=True)[1]
    (x0, y0), (x1, y1) = edges[unique].transpose(1, 2, 0)
    flip = flip[unique]
    first = np.ceil(x0 - reach).astype(np.int32)
    lengths = np.floor(x1 + reach).astype(np.int32) - first + 1
    offsets = np.concatenate(([0], np.cumsum(lengths, dtype=np.int64)))
    band = ceil(reach * sqrt(2))
    start = 0
    while start < len(lengths):
        stop = max(start + 1, offsets.searchsorted(offsets[start] + 175000) - 1)
        ids = np.repeat(np.arange(start, stop), lengths[start:stop])
        x = (first[ids] + np.arange(offsets[start], offsets[stop]) - offsets[ids]).astype(np.int32)
        a, b = x0[ids], y0[ids]
        dx, dy = x1[ids] - a, y1[ids] - b
        rel = x.astype(np.float32) - a
        inv = 1 / np.maximum(dx * dx + dy * dy, 1e-12)
        center = np.rint(b + dy * np.clip(rel / np.maximum(dx, 1e-12), 0, 1)).astype(np.int32)
        swap = flip[ids]
        for offset in range(-band, band + 1):
            y = center + offset
            row = y.astype(np.float32) - b
            t = np.clip((rel * dx + row * dy) * inv, 0, 1)
            distance = np.sqrt((rel - t * dx)**2 + (row - t * dy)**2)
            mask = (distance < reach) & (x >= 0) & (x < size) & (y >= 0) & (y < size)
            px, py = x[mask], y[mask]
            transposed = swap[mask]
            index = np.where(transposed, px * size + py, py * size + px)
            weights = ((reach - distance[mask]) * (255 / reach)).round().clip(0, 255)
            np.maximum.at(canvas.ravel(), index, weights.astype(np.uint8))
        start = stop


def _draw_gpu(canvas, layouts, reach):
    """Rasterize segment quads. Depth keeps the strongest coverage at seams."""
    import gpu
    from gpu_extras.batch import batch_for_shader
    gpu.init()
    interface=gpu.types.GPUStageInterfaceInfo("fater_uv")
    interface.smooth('VEC2','localPos')
    interface.flat('FLOAT','lineLength')
    info=gpu.types.GPUShaderCreateInfo()
    info.vertex_in(0,'VEC4','ends')
    info.vertex_out(interface)
    info.push_constant('FLOAT','radius')
    info.push_constant('FLOAT','scaleUV')
    info.fragment_out(0,'VEC4','color')
    info.depth_write('ANY')
    info.vertex_source("""
    void main() {
        vec2 delta=ends.zw-ends.xy;
        lineLength=length(delta);
        vec2 axis=lineLength>0.0 ? delta/lineLength : vec2(1.0,0.0);
        int i=gl_VertexID%6;
        localPos=vec2((i==1 || i==2 || i==4) ? lineLength+radius : -radius,
                      (i==2 || i==4 || i==5) ? radius : -radius);
        vec2 pt=ends.xy+axis*localPos.x+vec2(-axis.y,axis.x)*localPos.y;
        gl_Position=vec4((pt+vec2(0.5))*scaleUV-1.0,0.0,1.0);
    }""")
    info.fragment_source("""
    void main() {
        vec2 offsetUV=localPos-vec2(clamp(localPos.x,0.0,lineLength),0.0);
        float coverage=max(0.0,1.0-length(offsetUV)/radius);
        color=vec4(coverage);
        gl_FragDepth=coverage;
    }""")
    shader=gpu.shader.create_from_info(info)
    size=len(canvas)
    target=gpu.types.GPUOffScreen(size,size)
    depth=gpu.state.depth_test_get()
    mask=gpu.state.depth_mask_get()
    blend=gpu.state.blend_get()
    try:
        with target.bind():
            fb=gpu.state.active_framebuffer_get()
            fb.clear(color=(0,0,0,0),depth=0.0)
            gpu.state.blend_set('NONE')
            gpu.state.depth_mask_set(True)
            gpu.state.depth_test_set('GREATER')
            shader.bind()
            shader.uniform_float('radius',reach)
            shader.uniform_float('scaleUV',2.0/size)
            for edges in layouts:
                for start in range(0,len(edges),65536):
                    data=np.repeat(edges[start:start+65536].reshape(-1,4),6,axis=0)
                    batch_for_shader(shader,'TRIS',{'ends':data}).draw(shader)
            pixels=fb.read_color(0,0,size,size,4,0,'UBYTE')
            ink=np.frombuffer(pixels,dtype=np.uint8).reshape(size,size,4)[:,:,0]
            if not ink.any():
                raise RuntimeError('Empty GPU UV buffer')
            np.maximum(canvas,ink,out=canvas)
    finally:
        gpu.state.depth_test_set(depth)
        gpu.state.depth_mask_set(mask)
        gpu.state.blend_set(blend)
        target.free()
    print('FATER UV GPU',gpu.platform.backend_type_get(),flush=True)


def _png(path, canvas, reach, border, transparent, solid=None):
    """Encode straight-alpha sRGB, bypassing Blender's display transform."""
    def chunk(tag, data):
        stream.write(struct.pack(">I", len(data)) + tag + data +
                     struct.pack(">I", zlib.crc32(tag + data)))

    # Light ink with a narrow dark rim so transparent lines read on white too.
    weight = np.arange(256) * (reach / 255)
    ink = np.clip(weight - border, 0, 1)
    alpha = np.minimum(weight, 1)
    colors = np.array([219, 236, 250]) * ink[:, None]
    if transparent:
        colors += (alpha - ink)[:, None] * np.array([15, 24, 35])
        colors /= np.maximum(alpha[:, None], 1e-8)
        colors = np.column_stack((colors, 255 * alpha))
    if solid is not None:
        # Composite the 256 coverage entries once, before expanding to 4096².
        rgb=np.rint(colors[:,:3])/255
        a=np.rint(colors[:,3:])/255
        linear=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
        mixed=linear*a+np.asarray(solid)*(1-a)
        colors=255*np.where(mixed<=.0031308,12.92*mixed,1.055*mixed**(1/2.4)-.055)
        transparent=False
    table = np.rint(colors).clip(0, 255).astype(np.uint8)
    # Copy each RGBA entry as one packed value, without changing byte order.
    if transparent:
        table = np.ascontiguousarray(table).view(np.uint32).ravel()
    with open(path, "wb") as stream:
        stream.write(b"\x89PNG\r\n\x1a\n")
        chunk(b"IHDR", struct.pack(">IIBBBBB", len(canvas), len(canvas), 8,
                                   6 if transparent else 2, 0, 0, 0))
        chunk(b"sRGB", b"\x00")
        z = zlib.compressobj(4)
        for row in canvas:
            block = z.compress(b"\x00" + table[row].tobytes())
            if block:
                chunk(b"IDAT", block)
        chunk(b"IDAT", z.flush())
        chunk(b"IEND", b"")


def export_uv(objects, filepath, size, transparent=True, use_gpu=False, cache=None, solid=None, submit=None):
    """Write all unique mesh layouts to one square PNG and return a status line."""
    meshes = list(dict.fromkeys(o.data for o in objects
                                if o.type == "MESH" and len(o.data.polygons)))
    if not meshes:
        raise ValueError("UV layout needs a mesh with faces")
    size = int(size)
    columns = ceil(sqrt(len(meshes)))
    rows = ceil(len(meshes) / columns)
    cell = size / columns
    margin = .025 * cell if len(meshes) > 1 else 0
    border = .60 if transparent else 0
    reach = min(1.6, max(.62, size / 5200)) + .5 + border
    previews = fitted = 0
    def layouts():
        nonlocal previews, fitted
        previews = fitted = 0
        for i, mesh in enumerate(meshes):
            edges, preview, fit = _layout(mesh)
            previews += preview
            fitted += fit
            row, col = divmod(i, columns)
            count = min(columns, len(meshes) - row * columns)
            x = (size - count * cell) / 2 + col * cell + margin
            y = (size - rows * cell) / 2 + row * cell + margin
            edges[:, :, 1] = 1 - edges[:, :, 1]
            edges *= cell - 2 * margin - 1
            edges += (x, y)
            yield edges

    # Keep one bounded frame. Compare the exact raster inputs, including
    # animated UVs, island order and generated projections for missing UVs.
    draw_layouts = layouts
    signature = None
    if cache is not None:
        if sum(len(mesh.loops) for mesh in meshes) * 16 <= 32 * 1024**2:
            prepared = tuple(layouts())
            signature = (size, transparent, solid, use_gpu, tuple(e.tobytes() for e in prepared))
            if cache.get('signature') == signature:
                filepath.write_bytes(cache['png'])
                return 'UV cache hit: identical layout'
            def draw_layouts():
                return iter(prepared)
        cache.clear()

    canvas = np.zeros((size, size), dtype=np.uint8)
    if use_gpu:
        try:
            _draw_gpu(canvas, draw_layouts(), reach)
        except Exception as exc:
            print('UV GPU unavailable, using CPU:',exc,flush=True)
            use_gpu=False
            signature=None
            canvas.fill(0)
    if not use_gpu:
        for edges in draw_layouts():
            _draw(canvas, edges, reach)
    if not canvas.any():
        raise ValueError("UV layout has no visible edges")
    # Only plain arrays, paths and encoded bytes cross the thread boundary.
    def encode():
        _png(filepath, canvas, reach, border, transparent, solid)
        if signature is not None and filepath.stat().st_size <= 16 * 1024**2:
            cache.update(signature=signature, png=filepath.read_bytes())
    if submit:
        submit(encode)
    else:
        encode()
    info = [f"UV layouts: {len(meshes)}"]
    if previews:
        info.append(f"{previews} box previews (missing or invalid UVs)")
    if fitted:
        info.append(f"{fitted} outside 0-1 fitted to frame")
    return " • ".join(info)

