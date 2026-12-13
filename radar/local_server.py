"""A loopback server scoped to an explicitly requested reading session."""

import os
import socket
from contextlib import contextmanager
from subprocess import DEVNULL, Popen, TimeoutExpired
from time import sleep


def available(port):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.1):
            return True
    except OSError:
        return False


@contextmanager
def serving(port):
    if available(port):
        yield
        return
    try:
        process = Popen(
            ["ollama", "serve"],
            env=dict(os.environ, OLLAMA_HOST=f"127.0.0.1:{port}", OLLAMA_NO_CLOUD="1"),
            stdin=DEVNULL,
            stdout=DEVNULL,
            stderr=DEVNULL,
        )
    except OSError:
        yield
        return
    try:
        for _ in range(40):
            if available(port) or process.poll() is not None:
                break
            sleep(0.05)
        yield
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=3)
            except TimeoutExpired:
                process.kill()
                process.wait()
