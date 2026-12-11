import unittest
from unittest import mock

from analyzer import inputs, llm, matching, research, store
from analyzer.verify import numbers_in, quote_in


def row(kind, status):
    return {"text": f"{kind}-{status}", "kind": kind, "status": status}


class CoreTests(unittest.TestCase):
    def test_quote_check(self):
        resume = "Built REST APIs in Python, Django. Led a team of 4."
        self.assertTrue(quote_in("REST APIs in Python", resume))
        self.assertTrue(quote_in("Led a team of 4.", resume))
        self.assertFalse(quote_in("Kubernetes in production", resume))
        self.assertFalse(quote_in("", resume))
        self.assertFalse(quote_in("Java", "Expert in JavaScript"))
        self.assertTrue(numbers_in("pay is 12 to 18 LPA", 12, 18))
        self.assertFalse(numbers_in("pay is 12 LPA", 12, 18))

    def test_score(self):
        rows = [row("must", "met"), row("must", "missing"), row("nice", "met")]
        s = matching.score(rows, 4, 2, "some")
        self.assertEqual(s["total"], 55)  # 30 + 10 + 10 + 5
        self.assertEqual(s["missing_must"], ["must-missing"])
        self.assertEqual(matching.score([row("must", "met")], 0, 0, "strong")["total"], 100)
        self.assertIsNone(matching.score([], 0, 0, "strong")["total"])

    def test_verdict(self):
        self.assertEqual(matching.verdict(80, [], 0, 0)[0], "Apply")
        self.assertEqual(matching.verdict(80, ["Java"], 0, 0)[0], "Maybe")
        self.assertEqual(matching.verdict(80, [], 10, 15)[0], "Maybe")
        self.assertEqual(matching.verdict(65, [], 0, 0)[0], "Maybe")
        self.assertEqual(matching.verdict(40, [], 0, 0)[0], "Skip")

    def test_invented_proof_is_downgraded(self):
        job = {"role": "Dev", "requirements": [{"text": "Python", "kind": "must"},
                                              {"text": "AWS", "kind": "must"}]}
        fake = {"results": [{"id": 0, "status": "met", "evidence": "5 years of Python"},
                            {"id": 1, "status": "met", "evidence": "AWS certified architect"}],
                "domain_fit": "some", "resume_tips": []}
        with mock.patch.object(llm, "ask_json", return_value=fake):
            rows = matching.judge(job, "I have 5 years of Python experience.")["rows"]
        self.assertEqual([r["status"] for r in rows], ["met", "partial"])

    def test_unsupported_facts_are_dropped(self):
        pages = [{"title": "t", "url": "https://example.com", "text": "Acme offers health insurance."}]
        fake = {"points": [{"point": "Insurance", "source": 0, "quote": "offers health insurance"},
                           {"point": "Free cars", "source": 0, "quote": "free company cars"},
                           {"point": "Bad id", "source": 7, "quote": "health insurance"}]}
        with mock.patch.object(research, "search", return_value=pages), \
             mock.patch.object(research, "fetch_pages", return_value=pages), \
             mock.patch.object(llm, "ask_json", return_value=fake):
            points = research.topic_facts("Acme", "benefits")
        self.assertEqual([p["point"] for p in points], ["Insurance"])

    def test_market_pay_is_not_labelled_as_company_pay(self):
        pages = [{"title": "Python salary Chennai", "url": "https://example.com/a", "text": "Senior: 14 to 28 LPA"},
                 {"title": "Acme salaries", "url": "https://example.com/b", "text": "Senior: 10 to 12 LPA"}]
        fake = {"figures": [
            {"scope": "this company", "role": "Dev", "low_lpa": 14, "high_lpa": 28, "source": 0,
             "quote": "Senior: 14 to 28 LPA"},
            {"scope": "this company", "role": "Dev", "low_lpa": 10, "high_lpa": 12, "source": 1,
             "quote": "Senior: 10 to 12 LPA"}]}
        with mock.patch.object(research, "search", return_value=pages), \
             mock.patch.object(research, "fetch_pages", return_value=pages), \
             mock.patch.object(llm, "ask_json", return_value=fake):
            figures = research.salary_figures("Acme Pvt Ltd", "Dev", "Chennai")
        self.assertEqual([f["scope"] for f in figures], ["market", "this company"])

    def test_broken_model_answer_is_retried(self):
        def reply(content):
            return mock.Mock(status_code=200, json=lambda: {"message": {"content": content}})
        schema = llm.obj(a=llm.STR)
        answers = [reply('{"a": "'), reply('{"wrong": 1}'), reply('```json\n{"a": "b"}\n```')]
        with mock.patch.object(llm.requests, "post", side_effect=answers):
            self.assertEqual(llm.ask_json("s", "u", schema), {"a": "b"})
        with mock.patch.object(llm.requests, "post", return_value=reply("")):
            self.assertRaises(llm.LLMError, llm.ask_json, "s", "u", schema)

    def test_job_links(self):
        self.assertTrue(inputs.must_paste("https://in.linkedin.com/jobs/view/1"))
        self.assertFalse(inputs.must_paste("https://notlinkedin.com/x"))
        html = ('<script type="application/ld+json">{"@type":"JobPosting","title":"Dev",'
                '"hiringOrganization":{"name":"Acme"},"description":"<p>Write code</p>"}</script>')
        text = inputs.jobposting_from_html(html)
        self.assertIn("Acme", text)
        self.assertIn("Write code", text)

    def test_history(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d, mock.patch.object(store, "DB", Path(d) / "h.db"):
            store.save({"verdict": "Apply"})
            self.assertEqual(store.history()[0]["verdict"], "Apply")


if __name__ == "__main__":
    unittest.main()
