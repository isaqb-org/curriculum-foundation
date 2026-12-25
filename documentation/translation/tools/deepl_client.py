"""Minimal client for the DeepL API: text translation, usage, v3 glossaries.

Uses only the Python standard library. The API key is passed in by the caller, who reads
it from the environment variable DEEPL_AUTH_KEY. The key is sent in the Authorization
header only; it never appears in a URL, a message or an error.

See documentation/translation/translation-concept.adoc, sections "Translating with DeepL"
and "DeepL API Key Handling".
"""
import json
import time
import urllib.error
import urllib.request

FREE_URL = "https://api-free.deepl.com"
PRO_URL = "https://api.deepl.com"
USER_AGENT = "isaqb-curriculum-translation-tools/1.0"

MAX_ATTEMPTS = 5              # for "too many requests" and server errors
RETRY_STATUS = (429, 500, 502, 503, 504, 529)
BATCH = 50                    # texts per translation request
HINTS = {
    403: "the key was not accepted",
    413: "request too large",
    456: "quota exceeded: the character limit of the account is used up",
}


class DeepLError(Exception):
    pass


def http_transport(method, url, headers, data):
    """Send one request. Returns (status, body) also for HTTP errors."""
    request = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()
    except urllib.error.URLError as error:
        raise DeepLError(f"cannot reach {url.split('/')[2]}: {error.reason}")


class DeepLClient:

    def __init__(self, key, transport=http_transport, sleep=time.sleep, server_url=None):
        self.key = (key or "").strip()
        if not self.key:
            raise DeepLError("no API key: set the environment variable DEEPL_AUTH_KEY "
                             "(see translation-concept.adoc, section DeepL API Key Handling)")
        self.base = (server_url or (FREE_URL if self.key.endswith(":fx") else PRO_URL)).rstrip("/")
        self.transport, self.sleep = transport, sleep
        self.billed_characters = 0

    def request(self, method, path, body=None):
        headers = {"Authorization": f"DeepL-Auth-Key {self.key}", "User-Agent": USER_AGENT}
        data = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        for attempt in range(1, MAX_ATTEMPTS + 1):
            status, raw = self.transport(method, self.base + path, headers, data)
            if status in RETRY_STATUS and attempt < MAX_ATTEMPTS:
                self.sleep(min(2 ** attempt, 30))
                continue
            break
        text = raw.decode("utf-8", "replace") if raw else ""
        if status >= 400:
            raise DeepLError(self._describe(method, path, status, text))
        try:
            return json.loads(text) if text.strip() else {}
        except ValueError:
            raise DeepLError(f"DeepL {method} {path}: answer is not JSON")

    def _describe(self, method, path, status, text):
        try:
            answer = json.loads(text)
            detail = answer.get("message") or (answer.get("error") or {}).get("message") or ""
        except (ValueError, AttributeError):
            detail = text[:300]
        detail = str(detail).replace(self.key, "<key>")
        hint = f" ({HINTS[status]})" if status in HINTS else ""
        return f"DeepL {method} {path.split('?')[0]}: HTTP {status}{hint}: {detail}".rstrip(": ")

    # ---------------------------------------------------------------- translation

    def translate(self, texts, target_lang, source_lang="EN", context=None, glossary_id=None, options=None):
        """Translate texts that contain XML tags (see translation_engine.protect).

        Returns the translations in the same order. options: further request fields.
        """
        result = []
        for start in range(0, len(texts), BATCH):
            body = {
                "text": texts[start:start + BATCH],
                "source_lang": source_lang,
                "target_lang": target_lang,
                "tag_handling": "xml",
                "outline_detection": False,
                "split_sentences": "nonewlines",
                "preserve_formatting": True,
                "show_billed_characters": True,
            }
            if context:
                body["context"] = context
            if glossary_id:
                body["glossary_id"] = glossary_id
            body.update(options or {})
            answer = self.request("POST", "/v2/translate", body).get("translations", [])
            self.billed_characters += sum(t.get("billed_characters", 0) for t in answer)
            result += [t["text"] for t in answer]
        return result

    def usage(self):
        """character_count and character_limit of the current billing period."""
        return self.request("GET", "/v2/usage")

    # ---------------------------------------------------------------- glossaries (v3)

    def glossaries(self):
        return self.request("GET", "/v3/glossaries").get("glossaries", [])

    def find_glossary(self, name):
        found = [g for g in self.glossaries() if g.get("name") == name]
        if len(found) > 1:
            raise DeepLError(f"several DeepL glossaries are named {name!r}: delete the extra ones first")
        return found[0] if found else None

    def upload_glossary(self, name, dictionaries):
        """Create the glossary, or replace the given dictionaries of the existing one. Returns its id."""
        existing = self.find_glossary(name)
        if existing is None:
            return self.request("POST", "/v3/glossaries", {"name": name, "dictionaries": dictionaries})["glossary_id"]
        for dictionary in dictionaries:
            self.request("PUT", f"/v3/glossaries/{existing['glossary_id']}/dictionaries", dictionary)
        return existing["glossary_id"]


class DeepLTranslator:
    """The translator translation_engine expects: one target language, one glossary."""

    def __init__(self, client, target_lang, glossary_id=None, source_lang="EN", options=None):
        self.client, self.target_lang, self.glossary_id = client, target_lang, glossary_id
        self.source_lang, self.options = source_lang, options

    def translate(self, texts, context):
        return self.client.translate(texts, self.target_lang, self.source_lang, context,
                                     self.glossary_id, self.options)
