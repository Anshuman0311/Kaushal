from playwright.sync_api import sync_playwright, expect

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel='chrome', headless=True)
    page = browser.new_page()
    page.context.set_default_timeout(5000)
    page.goto('http://127.0.0.1:8772/')
    page.locator('textarea').first.fill('Python, SQL, Statistics, Excel')
    page.locator('textarea').nth(1).fill('Used SQL and Excel for sales forecasting')
    page.get_by_text('Explore careers', exact=False).first.click()
    links = page.locator('.reportlink')
    expect(links).to_have_count(5)
    for i in range(5):
        title = page.locator('.recommendation h2').nth(i).inner_text()
        with page.expect_popup() as popup:
            links.nth(i).click()
        tab = popup.value
        expect(tab.locator('.report h1').first).to_have_text(title)
        expect(tab.locator('.history')).to_have_count(6)
        tab.set_viewport_size(dict(width=375,height=820))
        assert tab.evaluate('document.documentElement.scrollWidth<=innerWidth')
        print(title, tab.locator('.scorebox h1').inner_text())
        tab.close()
    skill = page.locator('.skilllinks button').first
    with page.expect_popup() as popup:
        skill.click()
    tab = popup.value
    expect(tab.locator('.gapitem b').first).to_have_text(skill.inner_text().split(' ↗')[0])
    page.get_by_text('Clear profile').click()
    expect(tab.get_by_text('Waiting for an active profile',exact=False)).to_be_visible()
    for market, currency, absent in [('India','₹','.us-series'),('US','$','.india-series')]:
        page.locator('textarea').first.fill('Python, SQL, Statistics, Excel')
        page.locator('textarea').nth(1).fill('Used SQL and Excel for sales forecasting')
        page.locator('select').first.select_option(market)
        page.get_by_text('Explore careers', exact=False).first.click()
        with page.expect_popup() as popup:
            links.first.click()
        tab = popup.value
        expect(tab.locator('.history')).to_have_count(6)
        expect(tab.locator('.history').first).to_contain_text(currency)
        expect(tab.locator(absent)).to_have_count(0)
        expect(tab.get_by_text(market+' job market',exact=True)).to_be_visible()
        print(market,'passed')
        tab.close()
        page.get_by_text('Clear profile').click()
    browser.close()

