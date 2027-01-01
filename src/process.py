"""Collect trusted tool output with a shared wall-clock and byte bound."""

import os, signal, subprocess, tempfile, selectors, time


def bounded(args, env=None, cwd=None, timeout=180, payload=None, cap=8_000_000):
    with tempfile.TemporaryFile() as stream, selectors.DefaultSelector() as sel:
        if payload:
            stream.write(payload.encode())
            stream.seek(0)
        p = subprocess.Popen(
            [str(a) for a in args],
            stdin=stream,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            start_new_session=True,
            cwd=cwd,
            env=env,
        )
        deadline = time.monotonic() + timeout
        out = bytearray()
        err = bytearray()
        try:
            sel.register(p.stdout, selectors.EVENT_READ, out)
            sel.register(p.stderr, selectors.EVENT_READ, err)
            while sel.get_map():
                events = sel.select(max(0, deadline - time.monotonic()))
                if not events or time.monotonic() > deadline:
                    raise TimeoutError("Command deadline exceeded")
                for key, _ in events:
                    chunk = os.read(key.fd, 65536)
                    if not chunk:
                        sel.unregister(key.fileobj)
                        continue
                    if len(out) + len(err) + len(chunk) > cap:
                        raise ValueError("Tool output exceeds budget")
                    key.data.extend(chunk)
            code = p.wait(timeout=max(0, deadline - time.monotonic()))
            return subprocess.CompletedProcess(args, code, out.decode(), err.decode())
        finally:
            if p.poll() is None:
                try:
                    os.killpg(p.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                p.wait()
            p.stdout.close()
            p.stderr.close()
