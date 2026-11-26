"""Local demo web portal for Playwright booking automation showcase."""
from __future__ import annotations

import html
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

PORTAL_CSS = """
  :root, [data-theme="dark"] {
    --bg: #050a0f;
    --surface: #0b1219;
    --surface-2: #111b24;
    --surface-hover: #172430;
    --text: #f0f7fc;
    --muted: #9ab3c8;
    --accent: #d4f1ff;
    --accent-ink: #050a0f;
    --accent-soft: rgba(212, 241, 255, 0.11);
    --accent-border: rgba(212, 241, 255, 0.34);
    --border: rgba(212, 241, 255, 0.14);
    --ok-bg: rgba(52, 211, 153, 0.15);
    --ok-text: #6ee7b7;
    --info-bg: rgba(56, 189, 248, 0.15);
    --info-text: #7dd3fc;
    --err-bg: rgba(248, 113, 113, 0.15);
    --err-text: #fca5a5;
  }
  [data-theme="light"] {
    --bg: #f0f7fc;
    --surface: #ffffff;
    --surface-2: #e3eef6;
    --surface-hover: #d5e5f1;
    --text: #050a0f;
    --muted: #395064;
    --accent: #050a0f;
    --accent-ink: #f0f7fc;
    --accent-soft: rgba(5, 10, 15, 0.08);
    --accent-border: rgba(5, 10, 15, 0.3);
    --border: rgba(5, 10, 15, 0.14);
    --ok-bg: #ecfdf5;
    --ok-text: #047857;
    --info-bg: #e0f2fe;
    --info-text: #0369a1;
    --err-bg: #fef2f2;
    --err-text: #b91c1c;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    font-family: "Plus Jakarta Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    background: var(--bg);
    color: var(--text);
    min-height: 100vh;
    transition: background-color 0.25s ease, color 0.25s ease;
  }
  .topbar {
    padding: 16px max(24px, calc((100% - 960px) / 2));
    border-bottom: 1px solid var(--border);
    background: var(--surface);
    display: flex; align-items: center; justify-content: space-between; gap: 1rem;
  }
  .brand { display: flex; align-items: center; gap: 0.75rem; font-weight: 800; font-size: 1rem; }
  .logo {
    width: 34px; height: 34px; border-radius: 9px; background: var(--accent); color: var(--accent-ink);
    display: grid; place-items: center; font-weight: 900; font-size: 0.85rem;
  }
  .btn {
    display: inline-flex; align-items: center; justify-content: center; gap: 0.4rem;
    padding: 0.52rem 0.95rem; border-radius: 9px; border: 1px solid var(--border);
    background: var(--surface-2); color: var(--text); font: inherit; font-size: 0.82rem;
    font-weight: 700; cursor: pointer; text-decoration: none;
  }
  .btn:hover { background: var(--surface-hover); border-color: var(--accent-border); }
  .btn-primary { background: var(--accent); color: var(--accent-ink); border-color: var(--accent); }
  .btn-sm { padding: 0.38rem 0.78rem; font-size: 0.78rem; border-radius: 7px; }
  .container { width: min(960px, calc(100% - 40px)); margin: 32px auto; }
  .card {
    background: var(--surface-2); border: 1px solid var(--border); border-radius: 15px; padding: 1.4rem;
  }
  .login-wrap { display: grid; place-items: center; min-height: calc(100vh - 80px); padding: 20px; }
  .login-card {
    width: min(400px, 100%); background: var(--surface-2); border: 1px solid var(--border);
    border-left: 4px solid var(--accent); border-radius: 16px; padding: 1.8rem;
  }
  label { display: block; font-size: 0.8rem; font-weight: 600; color: var(--muted); margin: 0.85rem 0 0.3rem; }
  input {
    width: 100%; padding: 0.65rem 0.85rem; border-radius: 9px;
    border: 1px solid var(--border); background: var(--bg); color: var(--text); font: inherit;
  }
  table { width: 100%; border-collapse: collapse; margin-top: 0.75rem; font-size: 0.88rem; }
  th, td { text-align: left; padding: 0.85rem 0.75rem; border-bottom: 1px solid var(--border); }
  th { font-size: 0.72rem; color: var(--muted); text-transform: uppercase; letter-spacing: 0.06em; }
  .badge {
    display: inline-block; font-family: ui-monospace, SFMono-Regular, monospace;
    font-size: 0.72rem; font-weight: 700; padding: 0.22rem 0.62rem; border-radius: 999px;
  }
  .st-AVAILABLE { background: var(--ok-bg); color: var(--ok-text); }
  .st-BOOKED { background: var(--info-bg); color: var(--info-text); }
  .st-OCCUPIED { background: var(--err-bg); color: var(--err-text); }
  .policy-strip {
    padding: 0.9rem 1.1rem; border-radius: 12px; background: var(--surface);
    border: 1px solid var(--border); border-left: 4px solid var(--accent);
    margin-bottom: 1.15rem; font-size: 0.84rem; color: var(--muted);
  }
"""

THEME_SCRIPT = """
  <script>
    const root = document.documentElement;
    function applyTheme(t) {
      root.setAttribute("data-theme", t);
      localStorage.setItem("bk-theme", t);
      const ic = document.getElementById("themeIcon");
      const lb = document.getElementById("themeLabel");
      if (ic) ic.textContent = t === "light" ? "☾" : "☀";
      if (lb) lb.textContent = t === "light" ? "Modo Escuro" : "Modo Claro";
    }
    applyTheme(localStorage.getItem("bk-theme") || "dark");
    const btn = document.getElementById("themeToggle");
    if (btn) btn.addEventListener("click", () => {
      applyTheme(root.getAttribute("data-theme") === "dark" ? "light" : "dark");
    });
  </script>
"""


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
                        f"""<!doctype html>
                        <html lang="pt-BR" data-theme="dark">
                        <head>
                          <meta charset="utf-8" />
                          <meta name="viewport" content="width=device-width, initial-scale=1.0" />
                          <title>Coworking Demo Portal — Login</title>
                          <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;600;700;800&display=swap" rel="stylesheet" />
                          <style>{PORTAL_CSS}</style>
                        </head>
                        <body>
                          <header class="topbar">
                            <div class="brand"><span class="logo">CW</span> Coworking Demo Portal</div>
                            <button id="themeToggle" class="btn" type="button" style="border-radius:999px">
                              <span id="themeIcon">☀</span> <span id="themeLabel">Modo Claro</span>
                            </button>
                          </header>
                          <main class="login-wrap">
                            <form class="login-card" method="POST" action="/login">
                              <h1 style="margin:0 0 0.3rem;font-size:1.25rem">Acesso Corporativo</h1>
                              <p style="margin:0 0 0.8rem;font-size:0.84rem;color:var(--muted)">Portal alvo local para demonstração do robô Playwright.</p>
                              <label for="username">E-mail Corporativo</label>
                              <input id="username" name="username" value="bot@demo.local" placeholder="E-mail" required />
                              <label for="password">Senha</label>
                              <input id="password" name="password" type="password" value="demo1234" required />
                              <button id="login-btn" class="btn btn-primary" style="width:100%;margin-top:1.25rem;padding:0.72rem" type="submit">Entrar no Portal</button>
                            </form>
                          </main>
                          {THEME_SCRIPT}
                        </body>
                        </html>"""
                    )
                    return

                rows = "".join(
                    f"""<tr data-slot-id="{html.escape(s['id'])}" data-room="{html.escape(s['room'])}" data-time="{html.escape(s['time'])}" data-status="{html.escape(s['status'])}">
                    <td><strong>{html.escape(s['room'])}</strong><br/><span style="font-size:0.75rem;color:var(--muted)">ID: {html.escape(s['id'])}</span></td>
                    <td><strong>{html.escape(s['time'])}</strong></td>
                    <td class="status"><span class="badge st-{html.escape(s['status'])}">{html.escape(s['status'])}</span></td>
                    <td>{f'<form method="POST" action="/book" style="margin:0"><input type="hidden" name="slot_id" value="{html.escape(s["id"])}" /><button class="btn btn-sm btn-primary" type="submit">Reservar</button></form>' if s['status'] == 'AVAILABLE' else '<span style="color:var(--muted)">Indisponível</span>'}</td>
                    </tr>"""
                    for s in parent.slots
                )
                self._send(
                    f"""<!doctype html>
                    <html lang="pt-BR" data-theme="dark">
                    <head>
                      <meta charset="utf-8" />
                      <meta name="viewport" content="width=device-width, initial-scale=1.0" />
                      <title>Salas Disponíveis — Coworking Demo Portal</title>
                      <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;600;700;800&display=swap" rel="stylesheet" />
                      <style>{PORTAL_CSS}</style>
                    </head>
                    <body>
                      <header class="topbar">
                        <div class="brand"><span class="logo">CW</span> Coworking Demo Portal · Grade de Salas</div>
                        <div style="display:flex;gap:0.5rem;align-items:center">
                          <form method="POST" action="/reset" style="margin:0">
                            <button class="btn" type="submit">Resetar Grade</button>
                          </form>
                          <button id="themeToggle" class="btn" type="button" style="border-radius:999px">
                            <span id="themeIcon">☀</span> <span id="themeLabel">Modo Claro</span>
                          </button>
                        </div>
                      </header>
                      <main class="container">
                        <div class="policy-strip">
                          <strong style="color:var(--text)">Motor de Fallback RPA:</strong> se <em>Sala Paulista · 09:00</em> estiver <code>OCCUPIED</code>, o robô prioriza automaticamente a sala alternativa no mesmo horário preferencial (<em>Sala Faria Lima · 09:00</em>).
                        </div>
                        <section class="card">
                          <h1 style="margin:0 0 0.25rem;font-size:1.25rem">Salas Disponíveis</h1>
                          <p style="margin:0 0 0.6rem;font-size:0.84rem;color:var(--muted)">Clique manualmente para testar ou execute <code>python -m src.cli --demo</code>.</p>
                          <table>
                            <thead>
                              <tr><th>Espaço</th><th>Horário</th><th>Status</th><th>Ação</th></tr>
                            </thead>
                            <tbody>{rows}</tbody>
                          </table>
                        </section>
                      </main>
                      {THEME_SCRIPT}
                    </body>
                    </html>"""
                )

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
                if self.path == "/reset":
                    parent.slots = [dict(s) for s in DEFAULT_SLOTS]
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
