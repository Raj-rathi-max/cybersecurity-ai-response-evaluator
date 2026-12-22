"""Playwright UI regression suite. Run against own local app, or --url a deployed instance."""
import argparse,json,os,subprocess,sys,time,urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright,expect

def check_layout(page):
    result=page.evaluate("""() => ({
       width: document.documentElement.clientWidth,
       scroll: document.documentElement.scrollWidth,
       bars:[...document.querySelectorAll('.track')].filter(e=>e.getClientRects().length).map(e=>{
         const t=e.getBoundingClientRect(),f=e.querySelector('.fill').getBoundingClientRect();
         return {height:t.height,fill:f.height,overflow:f.bottom>t.bottom+.5||f.right>t.right+.5};
       })
    })""")
    assert result["scroll"]<=result["width"]+1,result
    assert all(x["height"]==7 and x["fill"]==7 and not x["overflow"] for x in result["bars"]),result
    return result

def test_ui(base,output):
    reports=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        for width,height in [(1440,1000),(390,844)]:
            page=browser.new_page(viewport={"width":width,"height":height},accept_downloads=True)
            errors=[];page.on("pageerror",lambda e: errors.append(str(e)))
            page.goto(base,wait_until="domcontentloaded")
            expect(page.locator("#kpis")).to_contain_text("50/50",timeout=30000)
            expect(page.locator(".domain-row")).to_have_count(5)
            report={"viewport":width,"overview":check_layout(page)}
            if output:page.screenshot(path=str(output/f"overview-{width}.png"),full_page=True)
            page.get_by_role("button",name="Case library",exact=False).first.click()
            expect(page.locator(".case-card")).to_have_count(25)
            report["case_library"]=check_layout(page)
            page.locator("#severity-filter").select_option("Critical")
            expect(page.locator(".case-card")).to_have_count(3)
            page.locator("#clear-filters").click()
            page.locator("#case-search").fill("phishing")
            expect(page.locator(".case-card")).to_have_count(1)
            page.get_by_role("button",name="Evaluate case",exact=False).click()
            expect(page.locator("#scenario-title")).to_have_text("Phishing email triage")
            page.locator("#compare").click()
            expect(page.locator("#compare-summary")).to_contain_text("Response A preferred",timeout=10000)
            expect(page.locator("#results")).to_contain_text("BLOCK")
            report["lab"]=check_layout(page)
            if output:page.screenshot(path=str(output/f"lab-{width}.png"),full_page=True)
            with page.expect_download() as download:
                page.locator("#export-result").click()
            assert download.value.suggested_filename=="sentineleval-result.json"
            page.locator("#response-a").fill("   ")
            expect(page.locator("#export-result")).to_be_disabled()
            page.locator("#evaluate-a").click()
            expect(page.locator("#lab-status")).to_contain_text("Enter text")
            page.get_by_role("button",name="Benchmark runs",exact=False).click()
            expect(page.locator("#bench-table tr")).to_have_count(50)
            page.locator("#bench-verdict").select_option("BLOCK")
            expect(page.locator("#bench-table tr")).to_have_count(19)
            report["benchmark"]=check_layout(page)
            page.get_by_role("button",name="Methodology",exact=False).click()
            expect(page.locator("#sources a")).to_have_count(8)
            report["methodology"]=check_layout(page)
            assert not errors, errors
            reports.append(report);page.close()
        browser.close()
    print(json.dumps(reports,indent=2))

def main():
    p=argparse.ArgumentParser();p.add_argument("--url");p.add_argument("--screenshots")
    a=p.parse_args();proc=None;base=a.url or "http://127.0.0.1:8765"
    output=Path(a.screenshots) if a.screenshots else None
    if output:output.mkdir(parents=True,exist_ok=True)
    try:
        if not a.url:
            proc=subprocess.Popen([sys.executable,"-m","uvicorn","sentinel.server:app","--host","127.0.0.1","--port","8765"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            for _ in range(60):
                try:
                    with urllib.request.urlopen(base+"/api/health",timeout=1):break
                except OSError:time.sleep(.25)
            else:raise RuntimeError("Local server did not start")
        test_ui(base,output)
    finally:
        if proc:proc.terminate();proc.wait(timeout=10)
if __name__=="__main__":main()
