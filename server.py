import http.server
import socket
import os
import webbrowser
import sys
import threading

PORT = 8080
DIRECTORY = os.path.dirname(os.path.abspath(__file__))


class CustomHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DIRECTORY, **kwargs)

    def do_GET(self):
        # Route clean URL /portfolio and /portfolio/ to /portfolio.html
        if self.path == '/portfolio' or self.path == '/portfolio/':
            self.path = '/portfolio.html'
        elif self.path.startswith('/portfolio?'):
            self.path = '/portfolio.html?' + self.path.split('?', 1)[1]
        elif self.path == '/favicon.ico':
            self.path = '/logo.png'
        try:
            super().do_GET()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    def end_headers(self):
        # Enable CORS and caching headers
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Cache-Control', 'no-cache, must-revalidate')
        super().end_headers()

    def guess_type(self, path):
        if path.endswith('.webp'):
            return 'image/webp'
        return super().guess_type(path)


class ThreadedHTTPServerV4(http.server.ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True
    request_queue_size = 128


class ThreadedHTTPServerV6(http.server.ThreadingHTTPServer):
    address_family = socket.AF_INET6
    allow_reuse_address = True
    daemon_threads = True
    request_queue_size = 128

    def server_bind(self):
        # Bind IPv6-only so IPv4 server can bind 0.0.0.0:PORT independently
        self.socket.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 1)
        super().server_bind()


def main():
    os.chdir(DIRECTORY)
    servers = []

    try:
        srv_v4 = ThreadedHTTPServerV4(("0.0.0.0", PORT), CustomHTTPRequestHandler)
        servers.append(("IPv4 0.0.0.0", srv_v4))
    except OSError as e:
        print(f"[WARN] No se pudo enlazar IPv4 en puerto {PORT}: {e}", flush=True)

    try:
        srv_v6 = ThreadedHTTPServerV6(("::", PORT), CustomHTTPRequestHandler)
        servers.append(("IPv6 ::", srv_v6))
    except OSError as e:
        print(f"[WARN] No se pudo enlazar IPv6 en puerto {PORT}: {e}", flush=True)

    if not servers:
        print(f"[ERROR] No se pudo iniciar el servidor en el puerto {PORT}.", file=sys.stderr, flush=True)
        sys.exit(1)

    url = f"http://localhost:{PORT}"
    print("============================================================", flush=True)
    print("  Zoukei Web Server iniciado exitosamente", flush=True)
    print(f"  URL: {url}", flush=True)
    print(f"  Portfolio: {url}/portfolio", flush=True)
    print(f"  Directorio: {DIRECTORY}", flush=True)
    print(f"  Sockets activos: {', '.join(name for name, _ in servers)}", flush=True)
    print("  Presiona Ctrl+C para detener el servidor", flush=True)
    print("============================================================", flush=True)

    if "--no-open" not in sys.argv:
        try:
            webbrowser.open(url)
        except Exception:
            pass

    threads = []
    for _, srv in servers[1:]:
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        threads.append(t)

    try:
        servers[0][1].serve_forever()
    except KeyboardInterrupt:
        print("\nServidor detenido.", flush=True)
    finally:
        for _, srv in servers:
            try:
                srv.shutdown()
                srv.server_close()
            except Exception:
                pass


if __name__ == '__main__':
    main()
