import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread

from booklab.engine_worker import run


def test_paperless_adapter_reads_the_requested_document(tmp_path, monkeypatch):
    observed = []
    content = "Știință și înțeles. Grüße aus Köln."

    class DocumentHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            observed.append((self.path, self.headers.get("Authorization")))
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"content": content}).encode())

    monkeypatch.setenv("PAPERLESS_TOKEN", "test-fixture")
    reference = tmp_path / "document.json"
    reference.write_text('{"document_id":17}', encoding="utf-8")
    with HTTPServer(("127.0.0.1", 0), DocumentHandler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            result = run("paperless", reference, {"endpoint": f"http://127.0.0.1:{server.server_port}"})
        finally:
            server.shutdown()
            thread.join()
    assert observed == [("/api/documents/17/", "Token test-fixture")]
    assert result == {"text": content}
