"""probe_access.py classification tests without network requests."""

from __future__ import annotations

import socket
import ssl
import unittest

from scripts.probe_access import ADVICE, classify_body, classify_exception, markdown, normalize


class ProbeClassification(unittest.TestCase):
    def test_normalize(self) -> None:
        self.assertEqual(normalize("rusneb.ru"), "https://rusneb.ru/")
        self.assertEqual(normalize("https://visz.nlr.ru/blockade"), "https://visz.nlr.ru/blockade")
        self.assertIsNone(normalize("# comment"))
        self.assertIsNone(normalize(""))

    def test_body_markers(self) -> None:
        self.assertEqual(classify_body(403, "<h1>Отключите VPN, чтобы продолжить</h1>"), "geo_block")
        self.assertEqual(classify_body(403, "<title>Just a moment...</title>"), "bot_check")
        self.assertEqual(classify_body(200, "Please wait while we verify you are human. Turnstile"), "bot_check")
        self.assertEqual(classify_body(401, "<html></html>"), "scripts_refused")
        self.assertEqual(classify_body(500, ""), "http_error")
        self.assertEqual(classify_body(200, "<html>архив</html>"), "ok")

    def test_exceptions(self) -> None:
        self.assertEqual(classify_exception(socket.gaierror(8, "nodename nor servname provided")), "dns")
        self.assertEqual(classify_exception(ssl.SSLCertVerificationError(1, "certificate verify failed: unable to get local issuer certificate")), "untrusted_ca")
        self.assertEqual(classify_exception(socket.timeout("timed out")), "timeout")
        self.assertEqual(classify_exception(ConnectionResetError(54, "Connection reset by peer")), "reset")
        self.assertEqual(classify_exception(ConnectionRefusedError(61, "Connection refused")), "refused")

    def test_every_verdict_has_advice_and_markdown(self) -> None:
        result = {"target": "https://x/", "verdict": "dns", "status": None, "advice": ADVICE["dns"]}
        self.assertIn("| https://x/ | dns |", markdown([result]))


if __name__ == "__main__":
    unittest.main()
