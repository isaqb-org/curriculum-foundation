"""Tests for deepl_client: requests, retries, glossary upload. No network."""
import json
import sys
import unittest
from pathlib import Path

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

    def test_error_message_never_contains_the_key(self):
        c, _, _ = client((403, {"message": f"Invalid key {KEY}"}))

        with self.assertRaises(dc.DeepLError) as caught:
            c.usage()
        self.assertNotIn(KEY, str(caught.exception))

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

    def test_unknown_glossary_is_none(self):
        c, _, _ = client((200, {"glossaries": []}))

        self.assertIsNone(c.find_glossary("iSAQB"))


if __name__ == "__main__":
    unittest.main()
