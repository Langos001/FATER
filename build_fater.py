"""Build installable universal and platform-specific FATER ZIPs offline."""
import zipfile, stat, shutil, tomllib, hashlib
from pathlib import Path
from contextlib import ExitStack
root=Path(__file__).resolve().parent/'FATER'
version=tomllib.loads((root/'blender_manifest.toml').read_text())['version']
targets=['windows-x64','linux-x64','linux-arm64','macos-arm64']
with ExitStack() as stack:
    outputs={k:stack.enter_context(zipfile.ZipFile(root.parent/f'FATER_{version}_{k}.zip','w',zipfile.ZIP_DEFLATED,compresslevel=5)) for k in ['universal',*targets]}
    files=[*root.glob('*.py'),*root.glob('*.bin'),root/'blender_manifest.toml']
    for k in targets:
        folder=root/'tools'/k
        exe=folder/('ffmpeg.exe' if k.startswith('windows') else 'ffmpeg')
        assert hashlib.sha256(exe.read_bytes()).hexdigest() in (folder/'NOTICE.txt').read_text(encoding='utf8')
        files.extend(p for p in folder.iterdir() if p.is_file())
    for file in sorted(files):
        path=file.relative_to(root)
        for k,z in outputs.items():
            if k!='universal' and path.parts[0]=='tools' and path.parts[1]!=k:continue
            info=zipfile.ZipInfo.from_file(file,path.as_posix())
            info.create_system=3
            mode=0o755 if file.name in ('ffmpeg','ffmpeg.exe') else 0o644
            info.external_attr=(stat.S_IFREG|mode)<<16
            info.compress_type=zipfile.ZIP_DEFLATED
            with file.open('rb') as src,z.open(info,'w') as dst:shutil.copyfileobj(src,dst,1024*1024)
for k,z in outputs.items():
    with zipfile.ZipFile(z.filename) as package:
        assert package.testzip() is None
        print(k,Path(z.filename).stat().st_size,flush=True)
