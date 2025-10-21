import os
import sys
import socket
import mimetypes
import datetime
import threading
import time
from urllib.parse import unquote, quote
from typing import Dict, List


def load_env():
    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env')
    if os.path.exists(env_path):
        with open(env_path, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    os.environ[key.strip()] = value.strip()


load_env()

PORT = int(os.environ.get("PORT", "8000"))
HOST = os.environ.get("HOST", "0.0.0.0")
ALLOWED_EXTENSIONS = {".html", ".png", ".pdf"}
SERVER_NAME = "MinimalHTTP/1.0 (lab2)"
MAX_WORKERS = int(os.environ.get("MAX_WORKERS", "16"))
REQUESTS_PER_SECOND = 5
TIME_WINDOW = 1.0

# Per-path hit counter and locks
COUNTS: Dict[str, int] = {}
COUNTS_LOCK = threading.Lock()
# Per-client rate limiting
client_requests: Dict[str, List[float]] = {}
requests_lock = threading.Lock()

# Ensure common types even in slim envs
mimetypes.init()
mimetypes.add_type("application/pdf", ".pdf")
mimetypes.add_type("image/png", ".png")
mimetypes.add_type("text/html", ".html")

# Paths (relative to this file)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")
LOGS_DIR = os.path.join(BASE_DIR, "logs")

# ---------- Helpers ----------


def setup_logging():
    """Create logs directory and return log file path."""
    os.makedirs(LOGS_DIR, exist_ok=True)
    today = datetime.datetime.now().strftime('%Y-%m-%d')
    return os.path.join(LOGS_DIR, f"server-{today}.log")


def log_message(message: str, log_file: str):
    """Write message to both console (for Docker logs) and log file."""
    print(message)  # For Docker logs
    try:
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(message + "\n")
    except Exception:
        pass  # Don't crash server if logging fails


def is_subpath(child: str, parent: str) -> bool:
    """Return True if child is within parent (prevents path traversal)."""
    child_real = os.path.realpath(child)
    parent_real = os.path.realpath(parent)
    try:
        return os.path.commonpath([child_real, parent_real]) == parent_real
    except ValueError:
        return False


def format_size(n: int) -> str:
    """Human-friendly file sizes."""
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if n < 1024:
            return f"{n:.1f} {unit}"
        n /= 1024.0
    return f"{n:.1f} PB"

def bump_count(path_key: str):
    """Thread-safe bump of hit counter for a path."""
    with COUNTS_LOCK:
        current = COUNTS.get(path_key, 0)
        COUNTS[path_key] = current + 1

def allow_request(ip: str) -> bool:
    """Check if request from IP should be allowed based on rate limit."""
    now = time.time()
    with requests_lock:
        if ip not in client_requests:
            client_requests[ip] = []
        timestamps = client_requests[ip]
        # Clean old timestamps beyond window
        client_requests[ip] = [t for t in timestamps if now - t < TIME_WINDOW]
        # Check limit
        if len(client_requests[ip]) < REQUESTS_PER_SECOND:
            client_requests[ip].append(now)
            return True
        return False


def http_date(ts: float = None) -> str:
    """RFC 1123 date for HTTP headers."""
    dt = datetime.datetime.now(datetime.timezone.utc) if ts is None else datetime.datetime.fromtimestamp(
        ts, datetime.timezone.utc)
    return dt.strftime("%a, %d %b %Y %H:%M:%S GMT")


def read_template(name: str) -> str:
    path = os.path.join(TEMPLATES_DIR, name)
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def build_headers(status_line: str, headers: Dict[str, str]) -> bytes:
    head = [f"HTTP/1.1 {status_line}"]
    for k, v in headers.items():
        head.append(f"{k}: {v}")
    head.append("")  # blank line
    return ("\r\n".join(head) + "\r\n").encode("utf-8")


def send_response(conn: socket.socket, status: str, headers: Dict[str, str], body: bytes = b""):
    try:
        # Always include server + date + connection
        base = {
            "Server": SERVER_NAME,
            "Date": http_date(),
            "Connection": "close",
        }
        # Content-Length is required for HTTP/1.1 here since we close connection
        if body is not None and "Content-Length" not in headers:
            base["Content-Length"] = str(len(body))
        base.update(headers or {})
        conn.sendall(build_headers(status, base))
        if body:
            conn.sendall(body)
    except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
        # Client disconnected, ignore silently
        pass


def redirect_dir(conn: socket.socket, location: str):
    html = f"""<!doctype html>
<html><head><meta charset="utf-8"><title>Moved</title></head>
<body><p>Moved to <a href="{location}">{location}</a></p></body></html>
""".encode("utf-8")
    send_response(
        conn,
        "301 Moved Permanently",
        {
            "Location": location,
            "Content-Type": "text/html; charset=utf-8",
            "Content-Length": str(len(html)),
        },
        html,
    )


def send_404(conn: socket.socket, req_path: str):
    tpl = read_template("404.html")
    html = tpl.replace("{{path}}", req_path).encode("utf-8")
    send_response(
        conn,
        "404 Not Found",
        {"Content-Type": "text/html; charset=utf-8"},
        html,
    )


def render_listing(req_path: str, abs_dir: str) -> bytes:
    """
    Build a directory listing by filling templates/listing.html.
    We generate <tr> rows and inject them into {{rows}} placeholder.
    Now also shows hit counter per path.
    """
    try:
        entries = sorted(os.listdir(abs_dir))
    except OSError:
        # no socket access here
        return f"<html><body><h1>404 Not Found</h1><p>{req_path}</p></body></html>".encode("utf-8")

    rows = []
    # Add parent link if not root
    if req_path != "/":
        parent = req_path.rstrip("/").rsplit("/", 1)[0]
        parent = "/" if parent == "" else parent + "/"
        rows.append(
            f'<tr class="up"><td><a href="{quote(parent)}">..</a></td>'
            f'<td>—</td><td>—</td><td>—</td></tr>'
        )

    for name in entries:
        full = os.path.join(abs_dir, name)
        is_dir = os.path.isdir(full)
        href = quote(name) + ("/" if is_dir else "")
        size = "—" if is_dir else format_size(os.path.getsize(full))
        ts = os.path.getmtime(full)
        mtime = datetime.datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M")
        row_class = "dir" if is_dir else "file"
        display = name + ("/" if is_dir else "")
        child_req_path = req_path + (name + "/" if is_dir else name)
        hits = COUNTS.get(child_req_path, 0)
        rows.append(
            f'<tr class="{row_class}">' 
            f'<td><a href="{href}">{display}</a></td>'
            f'<td>{size}</td><td>{mtime}</td><td>{hits}</td>'
            f"</tr>"
        )

    tpl = read_template("listing.html")
    html = (
        tpl
        .replace("{{title}}", f"Index of {req_path}")
        .replace("{{path}}", req_path)
        .replace("{{rows}}", "\n".join(rows))
        .encode("utf-8")
    )
    return html


def serve_file(conn: socket.socket, abs_path: str):
    ext = os.path.splitext(abs_path)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        send_404(conn, os.path.basename(abs_path))
        return
    mime, _ = mimetypes.guess_type(abs_path)
    if not mime:
        send_404(conn, os.path.basename(abs_path))
        return
    with open(abs_path, "rb") as f:
        body = f.read()
    send_response(conn, "200 OK", {"Content-Type": mime}, body)


def send_429(conn: socket.socket):
    tpl = read_template("429.html")
    html = tpl.encode("utf-8")
    send_response(
        conn,
        "429 Too Many Requests",
        {
            "Content-Type": "text/html; charset=utf-8",
            "Retry-After": "1",
            "Content-Length": str(len(html)),
            "Connection": "close",
        },
        html,
    )

def handle_request(conn: socket.socket, addr, content_root: str):
    method = "UNKNOWN"
    target = "/"
    status_code = "500"

    client_ip = addr[0]
    # Rate limiting
    if not allow_request(client_ip):
        status_code = "429"
        send_429(conn)
        try:
            conn.close()
        except Exception:
            pass
        return

    # Simulate work (for concurrency/race condition demo)
    time.sleep(1)

    try:
        data = conn.recv(8192)
        if not data:
            return
        # get the first line only
        first = data.split(b"\r\n", 1)[0].decode(errors="replace")
        parts = first.split()
        if len(parts) != 3:
            status_code = "400"
            send_response(conn, "400 Bad Request", {
                          "Content-Type": "text/plain"}, b"Bad Request")
            return

        method, target, version = parts
        if method != "GET":
            status_code = "405"
            send_response(
                conn,
                "405 Method Not Allowed",
                {"Allow": "GET", "Content-Type": "text/plain"},
                b"Only GET is allowed",
            )
            return

        # basic target sanity + decode %xx
        if not target.startswith("/"):
            target = "/"
        path = unquote(target)
        bump_count(path)

        # Map URL -> filesystem under content_root
        rel = path.lstrip("/")
        abs_requested = os.path.realpath(os.path.join(content_root, rel))

        # prevent traversal
        if not is_subpath(abs_requested, content_root):
            status_code = "404"
            send_404(conn, path)
            return

        # directory?
        if os.path.isdir(abs_requested):
            # enforce trailing slash for dirs
            if not path.endswith("/"):
                status_code = "301"
                redirect_dir(conn, path + "/")
                return
            # render listing
            status_code = "200"
            body = render_listing(path, abs_requested)
            send_response(conn, "200 OK", {
                          "Content-Type": "text/html; charset=utf-8"}, body)
            return

        # file?
        if os.path.isfile(abs_requested):
            ext = os.path.splitext(abs_requested)[1].lower()
            if ext not in ALLOWED_EXTENSIONS:
                status_code = "404"
                send_404(conn, path)
                return
            status_code = "200"
            serve_file(conn, abs_requested)
            return

        # not found
        status_code = "404"
        send_404(conn, path)

    except Exception as e:
        # Minimal 500 - but only if connection is still alive
        status_code = "500"
        try:
            msg = f"Internal Server Error\n{e}".encode(
                "utf-8", errors="ignore")
            send_response(conn, "500 Internal Server Error", {
                          "Content-Type": "text/plain"}, msg)
        except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
            # Client already disconnected, can't send error response
            pass
    finally:
        # Log the request in Apache/nginx style
        timestamp = datetime.datetime.now().strftime('%d/%b/%Y %H:%M:%S')
        log_msg = f'{addr[0]} - - [{timestamp}] "{method} {target} HTTP/1.1" {status_code} -'
        log_message(log_msg, getattr(handle_request, 'log_file', '/tmp/server.log'))
        try:
            conn.close()
        except:
            pass


def main():
    if len(sys.argv) != 2:
        print("Usage: python server.py <directory_to_serve>")
        sys.exit(1)

    content_root = os.path.abspath(sys.argv[1])
    if not os.path.isdir(content_root):
        print(f"Error: '{content_root}' is not a directory.")
        sys.exit(1)

    # Setup logging
    log_file = setup_logging()
    handle_request.log_file = log_file  # Attach to function for access

    # TCP/IPv4
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind((HOST, PORT))
    s.listen(MAX_WORKERS)

    startup_msg = f"Server started - Serving: {content_root} on {HOST}:{PORT} (concurrent mode)"
    log_message(startup_msg, log_file)
    log_message(f"URL: http://{HOST}:{PORT}/", log_file)
    log_message("Press Ctrl+C to stop", log_file)

    try:
        while True:
            conn, addr = s.accept()
            # Spawn a thread for each connection
            thread = threading.Thread(target=handle_request, args=(conn, addr, content_root), daemon=True)
            thread.start()
    except KeyboardInterrupt:
        log_message("\nShutting down server.", log_file)
    finally:
        s.close()


if __name__ == "__main__":
    main()
