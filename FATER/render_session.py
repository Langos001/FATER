# SPDX-License-Identifier: GPL-3.0-or-later
"""One private Blender process for consecutive stills. No scene objects are reused."""
import sys
import json
import os
import subprocess
import tempfile
from pathlib import Path
from time import monotonic,sleep


def serve():
    import runpy
    import gc
    worker=Path(__file__).with_name('worker.py')
    cache={}
    for request in sys.stdin.buffer:
        base=Path(json.loads(request))
        sys.argv=sys.argv[:-1]+[str(base)]
        print('FATER worker',os.getpid(),flush=True)
        runpy.run_path(str(worker),init_globals={'shared_uv_cache':cache},run_name='__main__')
        sys.stdout.flush()
        sys.stderr.flush()
        (base/'complete').touch()
        # The next open_mainfile replaces the entire scene. Avoid reloading
        # user preferences or invoking extension synchronization between jobs.
        gc.collect()


class Session:
    def __init__(self,cmd):
        self.cmd=cmd
        self.directory=tempfile.TemporaryDirectory(prefix='fater_session_')
        self.log=Path(self.directory.name)/'worker.log'
        self.offset=0
        self.idle=None
        with self.log.open('wb') as stream:
            self.process=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=stream,
                stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))

    def close(self):
        proc=self.process
        try:
            proc.stdin.close()
        except BrokenPipeError:
            pass
        if proc.poll() is None:
            proc.terminate()
            proc.wait()
        self.directory.cleanup()


class Request:
    def __init__(self,session,base,log):
        self.session=session
        self.args=session.cmd
        self.returncode=None
        self.done=base/'complete'
        self.log=log
        session.idle=None
        session.process.stdin.write((json.dumps(str(base))+'\n').encode())
        session.process.stdin.flush()

    def poll(self):
        if self.returncode is not None:
            return self.returncode
        session=self.session
        code=session.process.poll()
        complete=self.done.exists()
        with session.log.open('rb') as src:
            src.seek(session.offset)
            content=src.read()
            session.offset=src.tell()
        if content:
            with self.log.open('ab') as target:
                target.write(content)
        if complete or code is not None:
            self.returncode=0 if complete else (code or 1)
            session.idle=monotonic()
        return self.returncode

    def wait(self,timeout=None):
        start=monotonic()
        while self.poll() is None:
            if timeout is not None and monotonic()-start>=timeout:
                raise subprocess.TimeoutExpired(self.args,timeout)
            sleep(.05)
        return self.returncode

    def terminate(self):
        self.session.process.terminate()


_session=None

def shutdown():
    global _session
    if _session:
        _session.close()
        _session=None

def expire():
    if not _session:
        return None
    if _session.idle is not None and monotonic()-_session.idle>=60:
        shutdown()
        return None
    return 5

def launch(cmd,base,log):
    import bpy
    global _session
    if _session and (_session.cmd!=cmd or _session.process.poll() is not None
                     or _session.offset>32*1024*1024):
        shutdown()
    if not _session:
        _session=Session(cmd)
    if not bpy.app.timers.is_registered(expire):
        bpy.app.timers.register(expire,persistent=True)
    return Request(_session,base,log)


if __name__=='__main__':
    serve()
