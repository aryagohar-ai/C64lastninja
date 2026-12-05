#!/usr/bin/env python3
"""C64 NINJA - Desktop application."""
import http.server
import os
import subprocess
import sys
import threading

PORT = 8081

def ensure_webview():
    try:
        import webview
        return webview
    except ImportError:
        print("Installing pywebview...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pywebview", "-q"])
        import webview
        return webview

def main():
    webview = ensure_webview()
    web_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")
    os.chdir(web_dir)

    handler = http.server.SimpleHTTPRequestHandler
    handler.log_message = lambda *a: None
    server = http.server.HTTPServer(("127.0.0.1", PORT), handler)
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()

    webview.create_window(
        "C64 NINJA",
        f"http://127.0.0.1:{PORT}",
        width=960,
        height=640,
        resizable=True,
        background_color="#706deb",
    )
    webview.start()
    server.shutdown()

if __name__ == "__main__":
    main()
