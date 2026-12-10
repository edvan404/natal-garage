#!/usr/bin/env python3
"""
Natal Garage — Servidor Local Leve (v1.7)
- Zero dependências externas (100% biblioteca padrão Python 3)
- Persistência atômica em arquivo JSON (natal_garage_db.json)
- Backup automático diário em ./backups/natal_garage_AAAA-MM-DD.json (últimos 30 dias)
- Sem cache HTTP para evitar telas desatualizadas no Android/Termux
"""

import datetime
import json
import os
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlparse

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_FILE = os.path.join(BASE_DIR, "natal_garage_db.json")
BACKUP_DIR = os.path.join(BASE_DIR, "backups")
DB_LOCK = threading.Lock()


def ensure_db_file():
    if not os.path.exists(DB_FILE):
        initial = {
            "app": "Natal Garage",
            "version": "1.7",
            "updatedAt": datetime.datetime.now().isoformat(),
            "clientMeta": {},
            "records": [],
        }
        write_db_atomic(initial, create_daily_backup=False)


def read_db():
    ensure_db_file()
    with open(DB_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        data = {"records": [], "clientMeta": {}}
    data.setdefault("records", [])
    data.setdefault("clientMeta", {})
    data["dbFile"] = os.path.basename(DB_FILE)
    return data


def write_db_atomic(data, create_daily_backup=True):
    data["app"] = "Natal Garage"
    data["version"] = "1.7"
    data["updatedAt"] = datetime.datetime.now().isoformat()
    tmp_file = DB_FILE + ".tmp"
    with open(tmp_file, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp_file, DB_FILE)

    if create_daily_backup and data.get("records"):
        try:
            os.makedirs(BACKUP_DIR, exist_ok=True)
            today_str = datetime.date.today().isoformat()
            daily_path = os.path.join(BACKUP_DIR, f"natal_garage_{today_str}.json")
            if not os.path.exists(daily_path):
                with open(daily_path, "w", encoding="utf-8") as bf:
                    json.dump(data, bf, ensure_ascii=False, indent=2)
                # Mantém apenas os 30 backups diários mais recentes
                backups = sorted(
                    f for f in os.listdir(BACKUP_DIR)
                    if f.startswith("natal_garage_") and f.endswith(".json")
                )
                for old in backups[:-30]:
                    try:
                        os.remove(os.path.join(BACKUP_DIR, old))
                    except OSError:
                        pass
        except Exception as e:
            print(f"[AVISO] Falha ao criar backup diário: {e}", file=sys.stderr)


class NatalGarageHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=BASE_DIR, **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        self.send_header("Pragma", "no-cache")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(204)
        self.end_headers()

    def _send_json(self, payload, status=200):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self):
        length = int(self.headers.get("Content-Length", 0))
        if length <= 0:
            return {}
        raw = self.rfile.read(length).decode("utf-8")
        return json.loads(raw)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/api/health":
            self._send_json({"status": "ok", "version": "1.7", "dbFile": os.path.basename(DB_FILE)})
            return

        if path == "/api/db":
            with DB_LOCK:
                data = read_db()
            self._send_json(data)
            return

        # Redireciona "/" para index.html ou natal-garage_v1.7.html automaticamente
        if path == "/":
            if os.path.exists(os.path.join(BASE_DIR, "index.html")):
                self.path = "/index.html"
            elif os.path.exists(os.path.join(BASE_DIR, "natal-garage_v1.7.html")):
                self.path = "/natal-garage_v1.7.html"

        return super().do_GET()

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path

        try:
            body = self._read_json_body()
        except Exception as e:
            self._send_json({"error": f"JSON inválido: {e}"}, status=400)
            return

        if path == "/api/os":
            rec = body.get("record")
            if not rec or not rec.get("id"):
                self._send_json({"error": "Registro sem ID"}, status=400)
                return
            with DB_LOCK:
                data = read_db()
                records = data["records"]
                idx = next((i for i, r in enumerate(records) if r.get("id") == rec["id"]), None)
                if idx is not None:
                    records[idx] = rec
                else:
                    records.insert(0, rec)
                if isinstance(body.get("clientMeta"), dict):
                    data["clientMeta"].update(body["clientMeta"])
                write_db_atomic(data)
                total = len(records)
            self._send_json({"ok": True, "id": rec["id"], "total": total})
            return

        if path == "/api/os/bulk":
            incoming = body.get("records")
            if not isinstance(incoming, list):
                self._send_json({"error": "Lista records inválida"}, status=400)
                return
            with DB_LOCK:
                data = read_db()
                by_id = {r["id"]: r for r in data["records"] if r.get("id")}
                for rec in incoming:
                    if rec and rec.get("id"):
                        by_id[rec["id"]] = rec
                data["records"] = list(by_id.values())
                if isinstance(body.get("clientMeta"), dict):
                    data["clientMeta"].update(body["clientMeta"])
                write_db_atomic(data)
                total = len(data["records"])
            self._send_json({"ok": True, "total": total})
            return

        if path == "/api/meta":
            meta = body.get("clientMeta")
            if isinstance(meta, dict):
                with DB_LOCK:
                    data = read_db()
                    data["clientMeta"] = meta
                    write_db_atomic(data, create_daily_backup=False)
            self._send_json({"ok": True})
            return

        self._send_json({"error": "Endpoint não encontrado"}, status=404)

    def do_DELETE(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path.startswith("/api/os/"):
            os_id = unquote(path[len("/api/os/"):]).strip()
            if not os_id:
                self._send_json({"error": "ID não informado"}, status=400)
                return
            with DB_LOCK:
                data = read_db()
                before = len(data["records"])
                data["records"] = [r for r in data["records"] if r.get("id") != os_id]
                write_db_atomic(data)
                after = len(data["records"])
            self._send_json({"ok": True, "deleted": before - after, "total": after})
            return

        self._send_json({"error": "Endpoint não encontrado"}, status=404)

    def log_message(self, format, *args):
        # Log limpo no terminal do Termux
        sys.stdout.write(f"[NatalGarage] {self.address_string()} - {format % args}\n")
        sys.stdout.flush()


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    ensure_db_file()
    server = ThreadingHTTPServer(("0.0.0.0", port), NatalGarageHandler)
    print("=" * 54)
    print("  NATAL GARAGE — SERVIDOR LOCAL v1.7 ATIVO")
    print(f"  Acesse no navegador: http://0.0.0.0:{port}")
    print(f"  Banco de dados:      {DB_FILE}")
    print("  Para parar:          Ctrl + C")
    print("=" * 54)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nEncerrando servidor Natal Garage...")
        server.server_close()


if __name__ == "__main__":
    main()
