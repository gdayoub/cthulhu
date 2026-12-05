"""Start or reuse the local llama.cpp server before opening the live exercise."""

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
import webbrowser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

from .llm import ModelClient
from .storage import HOME

MODEL = "Qwen3.8-27B-UD-Q4_K_M.gguf"
BASE = "http://127.0.0.1:9931"
LOG = Path(tempfile.gettempdir()) / "cthulhu-llama.err"


def get(path):
    with urlopen(BASE + path, timeout=3) as response:
        return json.load(response)


def identity():
    """Reject a wrong model or an unrelated listener before sending any user text."""
    if get("/health").get("status") != "ok":
        raise RuntimeError(f"Model server not ready at {BASE}.")
    ids = [m["id"] for m in get("/v1/models")["data"]]
    matches = [name for name in ids if name.replace("\\", "/").split("/")[-1] == MODEL]
    if len(matches) != 1:
        raise RuntimeError(f"Expected {MODEL} at {BASE}. Server reports {ids}.")
    return matches[0]


def local_client():
    return ModelClient(local_model=identity())


def start_model():
    exe = Path(os.getenv("CTHULHU_LLAMA_SERVER", r"C:\llama.cpp\llama-server.exe"))
    folder = Path.home() / ".cache/huggingface/hub/models--unsloth--Qwen3.8-27B-GGUF/snapshots"
    target = os.getenv("CTHULHU_GGUF")
    model = Path(target) if target else next(folder.glob("*/" + MODEL), None)
    if not exe.is_file():
        raise FileNotFoundError(f"Missing {exe}. Set CTHULHU_LLAMA_SERVER to llama-server.exe.")
    if not model or not model.is_file() or model.name != MODEL:
        raise FileNotFoundError(f"Set CTHULHU_GGUF to the full path of {MODEL}.")
    print(f"Loading {model.name} on this computer. First start can take a minute.", flush=True)
    with LOG.open("wb") as output:
        return subprocess.Popen(
            [
                str(exe),
                "-m",
                str(model),
                "--host",
                "127.0.0.1",
                "--port",
                "9931",
                "-c",
                "12288",
                "-np",
                "1",
                "--reasoning",
                "off",
                "-ngl",
                "auto",
            ],
            cwd=exe.parent,
            stdout=output,
            stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )


def ensure_ready(timeout=180):
    process = None
    waiting = False
    until = time.monotonic() + timeout
    reason = "Waiting for the model"
    while time.monotonic() < until:
        if process is not None and process.poll() is not None:
            raise RuntimeError(f"llama.cpp exited with code {process.returncode}. See {LOG}")
        try:
            return identity()
        except HTTPError as exc:
            if exc.code != 503:
                raise
            # An existing server is loading its weights. Never start a second copy.
            waiting = True
            reason = str(exc)
        except URLError as exc:
            reason = str(exc)
            if not waiting and isinstance(exc.reason, ConnectionRefusedError):
                process = start_model()
                waiting = True
        except TimeoutError as exc:
            reason = str(exc)
        time.sleep(1)
    raise RuntimeError(f"{BASE} did not become ready in {timeout} seconds. {reason}. See {LOG}")


def app_ready(url):
    try:
        with urlopen(url + "/_stcore/health", timeout=1) as response:
            return response.read() == b"ok"
    except OSError:
        return False


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-only", action="store_true")
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--port", type=int, default=8518)
    args = parser.parse_args(argv)
    print(f"Checking the local model at {BASE} ...", flush=True)
    model = ensure_ready()
    print(f"Ready - {Path(model).name}", flush=True)
    if args.model_only:
        return 0
    url = f"http://127.0.0.1:{args.port}"
    server = None
    if not app_ready(url):
        server = subprocess.Popen(
            [
                sys.executable,
                "-B",
                "-m",
                "streamlit",
                "run",
                "app.py",
                "--server.port",
                str(args.port),
                "--server.address",
                "127.0.0.1",
                "--server.headless",
                "true",
            ],
            cwd=HOME,
        )
        for _ in range(100):
            if app_ready(url):
                break
            if server.poll() is not None:
                raise RuntimeError("The app could not start. See the console above.")
            time.sleep(0.25)
        else:
            server.terminate()
            raise RuntimeError("Streamlit did not become ready in 25 seconds.")
    page = url + "/?football=1"
    print(f"Open {page}. Follow Section WB, then click Send to agents. Leave this window open.", flush=True)
    if not args.no_browser:
        webbrowser.open(page)
    if server:
        try:
            return server.wait()
        except KeyboardInterrupt:
            server.terminate()
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (RuntimeError, OSError, ValueError, KeyError) as exc:
        sys.exit(f"Could not start the live demo. {type(exc).__name__} - {exc}")
