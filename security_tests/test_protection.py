"""Offline regression tests with canaries; assertions never disclose their values."""
import base64
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
import zlib

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("gate", ROOT / "scripts/check_artifacts.py")
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)
USER = "canary-user-A19"
PASSWORD = 'canary-password-B27<&"'
TOKEN = "canary-token-C38-opaque"
BASIC = base64.b64encode(f"{USER}:{PASSWORD}".encode()).decode()


class Handler(BaseHTTPRequestHandler):
    seen = []

    def log_message(self, *args):
        pass

    def respond(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        self.seen.append((self.command, dict(self.headers), body))
        if self.path == "/auth":
            credentials = json.loads(body)
            valid = credentials.get("username") == USER and credentials.get("password") == PASSWORD
            payload = {"token": TOKEN} if valid else {"reason": "Bad credentials"}
            status = 200
        else:
            authorized = self.headers.get("Cookie") == f"token={TOKEN}" or self.headers.get("Authorization") == f"Basic {BASIC}"
            payload, status = {"bookingid": 1}, 200 if authorized else 403
        data = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Set-Cookie", "session=canary-cookie-D49")
        self.end_headers()
        self.wfile.write(data)

    do_POST = do_PUT = do_PATCH = do_DELETE = respond


class ProtectionTests(unittest.TestCase):
    def test_offline_success_and_failures_at_info_and_trace(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as temp:
                suite = Path(temp) / "protection.robot"
                suite.write_text("""*** Settings ***
Resource    ROOT/resources/auth.resource
Resource    ROOT/resources/booking_api.resource
Suite Teardown    Delete All Sessions
*** Test Cases ***
Token and protected operations
    que possuo credenciais válidas para a API Restful Booker
    eu enviar uma requisição para o endpoint de criação de token
    a resposta deve conter um token de autenticação
    Log    ${RESPONSE.cookies}
    ${body}=    Set Variable    ${RESPONSE.json()}
    ${payload}=    Create Dictionary    firstname=Safe
    ${r}=    Enviar PUT de reserva    1    ${payload}    ${body}[token]
    Validar status da resposta    ${r}    200
    ${r}=    Enviar PATCH de reserva    1    ${payload}    ${body}[token]
    Validar status da resposta    ${r}    200
    ${r}=    Enviar DELETE de reserva    1    ${body}[token]
    Validar status da resposta    ${r}    200
    ${r}=    Enviar PUT com JSON malformado    1    ${body}[token]
    Validar status da resposta    ${r}    200
Basic authentication real value
    ${basic}=    Create List    ${AUTH_USERNAME}    ${AUTH_PASSWORD.value}
    ${payload}=    Create Dictionary    firstname=Safe
    ${r}=    Enviar PUT de reserva    1    ${payload}    basic_auth=${basic}
    Validar status da resposta    ${r}    200
    ${r}=    Enviar PATCH de reserva    1    ${payload}    basic_auth=${basic}
    Validar status da resposta    ${r}    200
    ${r}=    Enviar DELETE de reserva    1    basic_auth=${basic}
    Validar status da resposta    ${r}    200
Rejected authentication
    que possuo credenciais válidas para a API Restful Booker
    as credenciais possuem uma senha incorreta
    eu enviar uma requisição para o endpoint de criação de token
    a resposta deve informar credenciais inválidas sem criar token
    ${bad}=    Create List    ${AUTH_USERNAME}    senha_incorreta
    ${r}=    Enviar DELETE de reserva    1    basic_auth=${bad}
    Validar status da resposta    ${r}    403
    ${r}=    Enviar DELETE de reserva    1
    Validar status da resposta    ${r}    403
    ${invalid}=    Gerar token inválido
    ${r}=    Enviar DELETE de reserva    1    ${invalid}
    Validar status da resposta    ${r}    403
Failure must remain failure
    que possuo credenciais válidas para a API Restful Booker
    as credenciais possuem uma senha incorreta
    eu enviar uma requisição para o endpoint de criação de token
    a resposta deve conter um token de autenticação
Transport failure restores level
    ${before}=    Set Variable    ${LOG_LEVEL}
    Run Keyword And Expect Error    *    GET On Session    booker    http://127.0.0.1:1/unreachable    timeout=0.01
    Should Be Equal    ${LOG_LEVEL}    ${before}
    Log    Non-sensitive evidence retained
Assertion failure redacts value
    Fail    Authentication rejected: ${AUTH_PASSWORD.value}
""".replace("ROOT", ROOT.as_posix()), encoding="utf-8")
                for level in ("INFO", "TRACE"):
                    with self.subTest(level=level):
                        output = Path(temp) / level
                        env = dict(os.environ, API_URL=f"http://127.0.0.1:{server.server_port}", API_USER=USER, API_PASSWORD=PASSWORD)
                        run = subprocess.run([sys.executable, str(ROOT / "scripts/run_robot.py"), str(output), "--loglevel", level, str(suite)], env=env, capture_output=True)
                        self.assertEqual(run.returncode, 2, "Expected exactly two intentional failures")
                        self.assertTrue(gate.check(output))
                        xml = (output / "output.xml").read_text(encoding="utf-8")
                        self.assertTrue("Non-sensitive evidence retained" in xml)
                        self.assertTrue("403" in xml and "[REDACTED]" in xml)
                        # Independent canary check, not just the runtime registry.
                        for path in output.glob("*"):
                            if path.name == "security-fingerprints.json":
                                continue
                            for data in gate.representations(path.read_bytes()):
                                self.assertFalse(any(v.encode() in data for v in (USER, PASSWORD, TOKEN, BASIC, "canary-cookie-D49")), "Canary leaked")
                        # Corruption must block every publication surface.
                        for name in ("output.xml", "console.txt", "log.html", "report.html"):
                            path = output / name
                            original = path.read_bytes()
                            path.write_bytes(original + TOKEN.encode())
                            with self.assertRaises(ValueError):
                                gate.check(output)
                            path.write_bytes(original)
                        path = output / "log.html"
                        original = path.read_bytes()
                        path.write_bytes(original + b'"' + base64.b64encode(zlib.compress(TOKEN.encode())) + b'"')
                        with self.assertRaises(ValueError):
                            gate.check(output)
                        path.write_bytes(original)
                        (output / "security-fingerprints.json").unlink()
                        with self.assertRaises(ValueError):
                            gate.check(output)
        finally:
            server.shutdown()
            server.server_close()
        self.assertTrue(any(h.get("Authorization") == f"Basic {BASIC}" for _, h, _ in Handler.seen), "Basic Auth did not reach server correctly")


if __name__ == "__main__":
    unittest.main()
