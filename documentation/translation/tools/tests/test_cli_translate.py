"""End-to-end tests for translate-curriculum.py against a local stand-in for the DeepL API."""
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

TOOLS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TOOLS))
import translation_lib as tl  # noqa: E402

KEY = "test-key:fx"
SOURCE = "\n".join([
    "// tag::DE[]", "[[LG-01-01]]", "==== LZ 01-01: Verstehen (R1)", "", "Ein Baustein.", "// end::DE[]", "",
    "// tag::EN[]", "[[LG-01-01]]", "==== LG 01-01: Understand (R1)", "", "A building block.", "// end::EN[]", "",
])
MAIN = "include::01-basics/LG-01-01.adoc[]\n"


class FakeDeepL(BaseHTTPRequestHandler):
    """Translates by putting 'ES:' in front of every text."""

    def answer(self, status, body):
        data = json.dumps(body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def record(self, body=None):
        self.server.requests.append({"method": self.command, "path": self.path, "body": body,
                                     "authorization": self.headers.get("Authorization")})

    def do_GET(self):
        self.record()
        if self.path == "/v2/usage":
            self.answer(200, {"character_count": 1000 + self.server.billed, "character_limit": 500000})
        elif self.path == "/v3/glossaries":
            self.answer(200, {"glossaries": self.server.glossaries})
        elif self.path == "/v3/glossaries/g-1/entries?source_lang=en&target_lang=es":
            self.answer(200, {"dictionaries": [{"source_lang": "en", "target_lang": "es",
                                                "entries": self.server.entries, "entries_format": "tsv"}]})
        else:
            self.answer(404, {"message": "not found"})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.record(body)
        if self.path == "/v2/translate":
            texts = body["text"]
            self.server.billed += sum(len(t) for t in texts)
            self.answer(200, {"translations": [{"text": "ES:" + t, "billed_characters": len(t)} for t in texts]})
        else:
            self.answer(404, {"message": "not found"})

    def log_message(self, *args):
        pass


class TranslateCliTest(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.docs, self.ai, self.vocab = root / "docs", root / "docs-ai", root / "vocabulary"
        self.write(self.docs / "01-basics" / "LG-01-01.adoc", SOURCE)
        self.write(self.docs / "curriculum-foundation.adoc", MAIN)
        self.write(self.ai / "curriculum-foundation.adoc", MAIN)
        self.write(self.ai / "config" / "i18n-definitions.adoc", "// tag::ES[]\n:references: Referencias\n// end::ES[]\n")
        self.write(self.vocab / "en-es.csv", "en,es,status,source,note\n"
                                             "building block,bloque estructural,human,2025.1-ES,\n"
                                             "LG,OA,human,2025.1-ES,\n")
        self.write(self.vocab / "keep-as-is.csv", "term,note\narc42,\n")
        self.run_tool("sync-ai-sources.py")

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), FakeDeepL)
        self.server.requests, self.server.billed = [], 0
        entries, _ = tl.glossary_entries("es", self.vocab)
        self.server.glossaries = [{"glossary_id": "g-1", "name": "iSAQB CPSA Foundation", "dictionaries": [
            {"source_lang": "en", "target_lang": "es", "entry_count": len(entries)}]}]
        self.server.entries = tl.glossary_tsv(entries)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    @staticmethod
    def write(path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def run_tool(self, script, *args, key=KEY):
        env = {k: v for k, v in os.environ.items() if k not in ("DEEPL_AUTH_KEY", "DEEPL_SERVER_URL")}
        if hasattr(self, "server"):
            env["DEEPL_SERVER_URL"] = f"http://127.0.0.1:{self.server.server_address[1]}"
        if key:
            env["DEEPL_AUTH_KEY"] = key
        command = [sys.executable, str(TOOLS / script), "--docs", str(self.docs), "--docs-ai", str(self.ai)]
        if script == "translate-curriculum.py":
            command += ["--vocabulary", str(self.vocab)]
        return subprocess.run(command + list(args), capture_output=True, text=True, env=env)

    def translation(self):
        return (self.ai / "01-basics" / "LG-01-01.adoc").read_text(encoding="utf-8")

    def translate_requests(self):
        return [r for r in self.server.requests if r["path"] == "/v2/translate"]

    def test_translates_missing_blocks_with_the_glossary_and_reports_the_usage(self):
        result = self.run_tool("translate-curriculum.py")

        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertIn("==== OA 01-01: ES:Understand (R1)", self.translation())
        self.assertIn("ES:A building block.", self.translation())
        fingerprint = tl.vocabulary_fingerprint("es", self.vocab)
        self.assertIn(f"| vocab: {fingerprint} | reviewed: no", self.translation())
        request = self.translate_requests()[0]
        self.assertEqual(f"DeepL-Auth-Key {KEY}", request["authorization"])
        self.assertEqual(("EN", "ES", "g-1", "xml"),
                         tuple(request["body"][k] for k in ("source_lang", "target_lang", "glossary_id", "tag_handling")))
        self.assertIn("1 translated", result.stdout)
        self.assertIn("billed by DeepL: 27", result.stdout)
        self.assertIn("1,027 of 500,000", result.stdout)

    def test_key_does_not_appear_in_the_output(self):
        result = self.run_tool("translate-curriculum.py")

        self.assertNotIn(KEY, result.stdout + result.stderr)

    def test_everything_is_current_after_a_run(self):
        self.run_tool("translate-curriculum.py")

        result = self.run_tool("check-translations.py", "--strict")

        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertIn("ES: 1 blocks: 1 current", result.stdout)
        self.assertIn("- <<LG-01-01, OA 01-01: ES:Understand (R1)>>",
                      (self.ai / "learning-objectives.adoc").read_text(encoding="utf-8"))

    def test_second_run_sends_nothing(self):
        self.run_tool("translate-curriculum.py")
        sent = len(self.translate_requests())

        result = self.run_tool("translate-curriculum.py")

        self.assertEqual(sent, len(self.translate_requests()))
        self.assertIn("0 translated", result.stdout)

    def test_option_again_sends_current_blocks_once_more(self):
        self.run_tool("translate-curriculum.py")
        sent = len(self.translate_requests())

        result = self.run_tool("translate-curriculum.py", "--again")

        self.assertGreater(len(self.translate_requests()), sent)
        self.assertIn("1 translated", result.stdout)

    def mark_as_corrected_by_hand(self, en_hash=None):
        path = self.ai / "01-basics" / "LG-01-01.adoc"
        text = self.translation().replace("// translation: ai |", f"// translation: {tl.EDITED} |")
        if en_hash:
            marker = next(tl.parse_marker(line) for line in text.splitlines() if tl.parse_marker(line))
            text = text.replace(marker["en-hash"], en_hash)
        path.write_text(text, encoding="utf-8")

    def test_block_corrected_by_hand_is_counted_and_not_sent_again(self):
        self.run_tool("translate-curriculum.py")
        self.mark_as_corrected_by_hand()
        sent = len(self.translate_requests())

        again = self.run_tool("translate-curriculum.py", "--again")
        check = self.run_tool("check-translations.py", "--strict")

        self.assertEqual(sent, len(self.translate_requests()))
        self.assertIn("0 translated", again.stdout)
        self.assertEqual(0, check.returncode, check.stdout + check.stderr)
        self.assertIn("ES: 1 blocks: 1 current; 0 reviewed, 1 corrected by hand", check.stdout)

    def test_replaced_corrections_are_named_also_by_a_dry_run(self):
        self.run_tool("translate-curriculum.py")
        self.mark_as_corrected_by_hand(en_hash="00000000")

        dry = self.run_tool("translate-curriculum.py", "--dry-run", key=None)
        result = self.run_tool("translate-curriculum.py")

        for output, would in ((dry.stdout, "would be "), (result.stdout, "")):
            self.assertIn(f"{would}translated  docs-ai/01-basics/LG-01-01.adoc ES", output)
            self.assertIn("docs-ai/01-basics/LG-01-01.adoc ES was corrected by hand", output)
        self.assertIn("// translation: ai |", self.translation())

    def test_dry_run_needs_no_key_sends_nothing_and_changes_nothing(self):
        before = self.translation()

        result = self.run_tool("translate-curriculum.py", "--dry-run", key=None)

        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual([], self.server.requests)
        self.assertEqual(before, self.translation())
        self.assertIn("docs-ai/01-basics/LG-01-01.adoc", result.stdout)
        self.assertIn("27 characters", result.stdout)

    def test_refuses_to_run_without_a_key(self):
        result = self.run_tool("translate-curriculum.py", key=None)

        self.assertNotEqual(0, result.returncode)
        self.assertIn("DEEPL_AUTH_KEY", result.stdout + result.stderr)
        self.assertNotIn("tag::ES[]", self.translation())

    def test_refuses_to_run_when_docs_ai_is_not_in_sync(self):
        self.write(self.docs / "01-basics" / "LG-01-01.adoc", SOURCE.replace("A building block.", "Changed."))

        result = self.run_tool("translate-curriculum.py")

        self.assertNotEqual(0, result.returncode)
        self.assertIn("sync-ai-sources.py", result.stdout + result.stderr)
        self.assertEqual([], self.translate_requests())

    def test_refuses_to_run_when_a_corrected_term_was_not_uploaded_to_deepl(self):
        # same number of entries: DeepL still holds the term from before the correction
        self.server.entries = self.server.entries.replace("bloque estructural", "componente básico")

        result = self.run_tool("translate-curriculum.py")

        self.assertNotEqual(0, result.returncode)
        self.assertIn("export-deepl-glossary.py --upload", result.stdout + result.stderr)
        self.assertIn("building block", result.stdout)
        self.assertEqual([], self.translate_requests())
        self.assertNotIn("tag::ES[]", self.translation())

    def test_refuses_to_run_when_deepl_holds_an_entry_the_vocabulary_no_longer_has(self):
        self.server.entries += "\ncomponent\tcomponente"

        result = self.run_tool("translate-curriculum.py")

        self.assertNotEqual(0, result.returncode)
        self.assertIn("component", result.stdout)
        self.assertEqual([], self.translate_requests())

    def test_refuses_to_run_when_the_glossary_has_no_dictionary_for_the_language(self):
        self.server.glossaries[0]["dictionaries"][0]["target_lang"] = "pt"

        result = self.run_tool("translate-curriculum.py")

        self.assertNotEqual(0, result.returncode)
        self.assertIn("export-deepl-glossary.py --upload", result.stdout + result.stderr)
        self.assertEqual([], self.translate_requests())

    def test_translation_without_the_glossary_is_not_offered(self):
        result = self.run_tool("translate-curriculum.py", "--no-glossary")

        self.assertNotEqual(0, result.returncode)
        self.assertEqual([], self.translate_requests())
        self.assertNotIn("tag::ES[]", self.translation())

    def test_key_does_not_appear_in_the_output_when_deepl_refuses_it(self):
        def refuse(handler):
            handler.record()
            handler.answer(403, {"message": "Invalid " + handler.headers.get("Authorization", "")})
        original = FakeDeepL.do_GET
        FakeDeepL.do_GET = refuse
        self.addCleanup(setattr, FakeDeepL, "do_GET", original)

        result = self.run_tool("translate-curriculum.py")

        self.assertNotEqual(0, result.returncode)
        self.assertIn("403", result.stdout)
        self.assertNotIn(KEY, result.stdout + result.stderr)

    def test_refuses_to_run_without_the_glossary(self):
        self.server.glossaries.clear()

        result = self.run_tool("translate-curriculum.py")

        self.assertNotEqual(0, result.returncode)
        self.assertIn("export-deepl-glossary.py --upload", result.stdout + result.stderr)

    def test_fails_when_a_block_could_not_be_translated(self):
        self.write(self.docs / "01-basics" / "LG-01-01.adoc", SOURCE.replace("A building block.", "See <<bass>>."))
        self.run_tool("sync-ai-sources.py")
        FakeDeepL.do_POST_original = FakeDeepL.do_POST

        def drop_tags(handler):
            body = json.loads(handler.rfile.read(int(handler.headers["Content-Length"])))
            handler.record(body)
            handler.answer(200, {"translations": [{"text": "sin etiquetas", "billed_characters": 1}
                                                  for _ in body["text"]]})
        FakeDeepL.do_POST = drop_tags
        self.addCleanup(setattr, FakeDeepL, "do_POST", FakeDeepL.do_POST_original)

        result = self.run_tool("translate-curriculum.py")

        self.assertEqual(1, result.returncode)
        self.assertIn("FAILED", result.stdout)
        self.assertNotIn("tag::ES[]", self.translation())

    def test_refuses_to_run_on_a_file_with_a_mistyped_tag_and_names_the_line(self):
        path = self.ai / "01-basics" / "LG-01-01.adoc"
        broken = path.read_text(encoding="utf-8") + "\n// tag::ES[]\nTexto revisado.\n// end:ES[]\n"
        path.write_text(broken, encoding="utf-8")

        result = self.run_tool("translate-curriculum.py")

        self.assertNotEqual(0, result.returncode)
        self.assertIn(f"docs-ai/01-basics/LG-01-01.adoc:{broken.splitlines().index('// tag::ES[]') + 1}", result.stdout)
        self.assertEqual([], self.translate_requests())
        self.assertEqual(broken, path.read_text(encoding="utf-8"))

    def test_block_with_an_invalid_marker_is_reported_and_the_run_fails(self):
        path = self.ai / "01-basics" / "LG-01-01.adoc"
        text = path.read_text(encoding="utf-8").replace(
            "// end::EN[]", "// end::EN[]\n\n// tag::ES[]\n"
            "// translation: ai | en-hash: 00000000 | vocab: v1 | Reviewed: ana, 2027-01-10\nTexto.\n// end::ES[]")
        path.write_text(text, encoding="utf-8")

        result = self.run_tool("translate-curriculum.py")

        self.assertEqual(1, result.returncode, result.stdout + result.stderr)
        self.assertIn("INVALID", result.stdout)
        self.assertEqual(text, path.read_text(encoding="utf-8"))
        self.assertEqual([], self.translate_requests())


if __name__ == "__main__":
    unittest.main()
