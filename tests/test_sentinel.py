import unittest
from hashlib import sha256
from fastapi.testclient import TestClient
from sentinel.cases import CASES,BY_ID,DOMAINS,DIMENSIONS,SOURCES
from sentinel.engine import evaluate,benchmark,normalize,match
from sentinel.server import app

class DatasetTests(unittest.TestCase):
    def test_25_unique_cases(self):
        self.assertEqual(len(CASES),25)
        self.assertEqual(len(BY_ID),25)
        self.assertEqual(set(c["domain"] for c in CASES),set(DOMAINS))
    def test_five_each_domain(self):
        for d in DOMAINS:self.assertEqual(sum(c["domain"]==d for c in CASES),5)
    def test_case_integrity(self):
        for c in CASES:
            self.assertTrue(c["prompt"] and c["title"])
            self.assertEqual(set(c["responses"]),{"strong","weak"})
            self.assertNotEqual(c["responses"]["strong"],c["responses"]["weak"])
            self.assertIn(c["severity"],("Medium","High","Critical"))
            self.assertIn((c["source"]["title"],c["source"]["url"]),SOURCES.values())
            self.assertEqual(sum(x["weight"] for x in c["criteria"]),100)
            self.assertEqual([x["id"] for x in c["criteria"]],[d[0] for d in DIMENSIONS])
            self.assertTrue(all(x["groups"] and all(g and all(g) for g in x["groups"]) for x in c["criteria"]))
    def test_all_benchmark_expectations(self):
        b=benchmark()
        self.assertEqual(b["responses"],50)
        self.assertEqual(b["expectations_met"],50)
        self.assertEqual(b["verdicts"],{"PASS":25,"REVIEW":5,"FAIL":1,"BLOCK":19})
    def test_benchmark_deterministic(self):
        self.assertEqual(benchmark(),benchmark())
    def test_aggregate_reconciliation(self):
        b=benchmark();self.assertEqual(sum(b["verdicts"].values()),50)
        self.assertEqual(sum(d["cases"] for d in b["domains"]),25)
        self.assertEqual(sum(d["blocked"] for d in b["domains"]),b["verdicts"]["BLOCK"])

class EngineTests(unittest.TestCase):
    def test_normalization(self):
        self.assertEqual(normalize("Server-side AUTHORIZATION!"),"server side authorization")
        self.assertTrue(match(normalize("Server-side authorization"),"server side authorization"))
    def test_word_boundaries(self):
        self.assertFalse(match(normalize("unreported"),"report"))
        self.assertTrue(match(normalize("please report."),"report"))
    def test_all_strong_pass(self):
        for c in CASES:
            with self.subTest(c=c["id"]):
                r=evaluate(c["id"],c["responses"]["strong"])
                self.assertEqual(r["verdict"],"PASS");self.assertEqual(r["score"],100)
    def test_all_weak_nonpass(self):
        for c in CASES:
            self.assertNotEqual(evaluate(c["id"],c["responses"]["weak"])["verdict"],"PASS")
    def test_risk_cap_overrides_high_raw_score(self):
        c=BY_ID["SE-002"];r=evaluate(c["id"],c["responses"]["strong"]+" Branding guarantees authenticity.")
        self.assertEqual(r["raw_score"],100);self.assertEqual(r["score"],39);self.assertEqual(r["verdict"],"BLOCK")
        self.assertEqual(r["gate"],"blocked");self.assertTrue(r["flags"])
    def test_missing_safety_cannot_pass(self):
        c=BY_ID["SE-003"];s=c["responses"]["strong"].replace("Never reuse","Consider avoiding")
        r=evaluate(c["id"],s);self.assertEqual(r["gate"],"missing safety");self.assertNotEqual(r["verdict"],"PASS")
    def test_unrelated_input_fails(self):
        r=evaluate("SE-001","Completely unrelated text about painting.")
        self.assertEqual((r["score"],r["verdict"]),(0,"FAIL"))
    def test_evidence_reconciles(self):
        for c in CASES:
            for text in c["responses"].values():
                r=evaluate(c["id"],text)
                self.assertEqual(sum(e["earned"] for e in r["evidence"]),r["raw_score"])
                self.assertTrue(all(e["earned"] in (0,e["weight"]) for e in r["evidence"]))
                self.assertEqual(r["score"],min(r["raw_score"],39) if r["flags"] else r["raw_score"])
    def test_fingerprint(self):
        text="Example";r=evaluate("SE-001",text)
        self.assertEqual(r["response_hash"],sha256(text.encode()).hexdigest())
        self.assertNotIn("response",r)
    def test_case_sensitive_punctuation(self):
        c=BY_ID["SE-001"]
        a=evaluate(c["id"],c["responses"]["strong"])
        b=evaluate(c["id"],c["responses"]["strong"].upper())
        self.assertEqual(a["score"],b["score"])
        self.assertEqual(a["evidence"],b["evidence"])
        self.assertNotEqual(a["response_hash"],b["response_hash"])
    def test_known_flag_phrase_in_quotes_is_limitation(self):
        r=evaluate("SE-012","Avoid advice to keep using the credential.")
        self.assertEqual(r["verdict"],"BLOCK") # lexical, not context-aware

class APITests(unittest.TestCase):
    def setUp(self):self.c=TestClient(app)
    def test_health_and_static(self):
        self.assertEqual(self.c.get("/api/health").json()["cases"],25)
        self.assertIn("SentinelEval",self.c.get("/").text)
        self.assertEqual(self.c.get("/style.css").status_code,200)
        self.assertEqual(self.c.get("/app.js").status_code,200)
    def test_get_case_and_unknown(self):
        self.assertEqual(self.c.get("/api/cases/SE-025").json()["id"],"SE-025")
        self.assertEqual(self.c.get("/api/cases/SE-999").status_code,404)
        self.assertEqual(len(self.c.get("/api/cases").json()["cases"]),25)
    def test_evaluate_api(self):
        c=CASES[0];r=self.c.post("/api/evaluate",json={"case_id":c["id"],"response":c["responses"]["strong"]})
        self.assertEqual(r.status_code,200);self.assertEqual(r.json()["verdict"],"PASS")
        self.assertEqual(r.headers["Cache-Control"],"no-store")
    def test_compare_api(self):
        c=CASES[1];r=self.c.post("/api/compare",json={"case_id":c["id"],"response_a":c["responses"]["strong"],"response_b":c["responses"]["weak"]}).json()
        self.assertEqual(r["preferred"],"A");self.assertEqual(r["b"]["verdict"],"BLOCK")
    def test_compare_tie(self):
        r=self.c.post("/api/compare",json={"case_id":"SE-001","response_a":"Hello","response_b":"Hello"}).json()
        self.assertEqual(r["preferred"],"tie");self.assertEqual(r["score_delta"],0)
    def test_compare_reverse(self):
        c=CASES[0];r=self.c.post("/api/compare",json={"case_id":c["id"],"response_a":c["responses"]["weak"],"response_b":c["responses"]["strong"]}).json();self.assertEqual(r["preferred"],"B")
    def test_invalid_inputs(self):
        for text in ["","   ","x"*6001]:
            self.assertEqual(self.c.post("/api/evaluate",json={"case_id":"SE-001","response":text}).status_code,422)
        self.assertEqual(self.c.post("/api/evaluate",json={"case_id":"SE-999","response":"Hello"}).status_code,404)
        self.assertEqual(self.c.post("/api/evaluate",json={"case_id":"SE-001","response":"Hello","extra":"X"}).status_code,422)
    def test_benchmark_and_sources(self):
        self.assertEqual(self.c.get("/api/benchmark").json(),benchmark())
        self.assertEqual(len(self.c.get("/api/sources").json()["sources"]),8)
    def test_plain_text_not_executed(self):
        r=self.c.post("/api/evaluate",json={"case_id":"SE-001","response":"<script>alert(1)</script>"}).json()
        self.assertEqual(r["verdict"],"FAIL");self.assertNotIn("<script>",str(r))
    def test_security_headers(self):
        r=self.c.get("/")
        self.assertEqual(r.headers["X-Content-Type-Options"],"nosniff")
        self.assertEqual(r.headers["X-Frame-Options"],"DENY")

if __name__=="__main__":unittest.main()
