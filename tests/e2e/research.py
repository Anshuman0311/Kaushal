"""Exercise the study on a running local app, including the offline downloads."""
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright
from hashlib import sha256

def checksum(path):
    return sha256(Path(path).read_bytes()).digest()

with sync_playwright() as pw:
    browser=pw.chromium.launch(channel='chrome',headless=True)
    page=browser.new_page(viewport={'width':1320,'height':960})
    page.set_default_timeout(4000)
    errors=[]
    page.on('pageerror',lambda exc: errors.append(str(exc)))
    page.goto('http://127.0.0.1:'+ (sys.argv[1] if len(sys.argv)>1 else '8772'))
    def click(text):
        page.get_by_role('button',name=text,exact=True).click()
    def check(text):
        assert text in page.locator('.study').inner_text(),text
    click('Research')
    page.get_by_text('What the data shows').wait_for()
    for button,file in [('↓ Report PDF','career_discovery_analysis.pdf'),('↓ CSV tables','aggregate_tables.zip')]:
        with page.expect_download() as event:
            click(button)
        assert checksum(event.value.path())==checksum(Path('output/pdf')/file)
    for width in (1320,375):
        page.set_viewport_size({'width':width,'height':960})
        for key,expected in [('Combined','123,481'),('Overview','2,476'),('Skills & gaps','42.9%'),('Job markets','48.6%'),('Pay ranges','139,500'),('Model results','76.4%'),('Scoring impact','60.3%')]:
            click(key)
            check(expected)
            if key=='Combined':
                if width==1320:page.screenshot(path='reports/combined_desktop.png')
                else:page.screenshot(path='reports/combined_mobile.png')
                check('148,333')
                check('121,005')
                page.get_by_label('Highlight skill',exact=True).select_option('SQL')
                page.get_by_label('Pair includes',exact=True).select_option('Python')
                page.get_by_label('Sort pairs',exact=True).select_option('Lift')
                page.get_by_label('Combined clusters',exact=True).select_option('24')
                assert page.locator('.scrollTable').last.locator('tbody tr').count()==24
            if key=='Overview':
                if width==1320:page.screenshot(path='reports/research_overview.png')
                page.get_by_label('Sample',exact=True).select_option('Postings')
                check('10,613')
            if key=='Skills & gaps':
                click('Show all categories')
                page.get_by_label('Rank by skill').select_option('Python')
                page.get_by_label('Includes',exact=True).select_option('SQL')
                page.get_by_label('Order by').select_option('Lift')
                check('8.75×')
                page.get_by_label('Find a skill').fill('patient care')
                check('+6.9 pp')
            if key=='Job markets':
                click('2024-04-19 · 4520 postings')
                check('4,520 postings')
                page.get_by_label('Market',exact=True).select_option('US')
                click('Show all roles')
                check('756 · 30.2%')
            if key=='Pay ranges':
                page.get_by_label('Pay period').select_option('Hourly')
                check('$26.00')
            if key=='Model results':
                page.get_by_label('Split',exact=True).select_option('Development')
                check('255 undated')
                page.get_by_label('Explore clusters').select_option('24')
                assert page.locator('.scrollTable').last.locator('tbody tr').count()==24
            if key=='Scoring impact':
                page.get_by_label('Inspect a synthetic profile').select_option(index=4)
                check('Accountant')
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(key,width)
            print(key,width,flush=True)
    click('Career explorer')
    page.get_by_text('Your profile',exact=True).wait_for()
    assert not errors,errors
    browser.close()


