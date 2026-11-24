"""Local demo web portal for Playwright booking automation showcase."""
from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs

DEFAULT_SLOTS = [
    {"id": "slot-1", "room": "Sala Paulista", "time": "09:00", "status": "OCCUPIED"},
    {"id": "slot-2", "room": "Sala Paulista", "time": "10:00", "status": "AVAILABLE"},
    {"id": "slot-3", "room": "Sala Faria Lima", "time": "09:00", "status": "AVAILABLE"},
    {"id": "slot-4", "room": "Cabine Silenciosa", "time": "14:00", "status": "AVAILABLE"},
]


class DemoPortalServer:
    """Thread-safe local HTTP booking portal (login + slot listing + reservation)."""

    def __init__(self, host: str = "127.0.0.1", port: int = 0) -> None:
        self.slots = [dict(s) for s in DEFAULT_SLOTS]
        self.authenticated = False
        parent = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, format: str, *args) -> None:  # noqa: A002
                pass

            def _send(self, content: str, content_type: str = "text/html; charset=utf-8", status: int = 200) -> None:
                data = content.encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_GET(self) -> None:
                if self.path == "/api/slots":
                    self._send(json.dumps(parent.slots), "application/json; charset=utf-8")
                    return
                if self.path == "/login" or not parent.authenticated:
                    self._send(
                        """<!doctype html><html><body>
                        <h1>Coworking Demo Portal</h1>
                        <form method="POST" action="/login">
                          <input id="username" name="username" placeholder="E-mail" />
                          <input id="password" name="password" type="password" />
                          <button id="login-btn" type="submit">Entrar</button>
                        </form></body></html>"""
                    )
                    return
                rows = "".join(
                    f"""<tr data-slot-id="{s['id']}" data-room="{s['room']}" data-time="{s['time']}" data-status="{s['status']}">
                    <td>{s['room']}</td><td>{s['time']}</td><td class="status">{s['status']}</td>
                    <td>{f'<form method="POST" action="/book"><input type="hidden" name="slot_id" value="{s["id"]}" /><button type="submit">Reservar</button></form>' if s['status'] == 'AVAILABLE' else '-'}</td>
                    </tr>"""
                    for s in parent.slots
                )
                self._send(f"<!doctype html><html><body><h1>Salas Disponíveis</h1><table>{rows}</table></body></html>")

            def do_POST(self) -> None:
                length = int(self.headers.get("Content-Length", "0"))
                form = parse_qs(self.rfile.read(length).decode("utf-8"))
                if self.path == "/login":
                    parent.authenticated = True
                    self.send_response(302)
                    self.send_header("Location", "/slots")
                    self.end_headers()
                    return
                if self.path == "/book":
                    slot_id = (form.get("slot_id") or [""])[0]
                    for s in parent.slots:
                        if s["id"] == slot_id and s["status"] == "AVAILABLE":
                            s["status"] = "BOOKED"
                            break
                    self.send_response(302)
                    self.send_header("Location", "/slots")
                    self.end_headers()
                    return
                self.send_error(404)

        self._httpd = HTTPServer((host, port), Handler)
        self.url = f"http://{host}:{self._httpd.server_address[1]}"
        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)

    def start(self) -> str:
        self._thread.start()
        return self.url

    def stop(self) -> None:
        self._httpd.shutdown()
        self._httpd.server_close()
