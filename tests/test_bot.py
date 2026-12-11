import io
import json
import os
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch
import bot

def page(sid, scope, text, priority="primary", number=1, url="https://giki.edu.pk/test.pdf"):
    return dict(source_id=sid, title=sid, url=url, citation_url=url+f"#page={number}", page=number,
                text=text, scope=scope, priority=priority, edition="test", retrieval_eligible=True)

class LibraryTests(unittest.TestCase):
    def library(self, rows, **kwargs):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = Path(tmp.name)/"pages.jsonl"
        path.write_text("\n".join(json.dumps(p) for p in rows), encoding="utf-8")
        return bot.Library(path, **kwargs)

    def test_program_level_and_archive_separation(self):
        lib = self.library([page("ug", "undergraduate", "probation sgpa academic standing"),
                            page("pg", "graduate", "probation sgpa academic standing"),
                            page("old", "undergraduate", "probation sgpa academic standing", "archive"),
                            page("fes", "FES only", "probation sgpa academic standing")])
        self.assertEqual({r["source_id"] for r in lib.search("prob")}, {"ug"})

    def test_probation_companion_pages_preserve_warning_and_removal(self):
        url="https://giki.edu.pk/Student-Handbook-2023-24.pdf"
        lib=self.library([page("handbook", "undergraduate", "Academic warning after consecutive semesters",number=20,url=url),
                          page("handbook", "undergraduate", "Roll removal after consecutive regular semesters",number=21,url=url),
                          page("handbook", "undergraduate", "Probation course load and exceptions",number=15,url=url)])
        self.assertEqual({r["page"] for r in lib.search("double prob")}, {15,20,21})

    def test_no_match_returns_no_evidence(self):
        self.assertEqual(self.library([page("lib", "general", "books borrowing library")]).search("zebras"), [])

class GeminiTests(unittest.TestCase):
    def setUp(self):
        self.env=patch.dict(os.environ, {"GEMINI_API_KEY":"test-placeholder", "GEMINI_MODEL":"gemini-4-hydrogen"})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.results=[page("h", "undergraduate", "test source")]

    def test_invalid_citation_rejected(self):
        reply={"candidates":[{"content":{"parts":[{"text":"Claim [S99]"}]}}]}
        with self.assertRaisesRegex(RuntimeError,"source-ID"):
            bot.generate("test",self.results,transport=lambda *a,**k:io.BytesIO(json.dumps(reply).encode()))

    def test_grouped_citations_are_normalized_and_validated(self):
        answer, ids = bot.validate_citations("Rule [S1, S2].", 2)
        self.assertEqual(answer, "Rule [S1] [S2].")
        self.assertEqual(ids, {1, 2})
        with self.assertRaises(RuntimeError):
            bot.validate_citations("Rule [S1, S99].", 2)

    def test_503_falls_back_only_to_allowed_free_model(self):
        models=[]
        def transport(req, **kwargs):
            models.append(req.full_url.split("/")[-1].split(":")[0])
            if len(models)==1:
                raise urllib.error.HTTPError(req.full_url,503,"Busy",{},None)
            return io.BytesIO(json.dumps({"candidates":[{"content":{"parts":[{"text":"Answer [S1]"}]}}]}).encode())
        result=bot.generate("test",self.results,transport=transport)
        self.assertEqual(result["model"],"gemini-3.5-flash-lite")
        self.assertEqual(models,["gemini-4-hydrogen","gemini-3.5-flash-lite"])

    def test_fast_mode_does_not_escalate_to_larger_models(self):
        calls=[]
        def transport(req, **kwargs):
            calls.append(req)
            raise urllib.error.HTTPError(req.full_url,503,"Busy",{},None)
        with patch.dict(os.environ,{"GEMINI_MODEL":"gemini-3.5-flash-lite"}):
            with self.assertRaisesRegex(RuntimeError,"temporarily unavailable"):
                bot.generate("test",self.results,transport=transport)
        self.assertEqual(len(calls),1)

    def test_quota_error_does_not_spend_more_requests(self):
        calls=[]
        def transport(req, **kwargs):
            calls.append(req)
            raise urllib.error.HTTPError(req.full_url,429,"Quota",{},None)
        with self.assertRaisesRegex(RuntimeError,"quota"):
            bot.generate("test",self.results,transport=transport)
        self.assertEqual(len(calls),1)

    def test_no_key_stays_local(self):
        with patch.dict(os.environ,{"GEMINI_API_KEY":""}):
            with self.assertRaisesRegex(RuntimeError,"Set GEMINI_API_KEY"):
                bot.generate("test",self.results)

if __name__ == "__main__":
    unittest.main()
