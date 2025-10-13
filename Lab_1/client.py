import os
import sys
import socket
from urllib.parse import quote


def recv_all(sock: socket.socket) -> bytes:
    """Receive all data from socket until connection closes."""
    chunks = []
    while True:
        b = sock.recv(4096)
        if not b:
            break
        chunks.append(b)
    return b"".join(chunks)


def fetch(host: str, port: int, path: str) -> bytes:
    """Send HTTP GET request and return raw response."""
    if not path.startswith("/"):
        path = "/" + path
    req = (
        f"GET {quote(path, safe='/')} HTTP/1.1\r\n"
        f"Host: {host}:{port}\r\n"
        "Connection: close\r\n"
        "\r\n"
    ).encode("ascii")
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.connect((host, port))
        s.sendall(req)
        return recv_all(s)


def parse_http(resp: bytes):
    """Parse HTTP response into status, headers, and body."""
    head, sep, body = resp.partition(b"\r\n\r\n")
    if not sep:
        head, sep, body = resp.partition(b"\n\n")
        if not sep:
            raise RuntimeError("Malformed HTTP response")
    lines = head.split(b"\r\n") if b"\r\n" in head else head.split(b"\n")
    status = lines[0].decode(
        "iso-8859-1", "replace") if lines else "HTTP/1.1 ???"
    headers = {}
    for line in lines[1:]:
        if b":" in line:
            k, v = line.split(b":", 1)
            headers[k.decode().strip().lower()] = v.decode().strip()
    return status, headers, body


def save_file(directory: str, request_path: str, data: bytes) -> str:
    """Save file to directory, handling duplicates and HTML detection."""
    os.makedirs(directory, exist_ok=True)
    name = os.path.basename(request_path.rstrip("/")) or "downloaded_file"

    if "." not in name and name != "downloaded_file":
        try:
            text_content = data.decode("utf-8", errors="ignore").lower()
            if "<html" in text_content or "<!doctype html" in text_content:
                name += ".html"
        except:
            pass

    out = os.path.join(directory, name)

    # Handle duplicate files
    if os.path.exists(out):
        base, ext = os.path.splitext(name)
        counter = 1
        while os.path.exists(out):
            new_name = f"{base}({counter}){ext}"
            out = os.path.join(directory, new_name)
            counter += 1

    with open(out, "wb") as f:
        f.write(data)
    return out


def main():
    """Main function to handle HTTP client requests with redirects."""
    if len(sys.argv) != 5:
        print("Usage: client.py server_host server_port url_path directory")
        sys.exit(1)

    host, port, path, outdir = sys.argv[1], int(
        sys.argv[2]), sys.argv[3], sys.argv[4]

    for _ in range(3):
        resp = fetch(host, port, path)
        status, headers, body = parse_http(resp)
        print(status)

        if status.startswith("HTTP/1.1 301") or status.startswith("HTTP/1.1 302"):
            loc = headers.get("location")
            if not loc:
                break
            path = loc if loc.startswith("/") else "/" + loc
            continue

        ctype = headers.get("content-type", "application/octet-stream").lower()

        if status.startswith("HTTP/1.1 200"):
            if ctype.startswith("text/html"):
                saved_path = save_file(outdir, path, body)
                print(f"Saved HTML: {saved_path}")
                print("Content:")
                print(body.decode("utf-8", errors="replace"))
            elif ctype.startswith("image/png") or ctype.startswith("application/pdf"):
                print(f"Saved: {save_file(outdir, path, body)}")
            else:
                print(
                    f"Saved (type: {ctype}): {save_file(outdir, path, body)}")
            return
        else:
            print(body.decode("utf-8", errors="replace"))
            return

    print("Too many redirects.")


if __name__ == "__main__":
    main()
