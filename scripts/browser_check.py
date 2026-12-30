import os
from playwright.sync_api import sync_playwright
from pathlib import Path
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.getenv('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'])
    for width in [390,1350]:
        tab=b.new_page(viewport={'width':width,'height':880})
        tab.goto(Path('reports/KarnQuantAI.html').resolve().as_uri())
        assert '28.95' in tab.locator('#cards').inner_text()
        tab.select_option('#pick','LightGBM')
        assert 'No trades' in tab.locator('#hint').inner_text()
        assert tab.evaluate('document.body.scrollWidth<=innerWidth')
        print(width,'layout and switch passed')
    b.close()
