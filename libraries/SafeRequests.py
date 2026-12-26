"""Security boundary for the pinned Robot 7.5 / RequestsLibrary 0.9.7 stack."""
import base64
import hashlib
import html
import json
import os
import re
from pathlib import Path
from urllib.parse import quote
from uuid import uuid4

from RequestsLibrary import RequestsLibrary
from robot.api import logger
from robot.api.deco import keyword
from robot.api.types import Secret
from robot.libraries.BuiltIn import BuiltIn


class SafeRequests(RequestsLibrary):
    ROBOT_LIBRARY_SCOPE = "GLOBAL"
    ROBOT_LISTENER_API_VERSION = 3

    def __init__(self):
        super().__init__()
        self.ROBOT_LIBRARY_LISTENER = self
        self._sensitive = set()
        self._remember(os.getenv("API_USER", "admin"))
        self._remember(os.getenv("API_PASSWORD", "password123"))
        self._remember("usuario_incorreto")
        self._remember("senha_incorreta")
        user = os.getenv("API_USER", "admin")
        for password in (os.getenv("API_PASSWORD", "password123"), "senha_incorreta"):
            self._remember(base64.b64encode(f"{user}:{password}".encode()).decode())

    def _remember(self, value):
        if isinstance(value, Secret):
            value = value.value
        if isinstance(value, str) and value and "${" not in value and "[REDACTED]" not in value:
            self._sensitive.update((value, html.escape(value), quote(value, safe=""),
                                    json.dumps(value, ensure_ascii=True)[1:-1],
                                    repr(value)[1:-1]))

    def _collect(self, value):
        if isinstance(value, dict):
            for key, item in value.items():
                if str(key).lower() in {"username", "password", "token", "access_token",
                                         "authorization", "cookie", "set-cookie"}:
                    self._remember(item)
                self._collect(item)
        elif isinstance(value, (list, tuple)):
            for item in value:
                self._collect(item)

    def _sanitize(self, text):
        text = str(text)
        # Discover labeled values even in assertion messages and Python/JSON repr.
        pattern = r'''(?i)["']?(?:username|password|token|access_token|authorization|cookie|set-cookie)["']?\s*[:=]\s*["']([^"'\r\n]+)["']'''
        for match in re.finditer(pattern, text):
            self._remember(match.group(1))
        for match in re.finditer(r"(?i)\b(?:Basic|Bearer)\s+([A-Za-z0-9+/=._~-]+)", text):
            self._remember(match.group(1))
        for value in sorted(self._sensitive, key=len, reverse=True):
            text = text.replace(value, "[REDACTED]")
        return text

    def log_message(self, message):
        message.message = self._sanitize(message.message)

    def message(self, message):
        self.log_message(message)

    def end_keyword(self, data, result):
        result.args = tuple(self._sanitize(arg) for arg in result.args)
        result.message = self._sanitize(result.message)

    def end_test(self, data, result):
        result.message = self._sanitize(result.message)

    def end_suite(self, data, result):
        result.message = self._sanitize(result.message)
        # Hashes only, never write a plaintext registry of runtime tokens.
        directory = Path(BuiltIn().get_variable_value("${OUTPUT DIR}"))
        fingerprints = sorted({(len(v.encode()), hashlib.sha256(v.encode()).hexdigest(), sum(v.encode()) % 256)
                               for v in self._sensitive if v})
        (directory / "security-fingerprints.json").write_text(
            json.dumps(fingerprints), encoding="utf-8")

    @keyword("Gerar token inválido")
    def invalid_token(self):
        # Generate inside Python so TRACE cannot log an unregistered input first.
        value = f"invalido{uuid4().hex}"
        self._remember(value)
        return Secret(value)

    @staticmethod
    def _unwrap(value):
        if isinstance(value, Secret):
            return value.value
        if isinstance(value, dict):
            return {k: SafeRequests._unwrap(v) for k, v in value.items()}
        if isinstance(value, (list, tuple)):
            return [SafeRequests._unwrap(v) for v in value]
        return value

    def _common_request(self, method, session, uri, **kwargs):
        kwargs = self._unwrap(kwargs)
        self._collect(kwargs)
        for value in (kwargs.get("cookies") or {}).values():
            self._remember(value)
        if session is not None:
            for value in session.cookies.values():
                self._remember(value)
        previous = BuiltIn().set_log_level("NONE")
        try:
            response = super()._common_request(method, session, uri, **kwargs)
            self._collect(dict(response.headers))
            for value in response.cookies.values():
                self._remember(value)
            try:
                self._collect(response.json())
            except ValueError:
                pass
        except Exception as error:
            # Preserve failure and exception type, remove credential-bearing details.
            raise AssertionError(self._sanitize(f"HTTP {method.upper()} failed: {type(error).__name__}: {error}")) from None
        finally:
            BuiltIn().set_log_level(previous)
        logger.info(f"HTTP {method.upper()} {uri} -> {response.status_code}; sensitive headers/body omitted")
        return response
