"""A small headless Chrome driver over the DevTools protocol, for the viewer's checks.

It needs a local Chrome (or `RAD2V_CHROME`) and the `websocket-client` package; the checks that use
it are skipped without them. Chrome runs with a throwaway profile folder that is deleted on close.
Nothing here touches the network: pages are opened from `file://` URLs.
"""

import base64
import json
import os
import shutil
import socket
import subprocess
import tempfile
import time
import urllib.request

CANDIDATES = [
    os.environ.get("RAD2V_CHROME", ""),
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "/usr/bin/google-chrome", "/usr/bin/chromium", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
]


def find_chrome():
    for it in CANDIDATES:
        if it and os.path.isfile(it):
            return it
    return None


def available():
    try:
        import websocket  # noqa: F401
    except ImportError:
        return False
    return find_chrome() is not None


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Browser:
    def __init__(self, width=1600, height=1000, options=()):
        import websocket
        self.profile = tempfile.mkdtemp(prefix="rad2v-chrome-")
        self.port = free_port()
        self.process = subprocess.Popen([
            find_chrome(), "--headless=new", f"--remote-debugging-port={self.port}", f"--user-data-dir={self.profile}",
            f"--window-size={width},{height}", "--no-first-run", "--no-default-browser-check", "--disable-extensions",
            "--disable-background-networking", "--disable-sync", "--disable-component-update", "--hide-scrollbars",
            "--force-device-scale-factor=1", *options, "about:blank",
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        target = None
        for _ in range(100):
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/json") as response:
                    pages = [it for it in json.load(response) if it["type"] == "page"]
                if pages:
                    target = pages[0]
                    break
            except OSError:
                pass
            time.sleep(0.1)
        if not target:
            self.close()
            raise RuntimeError("Chrome did not start")
        self.ws = websocket.create_connection(target["webSocketDebuggerUrl"], timeout=60, suppress_origin=True)
        self.next_id = 0
        self.events = []
        self.width, self.height = width, height
        for method in ("Page.enable", "Runtime.enable", "Network.enable", "Log.enable"):
            self.call(method)
        self.call("Emulation.setDeviceMetricsOverride", width=width, height=height, deviceScaleFactor=1, mobile=False)

    def call(self, method, **params):
        self.next_id += 1
        ident = self.next_id
        self.ws.send(json.dumps({"id": ident, "method": method, "params": params}))
        while True:
            message = json.loads(self.ws.recv())
            if message.get("id") == ident:
                if "error" in message:
                    raise RuntimeError(f"{method}: {message['error']}")
                return message.get("result", {})
            self.events.append(message)

    def open(self, path, fragment=""):
        self.events = []
        url = "file:///" + os.path.abspath(path).replace("\\", "/").lstrip("/") + fragment
        # A change of fragment alone would not reload the page: pass through a blank page first.
        self.call("Page.navigate", url="about:blank")
        self.events = []
        self.call("Page.navigate", url=url)
        for _ in range(300):
            # The page unpacks its viz file after loading: `rad2vReady` turns true once the file is drawn.
            if self.js("document.readyState === 'complete' && window.rad2vReady !== false"):
                break
            time.sleep(0.05)
        return url

    def js(self, expression):
        found = self.call("Runtime.evaluate", expression=expression, returnByValue=True, awaitPromise=True)
        if "exceptionDetails" in found:
            raise RuntimeError(json.dumps(found["exceptionDetails"])[:800])
        return found["result"].get("value")

    def screenshot(self, out):
        data = self.call("Page.captureScreenshot", format="png")["data"]
        with open(out, "wb") as file:
            file.write(base64.b64decode(data))
        return out

    def requests(self):
        """Network requests the page made, besides its own file."""
        return [it["params"]["request"]["url"] for it in self.events if it.get("method") == "Network.requestWillBeSent"]

    def errors(self):
        found = []
        for it in self.events:
            if it.get("method") == "Runtime.exceptionThrown":
                found.append(json.dumps(it["params"]["exceptionDetails"])[:400])
            if it.get("method") == "Log.entryAdded" and it["params"]["entry"]["level"] == "error":
                found.append(it["params"]["entry"]["text"][:400])
            if it.get("method") == "Runtime.consoleAPICalled" and it["params"]["type"] == "error":
                found.append(json.dumps(it["params"]["args"])[:400])
        return found

    def close(self):
        try:
            self.ws.close()
        except Exception:
            pass
        if self.process:
            self.process.terminate()
            try:
                self.process.wait(10)
            except subprocess.TimeoutExpired:
                self.process.kill()
        for _ in range(20):
            try:
                shutil.rmtree(self.profile)
                break
            except OSError:
                time.sleep(0.3)
