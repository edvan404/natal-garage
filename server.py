#!/usr/bin/env python3
# ==============================================================================
# Projeto: Natal Garage — Servidor Local Leve (v1.7.1 - Hardening)
# Concepção, Arquitetura e Infraestrutura: Edvan Carvalho de Oliveira
# Implementação de Código: Gerado com apoio de Inteligência Artificial (Copiloto)
# ==============================================================================
"""
Natal Garage — Servidor Local Leve (v1.7.1)
- Zero dependências externas (100% biblioteca padrão Python 3)
- Allowlist explícita de arquivos HTML (bloqueia acesso direto a .json, .py e backups/)
- Persistência atômica em arquivo JSON (natal_garage_db.json)
- Backup automático diário em ./backups/natal_garage_AAAA-MM-DD.json (últimos 30 dias)
"""

import datetime
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlparse

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_FILE = os.path.join(BASE_DIR, "natal_garage_db.json")
BACKUP_DIR = os.path.join(BASE_DIR, "backups")
PID_FILE = os.path.join(BASE_DIR, "server.pid")
LOG_FILE = os.path.join(BASE_DIR, "server.log")

# Garante saída válida quando executado via pythonw.exe (sem console no Windows)
if sys.stdout is None:
    sys.stdout = open(LOG_FILE, "a", encoding="utf-8", buffering=1)
if sys.stderr is None:
    sys.stderr = sys.stdout

DB_LOCK = threading.Lock()

# Apenas estes arquivos estáticos podem ser entregues via HTTP GET
ALLOWED_HTML_FILES = ("index.html", "natal-garage_v1.7.html")
MAX_BODY_BYTES = 15 * 1024 * 1024  # 15 MB (comporta registros com fotos de vistoria)


def ensure_db_file():
    if not os.path.exists(DB_FILE):
        initial = {
            "app": "Natal Garage",
            "version": "1.7.1",
            "updatedAt": datetime.datetime.now().isoformat(),
            "clientMeta": {},
            "records": [],
        }
        write_db_atomic(initial, create_daily_backup=False)


def read_db():
    ensure_db_file()
    try:
        with open(DB_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        raise RuntimeError(
            f"Arquivo {os.path.basename(DB_FILE)} corrompido ({e}). Restaure a partir de ./backups/."
        ) from e

    if not isinstance(data, dict):
        data = {"records": [], "clientMeta": {}}
    data.setdefault("records", [])
    data.setdefault("clientMeta", {})
    data["dbFile"] = os.path.basename(DB_FILE)
    return data


def write_db_atomic(data, create_daily_backup=True):
    data["app"] = "Natal Garage"
    data["version"] = "1.7.1"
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


def _is_valid_record(rec):
    if not isinstance(rec, dict):
        return False
    rec_id = rec.get("id")
    return isinstance(rec_id, (str, int)) and str(rec_id).strip() != ""


class NatalGarageHandler(BaseHTTPRequestHandler):
    def _send_common_headers(self):
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        self.send_header("Pragma", "no-cache")
        self.send_header("X-Content-Type-Options", "nosniff")

        origin = self.headers.get("Origin")
        host = self.headers.get("Host")
        allowed_origins = {f"http://{host}", f"https://{host}", "null"} if host else {"null"}
        if origin in allowed_origins:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")

        self.send_header("Access-Control-Allow-Methods", "GET, POST, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def do_OPTIONS(self):
        self.send_response(204)
        self._send_common_headers()
        self.end_headers()

    def _send_json(self, payload, status=200):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self._send_common_headers()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _serve_allowed_html(self, filename):
        target_path = os.path.join(BASE_DIR, filename)
        if not os.path.isfile(target_path):
            self._send_json({"error": "Interface HTML não encontrada"}, status=404)
            return
        with open(target_path, "rb") as f:
            content = f.read()
        self.send_response(200)
        self._send_common_headers()
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def _read_json_body(self):
        raw_len = self.headers.get("Content-Length", "0")
        try:
            length = int(raw_len)
        except ValueError as e:
            raise ValueError("Content-Length inválido") from e

        if length < 0:
            raise ValueError("Content-Length negativo")
        if length > MAX_BODY_BYTES:
            raise OverflowError(f"Payload excede o limite de {MAX_BODY_BYTES // (1024 * 1024)} MB")
        if length == 0:
            return {}

        raw = self.rfile.read(length).decode("utf-8")
        parsed = json.loads(raw)
        if not isinstance(parsed, dict):
            raise ValueError("O corpo JSON deve ser um objeto")
        return parsed

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/api/health":
            self._send_json({"status": "ok", "version": "1.7.1", "dbFile": os.path.basename(DB_FILE)})
            return

        if path == "/api/db":
            try:
                with DB_LOCK:
                    data = read_db()
                self._send_json(data)
            except RuntimeError as e:
                self._send_json({"error": str(e)}, status=500)
            return

        # Serve apenas a interface HTML permitida
        if path == "/":
            for candidate in ALLOWED_HTML_FILES:
                if os.path.isfile(os.path.join(BASE_DIR, candidate)):
                    self._serve_allowed_html(candidate)
                    return
            self._send_json({"error": "Nenhum arquivo HTML principal encontrado"}, status=404)
            return

        clean_name = path.lstrip("/")
        if clean_name in ALLOWED_HTML_FILES:
            self._serve_allowed_html(clean_name)
            return

        # Bloqueia acesso direto a natal_garage_db.json, backups/, server.py, .log, etc.
        self._send_json({"error": "Acesso negado"}, status=403)

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path

        try:
            body = self._read_json_body()
        except OverflowError as e:
            self._send_json({"error": str(e)}, status=413)
            return
        except Exception as e:
            self._send_json({"error": f"JSON inválido: {e}"}, status=400)
            return

        if path == "/api/os":
            rec = body.get("record")
            if not _is_valid_record(rec):
                self._send_json({"error": "Registro inválido ou sem ID"}, status=400)
                return
            try:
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
            except RuntimeError as e:
                self._send_json({"error": str(e)}, status=500)
            return

        if path == "/api/os/bulk":
            incoming = body.get("records")
            if not isinstance(incoming, list):
                self._send_json({"error": "Lista records inválida"}, status=400)
                return
            try:
                with DB_LOCK:
                    data = read_db()
                    by_id = {r["id"]: r for r in data["records"] if _is_valid_record(r)}
                    for rec in incoming:
                        if _is_valid_record(rec):
                            by_id[rec["id"]] = rec
                    data["records"] = list(by_id.values())
                    if isinstance(body.get("clientMeta"), dict):
                        data["clientMeta"].update(body["clientMeta"])
                    write_db_atomic(data)
                    total = len(data["records"])
                self._send_json({"ok": True, "total": total})
            except RuntimeError as e:
                self._send_json({"error": str(e)}, status=500)
            return

        if path == "/api/meta":
            meta = body.get("clientMeta")
            if not isinstance(meta, dict):
                self._send_json({"error": "clientMeta deve ser um objeto"}, status=400)
                return
            try:
                with DB_LOCK:
                    data = read_db()
                    data["clientMeta"] = meta
                    write_db_atomic(data, create_daily_backup=False)
                self._send_json({"ok": True})
            except RuntimeError as e:
                self._send_json({"error": str(e)}, status=500)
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
            try:
                with DB_LOCK:
                    data = read_db()
                    before = len(data["records"])
                    data["records"] = [r for r in data["records"] if str(r.get("id")) != os_id]
                    write_db_atomic(data)
                    after = len(data["records"])
                self._send_json({"ok": True, "deleted": before - after, "total": after})
            except RuntimeError as e:
                self._send_json({"error": str(e)}, status=500)
            return

        self._send_json({"error": "Endpoint não encontrado"}, status=404)

    def log_message(self, format, *args):
        if sys.stdout is not None:
            sys.stdout.write(f"[NatalGarage] {self.address_string()} - {format % args}\n")
            sys.stdout.flush()


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    ensure_db_file()
    try:
        server = ThreadingHTTPServer(("0.0.0.0", port), NatalGarageHandler)
    except OSError as e:
        print(f"[ERRO] Não foi possível abrir a porta {port}: {e}", file=sys.stderr)
        sys.exit(1)

    with open(PID_FILE, "w", encoding="ascii") as pf:
        pf.write(str(os.getpid()))

    print("=" * 56)
    print("  NATAL GARAGE — SERVIDOR LOCAL v1.7.1 ATIVO (BLINDADO)")
    print(f"  PID do processo:     {os.getpid()}")
    print(f"  Acesse no navegador: http://0.0.0.0:{port}")
    print(f"  Banco de dados:      {DB_FILE}")
    print("  Para parar:          Ctrl + C ou Parar_Natal_Garage.vbs")
    print("=" * 56)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nEncerrando servidor Natal Garage...")
    finally:
        server.server_close()
        try:
            if os.path.exists(PID_FILE):
                os.remove(PID_FILE)
        except OSError:
            pass


if __name__ == "__main__":
    main()
