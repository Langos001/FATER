# SPDX-License-Identifier: GPL-3.0-or-later
"""Choose one Cycles tile size per job from local render timings."""
import hashlib
import json
import math
import os
from pathlib import Path
from statistics import median
from tempfile import NamedTemporaryFile


def candidates(width, height, gpu, fast):
    # Cycles rounds tiles to multiples of 128. Larger than a single frame
    # adds no useful trial. Avoid very large automatic memory allocations.
    full = max(128, math.ceil(math.sqrt(width * height) / 128) * 128)
    sizes = (512, 256, 1024)
    if gpu:
        sizes = (1024, 512, 2048) if fast else (512, 1024, 2048)
    return list(dict.fromkeys(min(full, size) for size in sizes))


class TileHistory:
    def __init__(self, path, profile, sizes):
        self.path = Path(path) if path else None
        self.key = hashlib.sha256(json.dumps(profile, sort_keys=True).encode()).hexdigest()
        self.sizes = sizes
        self.data = {}
        if self.path:
            try:
                data = json.loads(self.path.read_text(encoding="utf8"))
                if isinstance(data, dict):
                    self.data = data
            except (OSError, ValueError):
                pass
        record = self.data.get(self.key)
        self.times = {}
        if isinstance(record, dict):
            for size in sizes:
                values = record.get(str(size))
                if isinstance(values, list) and values and all(
                    isinstance(v, (int, float)) and 0 < v < 1e9 for v in values
                ):
                    self.times[size] = values[-5:]

    def choose(self, animation):
        # Never spend an entire animation testing an unmeasured alternative.
        if not animation:
            for size in self.sizes:
                if size not in self.times:
                    return size
        if not self.times:
            return self.sizes[0]
        return min(self.times, key=lambda size: median(self.times[size]))

    def record(self, size, seconds):
        if not self.path or size not in self.sizes or seconds <= 0:
            return
        self.times[size] = (self.times.get(size, []) + [seconds])[-5:]
        self.data.pop(self.key, None)
        self.data[self.key] = self.times
        tmp = None
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile(mode="w", dir=self.path.parent, delete=False) as stream:
                tmp = Path(stream.name)
                json.dump(dict(list(self.data.items())[-128:]), stream)
            os.replace(tmp, self.path)
        except OSError as exc:
            print("Tile history unavailable:", exc, flush=True)
            if tmp:
                try:
                    tmp.unlink(missing_ok=True)
                except OSError:
                    pass
