"""Tests for deepl_client: requests, retries, glossary upload. No network."""
import json
import sys
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import deepl_client as dc  # noqa: E402

KEY = "secret-key-123:fx"


class FakeTransport:
    """Answers requests from a list of (status, body) and records what was sent."""

    def __init__(self, *answers):
        self.answers, self.requests = list(answers), []

    def __call__(self, method, url, headers, data):
        self.requests.append({"method": method, "url": url, "headers": headers,
                              "body": json.loads(data) if data else None})
        status, body = self.answers.pop(0)
        return status, json.dumps(body).encode("utf-8")


def translations(*texts):
    return 200, {"translations": [{"text": t, "billed_characters": len(t)} for t in texts]}


def client(*answers, key=KEY):
    transport, sleeps = FakeTransport(*answers), []
    return dc.DeepLClient(key, transport=transport, sleep=sleeps.append), transport, sleeps


class EndpointTest(unittest.TestCase):

    def test_free_key_uses_the_free_endpoint(self):
        c, transport, _ = client((200, {}))
        c.usage()
        self.assertEqual("https://api-free.deepl.com/v2/usage", transport.requests[0]["url"])

    def test_pro_key_uses_the_pro_endpoint(self):
        c, transport, _ = client((200, {}), key="secret-pro-key")
        c.usage()
        self.assertEqual("https://api.deepl.com/v2/usage", transport.requests[0]["url"])

    def test_key_is_sent_in_the_authorization_header_only(self):
        c, transport, _ = client((200, {}))
        c.usage()
        request = transport.requests[0]
        self.assertEqual(f"DeepL-Auth-Key {KEY}", request["headers"]["Authorization"])
        self.assertNotIn(KEY, request["url"])


class TranslateTest(unittest.TestCase):

    def test_request_carries_languages_glossary_context_and_markup_settings(self):
        c, transport, _ = client(translations("Hola"))

        c.translate(["Hello"], "ES", context="A greeting.", glossary_id="g-1")

        request = transport.requests[0]
        self.assertEqual("POST", request["method"])
        self.assertTrue(request["url"].endswith("/v2/translate"))
        body = request["body"]
        self.assertEqual(["Hello"], body["text"])
        self.assertEqual(("EN", "ES"), (body["source_lang"], body["target_lang"]))
        self.assertEqual("g-1", body["glossary_id"])
        self.assertEqual("A greeting.", body["context"])
        self.assertEqual("xml", body["tag_handling"])
        self.assertIs(True, body["preserve_formatting"])
        self.assertIs(True, body["show_billed_characters"])

    def test_no_glossary_field_without_glossary(self):
        c, transport, _ = client(translations("Hola"))

        c.translate(["Hello"], "ES")

        self.assertNotIn("glossary_id", transport.requests[0]["body"])

    def test_translations_come_back_in_order_and_billed_characters_add_up(self):
        c, _, _ = client(translations("uno", "dos"), translations("tres"))

        self.assertEqual(["uno", "dos"], c.translate(["one", "two"], "ES"))
        c.translate(["three"], "ES")

        self.assertEqual(len("uno") + len("dos") + len("tres"), c.billed_characters)

    def test_many_texts_are_sent_in_batches_of_fifty(self):
        texts = [f"t{i}" for i in range(120)]
        c, transport, _ = client(translations(*texts[:50]), translations(*texts[50:100]), translations(*texts[100:]))

        result = c.translate(texts, "ES")

        self.assertEqual(texts, result)
        self.assertEqual([50, 50, 20], [len(r["body"]["text"]) for r in transport.requests])

    def test_translator_binds_language_and_glossary(self):
        c, transport, _ = client(translations("Olá"))

        result = dc.DeepLTranslator(c, "PT-BR", "g-1").translate(["Hello"], "context")

        self.assertEqual(["Olá"], result)
        self.assertEqual(("PT-BR", "g-1", "context"),
                         tuple(transport.requests[0]["body"][k] for k in ("target_lang", "glossary_id", "context")))


class ErrorTest(unittest.TestCase):

    def test_too_many_requests_is_retried_after_a_pause(self):
        c, transport, sleeps = client((429, {"message": "Too many requests"}), translations("Hola"))

        self.assertEqual(["Hola"], c.translate(["Hello"], "ES"))
        self.assertEqual(2, len(transport.requests))
        self.assertEqual(1, len(sleeps))

    def test_server_error_is_retried_a_few_times_then_reported(self):
        c, transport, sleeps = client(*[(503, {"message": "unavailable"})] * 10)

        with self.assertRaises(dc.DeepLError):
            c.usage()
        self.assertEqual(dc.MAX_ATTEMPTS, len(transport.requests))

    def test_exhausted_quota_is_not_retried(self):
        c, transport, _ = client((456, {"message": "Quota exceeded"}))

        with self.assertRaises(dc.DeepLError) as caught:
            c.translate(["Hello"], "ES")
        self.assertEqual(1, len(transport.requests))
        self.assertIn("456", str(caught.exception))
        self.assertIn("Quota exceeded", str(caught.exception))

    def test_exhausted_quota_for_a_new_glossary_is_not_called_a_character_limit(self):
        c, _, _ = client((200, {"glossaries": []}), (456, {"message": "Quota exceeded"}))

        with self.assertRaises(dc.DeepLError) as caught:
            c.upload_glossary("second glossary", [{"source_lang": "en", "target_lang": "es",
                                                   "entries": "a\tb", "entries_format": "tsv"}])
        self.assertIn("number of glossaries", str(caught.exception))

    def test_error_message_never_contains_the_key(self):
        c, _, _ = client((403, {"message": f"Invalid key {KEY}"}))

        with self.assertRaises(dc.DeepLError) as caught:
            c.usage()
        self.assertNotIn(KEY, str(caught.exception))

    def test_error_message_never_contains_the_key_when_the_answer_is_not_json(self):
        c = dc.DeepLClient(KEY, transport=lambda *request: (502, f"<html>bad gateway, key {KEY}</html>".encode()),
                           sleep=lambda seconds: None)

        with self.assertRaises(dc.DeepLError) as caught:
            c.usage()
        self.assertNotIn(KEY, str(caught.exception))
        self.assertIn("502", str(caught.exception))

    def test_server_url_must_use_https_unless_it_is_this_machine(self):
        with self.assertRaises(dc.DeepLError):
            dc.DeepLClient(KEY, server_url="http://example.org")
        for url in ("https://api.deepl.com", "http://127.0.0.1:8080", "http://localhost:8080/"):
            dc.DeepLClient(KEY, server_url=url)

    def test_empty_key_is_refused(self):
        with self.assertRaises(dc.DeepLError):
            dc.DeepLClient("  ")


class GlossaryTest(unittest.TestCase):
    DICTIONARY = {"source_lang": "en", "target_lang": "es", "entries": "a\tb", "entries_format": "tsv"}

    def test_glossary_is_created_when_no_glossary_has_that_name(self):
        c, transport, _ = client((200, {"glossaries": [{"glossary_id": "other", "name": "Other"}]}),
                                 (201, {"glossary_id": "g-new"}))

        self.assertEqual("g-new", c.upload_glossary("iSAQB", [self.DICTIONARY]))
        self.assertEqual(("POST", {"name": "iSAQB", "dictionaries": [self.DICTIONARY]}),
                         (transport.requests[1]["method"], transport.requests[1]["body"]))

    def test_dictionaries_of_an_existing_glossary_are_replaced(self):
        c, transport, _ = client((200, {"glossaries": [{"glossary_id": "g-1", "name": "iSAQB"}]}), (200, {}))

        self.assertEqual("g-1", c.upload_glossary("iSAQB", [self.DICTIONARY]))
        request = transport.requests[1]
        self.assertEqual("PUT", request["method"])
        self.assertTrue(request["url"].endswith("/v3/glossaries/g-1/dictionaries"))
        self.assertEqual(self.DICTIONARY, request["body"])

    def test_several_glossaries_with_the_same_name_are_an_error(self):
        c, _, _ = client((200, {"glossaries": [{"glossary_id": "a", "name": "iSAQB"},
                                               {"glossary_id": "b", "name": "iSAQB"}]}))

        with self.assertRaises(dc.DeepLError):
            c.find_glossary("iSAQB")

    def test_entries_of_a_dictionary_are_read_as_pairs(self):
        c, transport, _ = client((200, {"dictionaries": [{
            "source_lang": "EN", "target_lang": "ES", "entries_format": "tsv",
            "entries": "arc42\tarc42\nbuilding block\tbloque estructural"}]}))

        self.assertEqual({"arc42": "arc42", "building block": "bloque estructural"}, c.glossary_entries("g-1", "en", "es"))
        request = transport.requests[0]
        self.assertEqual("GET", request["method"])
        self.assertTrue(request["url"].endswith("/v3/glossaries/g-1/entries?source_lang=en&target_lang=es"), request["url"])

    def test_entries_of_a_dictionary_the_glossary_does_not_have_are_an_error(self):
        c, _, _ = client((200, {"dictionaries": []}))

        with self.assertRaises(dc.DeepLError):
            c.glossary_entries("g-1", "en", "es")

    def test_unknown_glossary_is_none(self):
        c, _, _ = client((200, {"glossaries": []}))

        self.assertIsNone(c.find_glossary("iSAQB"))


class TransportTest(unittest.TestCase):
    """http_transport against servers on this machine."""

    def serve(self, respond):
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                self.server.requests.append(dict(self.headers))
                respond(self)

            def log_message(self, *args):
                pass

        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        server.requests = []
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return server, f"http://127.0.0.1:{server.server_address[1]}/v2/usage"

    @staticmethod
    def answer(handler, status=200, headers=()):
        handler.send_response(status)
        for name, value in headers:
            handler.send_header(name, value)
        handler.send_header("Content-Length", "2")
        handler.end_headers()
        handler.wfile.write(b"{}")

    def test_answer_comes_back_with_its_status(self):
        _, url = self.serve(self.answer)

        self.assertEqual((200, b"{}"), dc.http_transport("GET", url, {}, None))

    def test_connection_closed_without_an_answer_is_a_deepl_error(self):
        _, url = self.serve(lambda handler: None)

        with self.assertRaises(dc.DeepLError):
            dc.http_transport("GET", url, {}, None)

    def test_answer_that_takes_too_long_is_a_deepl_error(self):
        _, url = self.serve(lambda handler: time.sleep(1))

        with mock.patch.object(dc, "TIMEOUT", 0.2), self.assertRaises(dc.DeepLError):
            dc.http_transport("GET", url, {}, None)

    def test_redirect_is_not_followed_so_the_key_goes_nowhere_else(self):
        elsewhere, other_url = self.serve(self.answer)
        _, url = self.serve(lambda handler: self.answer(handler, 302, [("Location", other_url)]))

        status, _ = dc.http_transport("GET", url, {"Authorization": f"DeepL-Auth-Key {KEY}"}, None)

        self.assertEqual(302, status)
        self.assertEqual([], elsewhere.requests)


if __name__ == "__main__":
    unittest.main()
