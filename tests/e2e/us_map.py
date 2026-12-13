import json
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
titles = json.loads(Path('application/frontend/us.ts').read_text(encoding='utf-8-sig').split(' = ',1)[1])['roles']
assert len(titles)==34
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel='chrome',headless=True)
    page=browser.new_page(viewport={'width':375,'height':800})
    page.goto('http://127.0.0.1:8772/#role/test-us')
    page.wait_for_selector('article')
    page.evaluate("window.channel=new BroadcastChannel('test-us')")
    charts=set()
    for title in titles:
        page.evaluate("""title=>window.channel.postMessage({country:'US',r:{title,roadmap:[],supported:[],matched:[],missing:[],sources:[],counts:{},current:{skill:0}}})""",title)
        chart=page.locator('.us-series .history').first
        expect(chart.locator('h3')).to_contain_text(title+' ·')
        bars=chart.locator('div')
        assert bars.count()==len(titles[title]['history'])
        assert bars.first.inner_text().startswith(min(titles[title]['history'])) and bars.last.inner_text().startswith('2025')
        values=bars.locator('b').all_inner_texts()
        assert all(v.startswith('$') and int(v[1:].replace(',',''))>0 for v in values)
        charts.add(tuple(values))
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),title
    assert len(charts)==34
    print(len(charts),'distinct role charts passed')
    page.goto('http://127.0.0.1:8772/')
    page.reload()
    panel=page.locator('.atlas')
    expect(panel).to_be_visible()
    assert not page.locator('.empty').count()
    assert panel.locator('path').count()>160
    panel.locator('select').select_option('USA')
    expect(panel.locator('h3')).to_contain_text('United States')
    panel.get_by_text('Employment',exact=True).click()
    panel.locator('.yearbar').first.click()
    expect(panel.locator('h3')).to_contain_text('2019')
    panel.get_by_label('Zoom in').click()
    panel.locator('path').filter(has_text='Brazil ·').first.dispatch_event('click')
    expect(panel.locator('h3')).to_contain_text('Brazil')
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    print('Map interactions passed')
    browser.close()
