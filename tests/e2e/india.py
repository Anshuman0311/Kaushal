import json
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
titles = json.loads(Path('application/frontend/indiaTitles.ts').read_text(encoding='utf-8-sig').split(' = ',1)[1])
assert len(titles)==34
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel='chrome',headless=True)
    page=browser.new_page(viewport={'width':375,'height':800})
    page.goto('http://127.0.0.1:8772/#role/test-india')
    page.wait_for_selector('article')
    page.evaluate("window.channel=new BroadcastChannel('test-india')")
    charts=set()
    for title in titles:
        page.evaluate("""title=>window.channel.postMessage({country:'India',r:{title,roadmap:[],supported:[],matched:[],missing:[],sources:[],counts:{},current:{skill:0}}})""",title)
        chart=page.locator('.india-series .history').first
        expect(chart.locator('h3')).to_contain_text(title+' ·')
        bars=chart.locator('div')
        assert bars.count()==9
        assert bars.first.inner_text().startswith('2017') and bars.last.inner_text().startswith('2025')
        values=bars.locator('b').all_inner_texts()
        assert all(v.startswith('₹') and int(v[1:].replace(',',''))>0 for v in values)
        charts.add(tuple(values))
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),title
    assert len(charts)==34
    print(len(charts),'distinct role charts passed')
    browser.close()
