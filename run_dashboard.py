import http.server
import socketserver
import webbrowser
import os
import threading
import sys

PORT = 8000

class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        # Serve the current directory so that /game_ops_output.json is available
        super().__init__(*args, directory=".", **kwargs)

def start_server():
    with socketserver.TCPServer(("", PORT), Handler) as httpd:
        print(f"Serving dashboard at http://localhost:{PORT}/ui/index.html")
        httpd.serve_forever()

if __name__ == "__main__":
    # Ensure game.py output is generated
    if not os.path.exists("game_ops_output.json"):
        print("Generating game_ops_output.json from game.py...")
        os.system(f"{sys.executable} game.py")
        
    server_thread = threading.Thread(target=start_server, daemon=True)
    server_thread.start()
    
    url = f"http://localhost:{PORT}/ui/index.html"
    print(f"Opening {url} in your browser...")
    webbrowser.open(url)
    
    try:
        input("Press Enter to stop the server...\n")
    except KeyboardInterrupt:
        pass
    print("Server stopped.")
