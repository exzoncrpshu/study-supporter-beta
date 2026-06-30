import json
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from infra.logger import get_logger
from infra.event_bus import get_bus

log = get_logger("local_server")

class ExtensionRequestHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        # Sadece localhost'a izin veriyoruz (Güvenlik)
        if self.client_address[0] not in ('127.0.0.1', 'localhost', '::1'):
            self.send_response(403)
            self.end_headers()
            return
            
        # CORS başlıkları (Eklentiden gelen isteklere izin ver)
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        
        try:
            content_length = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_length).decode('utf-8')
            payload = json.loads(post_data)
            
            text = payload.get("text", "")
            context = payload.get("context", "")
            app_title = payload.get("app_title", "Tarayıcı Eklentisi")
            
            # Koordinatları payload'dan al, eğer yoksa 0,0 kullan 
            # (main.py'de mouse.pos ile güncelleyeceğiz)
            
            if text:
                # Thread-safe sinyal fırlat
                get_bus().extension_translate.emit(text, context, app_title)
                
            self.wfile.write(json.dumps({"status": "ok"}).encode('utf-8'))
        except Exception as e:
            log.warning(f"Local server error: {e}")

    def do_OPTIONS(self):
        # CORS preflight
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def log_message(self, format, *args):
        # HTTP loglarını gizle (konsolu kirletmesin)
        pass

class LocalAPIServer:
    def __init__(self, port=8080):
        self.port = port
        self.server = None
        self.thread = None

    def start(self):
        try:
            self.server = HTTPServer(('127.0.0.1', self.port), ExtensionRequestHandler)
            self.thread = threading.Thread(target=self.server.serve_forever, daemon=True, name="LocalAPI")
            self.thread.start()
            log.info(f"Local API Server started on port {self.port}")
        except Exception as e:
            log.warning(f"Could not start Local API on port {self.port}: {e}")

    def stop(self):
        if self.server:
            self.server.shutdown()
            self.server.server_close()
