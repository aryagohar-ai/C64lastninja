#!/usr/bin/env python3
"""C64 NINJA - Launch the game in your browser."""
import http.server
import os
import sys
import threading
import webbrowser

PORT = 8080

def main():
    os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "web"))
    handler = http.server.SimpleHTTPRequestHandler
    handler.log_message = lambda *a: None
    server = http.server.HTTPServer(("127.0.0.1", PORT), handler)
    print(f"C64 NINJA running at http://localhost:{PORT}")
    print("Press Ctrl+C to quit.")
    threading.Timer(0.5, lambda: webbrowser.open(f"http://localhost:{PORT}")).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down.")
        server.shutdown()

if __name__ == "__main__":
    main()
