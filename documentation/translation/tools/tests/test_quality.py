"""Tests for the quality checks: term coverage, term use, back-translation."""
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
import translation_engine as te  # noqa: E402
import translation_lib as tl  # noqa: E402

EN_LINES = [
    "== Basic Concepts of Software Architecture",
    "",
    "=== Relevant Terms",
    "{glossary_url}software-architecture[Software architecture];",
    "architecture domains; {glossary_url}structure[structure];",
    "influencing factors",
    "",
    "[[LG-01-05]]",
    "==== LG 01-05 [previously LG 1-9]: Distinction between Domains (R3)",
    "",
    "* {glossary_url}building-block[building blocks] with interfaces",
]


class EnglishTermsTest(unittest.TestCase):

    def test_terms_are_link_texts_relevant_terms_and_titles(self):
        terms = tl.english_terms(EN_LINES)

        self.assertEqual(
            ["Basic Concepts of Software Architecture", "Relevant Terms", "Software architecture",
             "architecture domains", "structure", "influencing factors", "Distinction between Domains",
             "building blocks"],
            terms)

    def test_relevant_term_continued_on_the_next_line_is_one_term(self):
        lines = ["=== Relevant Terms", "views; technical concepts and",
                 "{glossary_url}cross-cutting-concern[cross-cutting concerns];", "coupling"]

        self.assertEqual(["Relevant Terms", "views", "technical concepts and cross-cutting concerns", "coupling"],
                         tl.english_terms(lines))

    def test_term_with_entry_is_not_missing_whatever_its_case_or_number(self):
        lookup = {"software architecture": "x", "building block": "x", "quality": "x", "interface": "x"}

        missing = tl.missing_terms(["Software Architecture", "building blocks", "qualities", "interfaces"], lookup)

        self.assertEqual([], missing)

    def test_term_without_entry_is_missing_once(self):
        missing = tl.missing_terms(["influencing factors", "Influencing Factors", "structure"], {"structure": "x"})

        self.assertEqual(["influencing factors"], missing)


class SimilarityTest(unittest.TestCase):

    def test_same_words_are_fully_similar_whatever_case_and_punctuation(self):
        self.assertEqual(1.0, te.similarity("Software architects know definitions.", "software architects know definitions"))

    def test_other_words_are_less_similar(self):
        value = te.similarity("Software architects know definitions.", "Software architects ignore all rules.")

        self.assertGreater(value, 0.2)
        self.assertLess(value, 0.8)

    def test_markup_does_not_count(self):
        self.assertEqual(1.0, te.similarity("see {glossary_url}x[building blocks] (R1)", "see building blocks (R1)"))


class BackTranslationTest(unittest.TestCase):

    class Back:
        """Stands in for DeepL translating back into English."""
        def __init__(self, answers):
            self.answers, self.sent = answers, []

        def translate(self, texts, context):
            self.sent += texts
            return [self.answers.get(t, t) for t in texts]

    EN = ["[[LG-01-01]]", "==== LG 01-01: Understand Definitions (R1)", "", "Architects know many",
          "definitions of architecture.", "* building blocks"]
    ES = ["[[LG-01-01]]", "==== OA 01-01: Comprender las definiciones (R1)", "",
          "Los arquitectos conocen muchas definiciones.", "* bloques"]

    def compare(self, answers):
        back = self.Back(answers)
        return te.compare_with_back_translation(self.EN, self.ES, back), back

    def test_every_text_line_is_compared_with_its_english_line(self):
        rows, back = self.compare({
            'OA 01-01: Comprender las definiciones <x id="1"/>': 'LG 01-01: Understand Definitions <x id="1"/>',
            "Los arquitectos conocen muchas definiciones.": "Architects know many definitions of architecture.",
            "bloques": "blocks",
        })

        self.assertEqual(3, len(rows))
        self.assertEqual([1.0, 1.0], [r["similarity"] for r in rows[:2]])
        self.assertLess(rows[2]["similarity"], 1.0)
        self.assertEqual(("* building blocks", "* blocks", "* bloques"),
                         (rows[2]["en"], rows[2]["back"], rows[2]["translation"]))

    def test_lines_without_text_are_not_sent(self):
        _, back = self.compare({})

        self.assertEqual(3, len(back.sent))

    def test_translation_with_another_number_of_lines_cannot_be_compared(self):
        back = self.Back({})

        with self.assertRaises(te.TranslationError):
            te.compare_with_back_translation(self.EN, self.ES[:-1], back)


SOURCE = "\n".join([
    "// tag::EN[]", "[[LG-01-01]]", "==== LG 01-01: Understand (R1)", "", "A building block and interfaces.",
    "// end::EN[]", "",
])
MAIN = "include::01-basics/LG-01-01.adoc[]\n"


class FakeDeepL(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.requests.append(body)
        answer = {"translations": [{"text": "EN:" + t, "billed_characters": len(t)} for t in body["text"]]}
        data = json.dumps(answer).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


class QualityCliTest(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.docs, self.ai, self.vocab = self.root / "docs", self.root / "docs-ai", self.root / "vocabulary"
        self.write(self.docs / "01-basics" / "LG-01-01.adoc", SOURCE)
        self.write(self.docs / "curriculum-foundation.adoc", MAIN)
        self.write(self.ai / "curriculum-foundation.adoc", MAIN)
        self.write(self.ai / "config" / "i18n-definitions.adoc", "// tag::ES[]\n:references: Referencias\n// end::ES[]\n")
        self.write(self.vocab / "en-es.csv", "en,es,status,source,note\n"
                                             "building block,bloque estructural,human,2025.1-ES,\n"
                                             "LG,OA,human,2025.1-ES,\n")
        self.write(self.vocab / "keep-as-is.csv", "term,note\n")
        self.run_tool("sync-ai-sources.py")
        path = self.ai / "01-basics" / "LG-01-01.adoc"
        lines = path.read_text(encoding="utf-8").splitlines()
        group = tl.find_groups(lines)[0][0]
        marker = tl.format_marker(tl.en_hash(group.en.text), tl.vocabulary_fingerprint("es", self.vocab))
        lines = te.put_translation(lines, 0, "ES", [marker, "[[LG-01-01]]", "==== OA 01-01: Comprender (R1)", "",
                                                    "Un componente básico e interfaces."])
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    @staticmethod
    def write(path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def run_tool(self, script, *args, env=None):
        command = [sys.executable, str(TOOLS / script), "--docs", str(self.docs), "--docs-ai", str(self.ai)]
        if script != "sync-ai-sources.py":
            command += ["--vocabulary", str(self.vocab)]
        environment = {k: v for k, v in os.environ.items() if k not in ("DEEPL_AUTH_KEY", "DEEPL_SERVER_URL")}
        environment.update(env or {})
        return subprocess.run(command + list(args), capture_output=True, text=True, env=environment)

    def test_check_terms_names_block_term_and_expected_counterpart(self):
        result = self.run_tool("check-terms.py")

        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertIn("docs-ai/01-basics/LG-01-01.adoc", result.stdout)
        self.assertIn("building block -> bloque estructural", result.stdout)
        self.assertIn("ES: 1 of 1 blocks", result.stdout)

    def test_check_terms_strict_fails_on_a_deviation(self):
        self.assertEqual(1, self.run_tool("check-terms.py", "--strict").returncode)

    def test_check_terms_is_quiet_when_the_terms_agree(self):
        path = self.ai / "01-basics" / "LG-01-01.adoc"
        path.write_text(path.read_text(encoding="utf-8").replace("componente básico", "bloque estructural"),
                        encoding="utf-8")

        result = self.run_tool("check-terms.py", "--strict")

        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertIn("ES: 0 of 1 blocks", result.stdout)

    def test_check_terms_reports_a_whole_heading_that_is_not_the_vocabulary_entry(self):
        with (self.vocab / "en-es.csv").open("a", encoding="utf-8") as f:
            f.write("understand,entender,human,2025.1-ES,\n")
        self.write(self.vocab / "deepl-exclude.txt", "understand\n")     # not enforced by DeepL

        result = self.run_tool("check-terms.py")

        self.assertIn("Understand -> Entender", result.stdout)

    def test_coverage_lists_english_terms_without_entry(self):
        self.write(self.docs / "01-basics" / "LG-01-01.adoc",
                   SOURCE.replace("A building block and interfaces.",
                                  "{glossary_url}building-block[building blocks] and {glossary_url}interface[interfaces]"))
        self.run_tool("sync-ai-sources.py")

        result = self.run_tool("check-terms.py", "--coverage")

        self.assertIn("interfaces", result.stdout)
        self.assertNotIn("building blocks", result.stdout)
        self.assertIn("Understand", result.stdout)

    def test_back_translation_writes_a_report_sorted_by_similarity(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), FakeDeepL)
        server.requests = []
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        report = self.root / "back"

        result = self.run_tool("back-translate.py", "--report", str(report),
                               env={"DEEPL_AUTH_KEY": "test-key:fx",
                                    "DEEPL_SERVER_URL": f"http://127.0.0.1:{server.server_address[1]}"})

        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        request = server.requests[0]
        self.assertEqual(("ES", "EN-US"), (request["source_lang"], request["target_lang"]))
        self.assertNotIn("glossary_id", request)
        rows = (report / "back-translation-es.tsv").read_text(encoding="utf-8").splitlines()
        self.assertEqual("similarity\tfile\tenglish\tback-translation\ttranslation", rows[0])
        self.assertEqual(3, len(rows))
        self.assertIn("docs-ai/01-basics/LG-01-01.adoc", rows[1])
        self.assertLessEqual(float(rows[1].split("\t")[0]), float(rows[2].split("\t")[0]))
        self.assertIn("ES: 2 lines compared", result.stdout)

    def test_back_translation_refuses_to_run_without_a_key(self):
        result = self.run_tool("back-translate.py", "--report", str(self.root / "back"))

        self.assertNotEqual(0, result.returncode)
        self.assertIn("DEEPL_AUTH_KEY", result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
