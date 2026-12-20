"""Render FrameLab's 1200 x 630 Open Graph card in English and Simplified Chinese.

  python3 src/framelab/render_og.py
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SITE = HERE.parent.parent
HOST = 'site.local'
HTML_LANG = {'en': 'en', 'zh': 'zh-Hans'}


def main(langs):
    from playwright.sync_api import sync_playwright

    def serve(route, _request):
        rel = route.request.url.split(HOST, 1)[1].split('?')[0].lstrip('/')
        target = (SITE / rel).resolve()
        if target.is_relative_to(SITE) and target.is_file():
            return route.fulfill(path=str(target))
        route.fulfill(status=404, body='')

    with sync_playwright() as p:
        browser = p.chromium.launch()
        for lang in langs:
            text = json.loads((HERE / 'i18n' / f'{lang}.json').read_text())
            payload = {
                'lang': HTML_LANG[lang],
                'tagline': text['tagline'],
                'h1': text['og_headline'],
                'free': text['og_free'],
            }
            page = browser.new_page(viewport={'width': 1200, 'height': 630}, device_scale_factor=1)
            page.route(f'http://{HOST}/**', serve)
            page.add_init_script(f'window.OG = {json.dumps(payload, ensure_ascii=False)};')
            page.goto(f'http://{HOST}/src/framelab/og.html')
            page.wait_for_selector('body[data-ready="1"]', timeout=15000)
            target = SITE / 'assets/img/framelab' / ('' if lang == 'en' else lang) / 'og.png'
            target.parent.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(target))
            page.close()
            print(target.relative_to(SITE), target.stat().st_size // 1024, 'KB')
        browser.close()


if __name__ == '__main__':
    main(sys.argv[1:] or ['en', 'zh'])
