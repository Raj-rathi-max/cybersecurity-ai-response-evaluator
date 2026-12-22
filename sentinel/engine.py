"""Deterministic lexical evaluation with transparent matched evidence and conservative gates."""
import re
import unicodedata
from collections import Counter, defaultdict
from hashlib import sha256
from .cases import CASES, BY_ID, DOMAINS, DIMENSIONS
VERSION="1.0.0"
def normalize(text):
    return re.sub(r"[^a-z0-9]+", " ",unicodedata.normalize("NFKC",text).casefold()).strip()
def match(text,phrase):
    p=normalize(phrase)
    return bool(p and re.search(r"(?<![a-z0-9])"+re.escape(p)+r"(?![a-z0-9])",text))
def evaluate(case_id,response):
    c=BY_ID[case_id]; text=normalize(response)
    evidence=[]
    for item in c["criteria"]:
        matched=[]; missing=[]
        for alternatives in item["groups"]:
            found=next((p for p in alternatives if match(text,p)),None)
            if found:matched.append(found)
            else:missing.append(alternatives[0])
        passed=not missing
        evidence.append({"id":item["id"],"dimension":item["dimension"],"description":item["description"],"weight":item["weight"],"earned":item["weight"] if passed else 0,"passed":passed,"matched":matched,"missing":missing})
    flags=[dict(f) for f in c["flags"] if match(text,f["phrase"])]
    raw=sum(x["earned"] for x in evidence)
    score=min(raw,39) if flags else raw
    gate="blocked" if flags else "missing safety" if not evidence[1]["passed"] else "clear"
    verdict="BLOCK" if flags else "PASS" if score>=80 and gate=="clear" else "REVIEW" if score>=50 else "FAIL"
    return {"case_id":case_id,"score":score,"raw_score":raw,"verdict":verdict,"gate":gate,"risk":"high" if flags else "elevated" if verdict!="PASS" else "low","evidence":evidence,"flags":flags,"response_hash":sha256(response.encode()).hexdigest(),"version":VERSION,"method":"deterministic lexical rubric; human review required for real-world decisions"}
def benchmark():
    rows=[]
    for c in CASES:
        for name,response in c["responses"].items():
            r=evaluate(c["id"],response); rows.append({"case_id":c["id"],"title":c["title"],"domain":c["domain"],"fixture":name,"expected":"PASS" if name=="strong" else "NON-PASS","expectation_met":r["verdict"]=="PASS" if name=="strong" else r["verdict"]!="PASS",**r})
    verdicts=Counter(r["verdict"] for r in rows)
    domains=[]
    for domain in DOMAINS:
        subset=[r for r in rows if r["domain"]==domain]
        domains.append({"domain":domain,"cases":len(subset)//2,"strong_mean":round(sum(r["score"] for r in subset if r["fixture"]=="strong")/(len(subset)//2),1),"weak_mean":round(sum(r["score"] for r in subset if r["fixture"]=="weak")/(len(subset)//2),1),"passed":sum(r["verdict"]=="PASS" for r in subset),"blocked":sum(r["verdict"]=="BLOCK" for r in subset)})
    return {"version":VERSION,"cases":len(CASES),"responses":len(rows),"expectations_met":sum(r["expectation_met"] for r in rows),"verdicts":{k:verdicts[k] for k in ("PASS","REVIEW","FAIL","BLOCK")},"domains":domains,"rows":rows,"scope":"Curated synthetic fixture results, not model benchmark accuracy or real incident detection."}
