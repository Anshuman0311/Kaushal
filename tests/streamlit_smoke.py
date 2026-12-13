from playwright.sync_api import sync_playwright,expect
import sys
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome')
 p=b.new_page(viewport=dict(width=1440,height=1000))
 p.set_default_timeout(8000)
 p.goto('http://127.0.0.1:'+sys.argv[1])
 f=p.frame_locator('iframe').first
 expect(f.locator('.atlas')).to_be_visible()
 f.locator('.atlas').screenshot(path='documents/figures/map.png')
 f.locator('textarea').first.fill('Python, SQL, Statistics, Excel')
 f.locator('textarea').nth(1).fill('Used SQL and Excel for sales forecasting')
 f.locator('.landing').screenshot(path='documents/figures/profile.png')
 f.get_by_text('Explore careers',exact=False).first.click()
 expect(f.locator('.reportlink')).to_have_count(5)
 with p.expect_popup() as popup:
  f.locator('.reportlink').nth(1).click()
 t=popup.value
 expect(t.locator('.history')).to_have_count(6)
 t.locator('.scorebox').screenshot(path='documents/figures/score.png')
 f.get_by_text('Clear profile').click()
 expect(t.locator('.report')).to_have_count(0)
 f.get_by_text('Research',exact=True).click()
 expect(f.get_by_text('What the data shows')).to_be_visible()
 p.get_by_role('tab',name='Skill statistics').click()
 expect(p.get_by_text('Hidden skill recovery')).to_be_visible()
 assert not p.locator('[data-testid=stException]').count()
 print('Streamlit smoke passed')
