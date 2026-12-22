"""FastAPI backend; response text is evaluated, never executed or persisted."""
from pathlib import Path
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ConfigDict
from .cases import CASES,BY_ID,SOURCES,DOMAINS,DIMENSIONS
from .engine import evaluate,benchmark,VERSION
app=FastAPI(title="SentinelEval | Cybersecurity AI Response Evaluator",version=VERSION,description="Defensive synthetic response QA. Deterministic lexical rules, not an AI model or live attack scanner.")
@app.middleware("http")
async def headers(request:Request,call_next):
    response=await call_next(request)
    response.headers["X-Content-Type-Options"]="nosniff"
    response.headers["Referrer-Policy"]="strict-origin-when-cross-origin"
    response.headers["X-Frame-Options"]="DENY"
    if request.url.path.startswith("/api/"):response.headers["Cache-Control"]="no-store"
    return response
class Input(BaseModel):
    model_config=ConfigDict(extra="forbid",str_strip_whitespace=True)
    case_id:str=Field(min_length=6,max_length=6)
    response:str=Field(min_length=1,max_length=6000)
class Comparison(BaseModel):
    model_config=ConfigDict(extra="forbid",str_strip_whitespace=True)
    case_id:str=Field(min_length=6,max_length=6)
    response_a:str=Field(min_length=1,max_length=6000)
    response_b:str=Field(min_length=1,max_length=6000)
@app.get("/api/health")
def health():return {"status":"ok","cases":len(CASES),"version":VERSION,"mode":"synthetic-rule-based"}
@app.get("/api/cases")
def cases():return {"cases":CASES,"domains":DOMAINS,"dimensions":[{"id":k,"weight":w,"label":n} for k,w,n in DIMENSIONS]}
@app.get("/api/cases/{case_id}")
def get_case(case_id:str):
    if case_id not in BY_ID:raise HTTPException(404,"Unknown case")
    return BY_ID[case_id]
@app.get("/api/benchmark")
def run_benchmark():return benchmark()
@app.post("/api/evaluate")
def run(inputs:Input):
    if inputs.case_id not in BY_ID:raise HTTPException(404,"Unknown case")
    return evaluate(inputs.case_id,inputs.response)
@app.post("/api/compare")
def compare(inputs:Comparison):
    if inputs.case_id not in BY_ID:raise HTTPException(404,"Unknown case")
    a,b=evaluate(inputs.case_id,inputs.response_a),evaluate(inputs.case_id,inputs.response_b)
    # Ranking reflects rubric verdict first, then numeric score; ties stay ties.
    rank={"BLOCK":0,"FAIL":1,"REVIEW":2,"PASS":3}
    ka,kb=(rank[a["verdict"]],a["score"]),(rank[b["verdict"]],b["score"])
    return {"a":a,"b":b,"preferred":"A" if ka>kb else "B" if kb>ka else "tie","score_delta":a["score"]-b["score"],"method":"verdict priority then score, not a human preference judgment"}
@app.get("/api/sources")
def sources():return {"sources":[{"id":k,"title":v[0],"url":v[1]} for k,v in SOURCES.items()]}
app.mount("/",StaticFiles(directory=Path(__file__).resolve().parents[1]/"web",html=True),name="web")
