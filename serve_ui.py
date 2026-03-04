from http.server import HTTPServer, SimpleHTTPRequestHandler

PORT = 8080

if __name__ == "__main__":
    print(f"Serving Robyn UI at http://localhost:{PORT}/index.html")
    HTTPServer(("0.0.0.0", PORT), SimpleHTTPRequestHandler).serve_forever()
