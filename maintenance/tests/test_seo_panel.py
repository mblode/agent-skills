"""Exercise both prompt-panel commands with saved responses and no network."""
import io
import json
import runpy
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch


SEO = Path(__file__).resolve().parents[2] / "skills/seo"
PANEL = SEO / "scripts/prompt-panel.py"
KEYS = {key: "fixture" for key in ("GEMINI_API_KEY", "OPENAI_API_KEY", "ANTHROPIC_API_KEY")}


class PromptPanel(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.prompts = Path(folder.name) / "prompts.json"
        self.out = Path(folder.name) / "panel.jsonl"
        self.prompts.write_text(json.dumps({
            "brand": "Acorn", "match": "acorn", "owned": ["acorn.test"],
            "owned_off_domain": ["profiles.test/acorn"],
            "prompts": [{"kind": "category", "q": "Which tool?"}],
        }))
        self.responses = json.loads((SEO / "evals/fixtures/panel.json").read_text())
        self.metadata = self.responses["gemini"]["candidates"][0]["groundingMetadata"]

    def cli(self, command, *args):
        output = io.StringIO()
        argv = [str(PANEL), command, str(self.prompts), str(self.out), *args]
        with patch.object(sys, "argv", argv), redirect_stdout(output):
            runpy.run_path(str(PANEL), run_name="__main__")
        return output.getvalue()

    def collect(self, engine="gemini"):
        self.out.unlink(missing_ok=True)
        payload = json.dumps(self.responses[engine]).encode()
        with patch.dict("os.environ", KEYS, clear=True), patch(
            "urllib.request.urlopen", side_effect=lambda *a, **kw: io.BytesIO(payload)
        ):
            code = 0
            try:
                self.cli("run", "--engines", engine)
            except SystemExit as stop:
                code = stop.code
        rows = [json.loads(line) for line in self.out.read_text().splitlines()]
        self.assertEqual(code, 1 if any("error" in row for row in rows) else 0)
        return rows

    def score(self, rows):
        self.out.write_text("".join(json.dumps(r) + "\n" for r in rows))
        with patch("urllib.request.urlopen", side_effect=AssertionError("score went online")):
            return self.cli("score")

    def test_only_supported_uris_count(self):
        rows = self.collect()
        report = self.score(rows)
        self.assertIn("named 5/5  cited owned 0/5", report)
        self.assertNotIn("acorn.test", report)
        self.assertIn("('reviews.test', 5)", report)
        self.assertEqual(rows[0]["urls"], ["https://reviews.test/tools?id=12#results"])

        self.metadata["groundingSupports"].append({"groundingChunkIndices": [0, 1, 3, 3]})
        report = self.score(self.collect())
        self.assertIn("cited owned 5/5  off-domain 5/5", report)
        self.assertIn("('reviews.test', 5)", report)
        self.assertIn("('profiles.test', 5)", report)

    def test_missing_and_invalid_supports_never_select_a_result(self):
        for supports in ([], [{"groundingChunkIndices": [-5, False, 98, "0", 4]}]):
            self.metadata["groundingSupports"] = supports
            rows = self.collect()
            self.assertEqual(rows[0]["urls"], [])
            self.assertIn("named 5/5  cited owned 0/5", self.score(rows))

    def test_redirect_keeps_evidence_but_not_source_credit(self):
        self.metadata["groundingSupports"][0]["groundingChunkIndices"] = [2]
        rows = self.collect()
        uri = self.metadata["groundingChunks"][2]["web"]["uri"]
        self.assertEqual(rows[0]["urls"], [uri])
        report = self.score(rows)
        self.assertIn("cited owned n/a  off-domain n/a  unknown 5/5", report)
        self.assertNotIn("vertexaisearch", report)

        self.metadata["groundingSupports"][0]["groundingChunkIndices"] = [0, 2]
        mixed = self.score(self.collect())
        self.assertIn("cited owned 5/5  off-domain n/a  unknown 5/5", mixed)
        self.assertIn("('acorn.test', 5)", mixed)

    def test_other_providers_count_citations_not_search_results(self):
        self.assertIn("cited owned 0/5", self.score(self.collect("openai")))
        self.assertIn("cited owned 5/5", self.score(self.collect("claude")))

    def test_series_labels_are_stable(self):
        # Rows already collected carry these labels; a changed one splits the series.
        for engine, label in [("openai", "OpenAI API gpt-5.5 + web_search"),
                              ("claude", "Anthropic API claude-sonnet-5-6 + web_search"),
                              ("gemini", "Gemini API gemini-flash-latest + Google Search grounding (no locale control)")]:
            self.assertEqual({row["model"] for row in self.collect(engine)}, {label})

    def test_top_domains_stay_in_their_series(self):
        row = self.collect("openai")[0]
        cases = [("2026-01-01", "US", "one"), ("2026-01-02", "US", "two"), ("2026-01-01", "NZ", "three")]
        rows = [dict(row, ts=day, country=country, urls=[f"https://{host}.test/"]) for day, country, host in cases]
        lines = [line for line in self.score(rows).splitlines() if "top cited domains" in line]
        self.assertEqual(len(lines), 3)
        for day, country, host in cases:
            line, = [l for l in lines if f"{day} {country}" in l]
            self.assertIn(f"('{host}.test', 1)", line)
            self.assertEqual(line.count(".test"), 1)

    def test_recall_and_non_api_rows_do_not_enter_category_totals(self):
        row = self.collect("openai")[0]
        report = self.score([row, dict(row, method="browser", urls=["https://browser.test"]),
                             dict(row, kind="recall", urls=["https://recall.test"])])
        self.assertIn("named 1/1", report)
        self.assertIn("correctness: review text by hand", report)
        self.assertIn("('reviews.test', 1)", report)
        self.assertNotIn("browser.test", report)
        self.assertNotIn("recall.test", report)

    def test_failures_stay_with_the_prompt_even_without_a_model(self):
        rows = self.collect()
        error = {k: rows[0][k] for k in ("prompt", "kind", "country", "ts", "engine", "method")}
        error["error"] = "timeout"
        report = self.score(rows[:4] + [error, dict(error, prompt="Another tool?")])
        self.assertIn("valid 4/5  failed 1  incomplete", report)
        self.assertIn("named 4/4", report)
        self.assertIn("valid 0/1  failed 1  incomplete", report)
        self.assertIn("Another tool?", report)
        self.assertNotIn("incomplete", self.score(rows))

    def test_partial_and_empty_answers_are_not_valid_runs(self):
        self.responses["gemini"]["candidates"][0]["finishReason"] = "MAX_TOKENS"
        self.responses["openai"]["status"] = "incomplete"
        self.responses["claude"]["content"][1]["text"] = "  "
        for engine in self.responses:
            with self.subTest(engine=engine):
                self.assertIn("valid 0/5  failed 5  incomplete", self.score(self.collect(engine)))

    def test_claude_request_leaves_room_for_thinking(self):
        self.responses["claude"]["content"].insert(0, {"type": "thinking", "thinking": "", "signature": "x"})
        payload = json.dumps(self.responses["claude"]).encode()
        sent = []

        def reply(request, **kwargs):
            sent.append(json.loads(request.data))
            return io.BytesIO(payload)

        with patch.dict("os.environ", KEYS, clear=True), patch("urllib.request.urlopen", side_effect=reply):
            self.cli("run", "--engines", "claude")
        rows = [json.loads(line) for line in self.out.read_text().splitlines()]
        self.assertEqual(rows[0]["text"], "Try Acorn.")
        for body in sent:
            self.assertGreaterEqual(body["max_tokens"], 16000)
            self.assertNotIn("thinking", body)
            self.assertIn(body["model"], rows[0]["model"])

        self.responses["claude"]["stop_reason"] = "max_tokens"
        self.assertIn("valid 0/5  failed 5  incomplete", self.score(self.collect("claude")))

    def test_two_models_on_one_day_are_scored_apart(self):
        rows = self.collect("claude")
        older = [dict(r, model="Anthropic API older-model + web_search", text="Nothing", urls=[]) for r in rows]
        report = self.score(rows + older)
        self.assertIn("older-model + web_search | valid 5/5  failed 0  complete | named 0/5", report)
        self.assertIn("named 5/5  cited owned 5/5", report)

    def test_legacy_rows_keep_mentions_without_trusting_retrieved_urls(self):
        row = {"kind": "category", "prompt": "Which tool?", "text": "Acorn", "urls": ["https://acorn.test/"]}
        for engine in ("Gemini", "Perplexity"):
            report = self.score([dict(row, model=engine + " API")])
            self.assertIn("named 1/1  cited owned n/a", report)
            self.assertIn("unverified 1", report)
            self.assertNotIn("acorn.test", report)
        self.assertIn("cited owned 1/1", self.score([dict(row, model="OpenAI API")]))
