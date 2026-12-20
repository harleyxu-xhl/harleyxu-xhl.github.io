"""Render FrameLab's website phone screens in English and Simplified Chinese.

Reuses the shared Play Store screenshot template (~/projects/framelab/play-store/screenshots/template.html)
so the web screens always match FrameLab's real tokens, Phosphor icons and localized Android strings.
Crops the bare .screen box without the phone bezel and saves 720 px wide WebPs under assets/img/framelab/.

  python3 src/framelab/render_screens.py          # both languages
  python3 src/framelab/render_screens.py zh       # only this one
"""
import io
import json
import sys
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent.parent
MANAGE = Path.home() / 'projects/manage_apps'
sys.path.insert(0, str(MANAGE / 'tools'))

import common  # noqa: E402
import screenshots as ss  # noqa: E402

SLIDES = ('home', 'hud', 'history')
LANG_MAP = {'en': 'en-US', 'zh': 'zh-CN'}
TARGET_W = 720


def main(langs):
    from PIL import Image
    from playwright.sync_api import sync_playwright

    app = common.app('framelab')
    cfg = ss.config(app)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for web_lang in langs:
            play_lang = LANG_MAP[web_lang]
            copy = json.loads((cfg['dir'] / 'copy' / f'{play_lang}.json').read_text())
            strings, _ = ss.android_strings(cfg['res'], play_lang)
            found, _ = ss.captures(cfg, play_lang)
            base = {
                'lang': play_lang,
                'locale': play_lang,
                'copy': copy,
                'strings': strings,
                'appName': strings.get('app_name', app['name']),
                'appIcon': ss.data_uri(cfg['icon']),
                'captures': found,
                **ss.app_data(cfg, play_lang),
            }
            out_dir = SITE / 'assets/img/framelab' / ('' if web_lang == 'en' else web_lang)
            out_dir.mkdir(parents=True, exist_ok=True)
            for slide in SLIDES:
                errors, missing = [], []
                page = browser.new_page(viewport={'width': 1080, 'height': 1920}, device_scale_factor=2)
                page.route('**/*', ss.serve(cfg, missing))
                page.add_init_script(
                    f'window.DATA = {json.dumps({**base, "slide": slide, "size": [1080, 1920]}, ensure_ascii=False)};'
                )
                page.on('pageerror', lambda e: errors.append(str(e)))
                page.goto(f'http://{ss.HOST}/template.html')
                page.wait_for_selector('body[data-ready="1"]', timeout=15000)
                page.add_style_tag(content='.screen { border-radius: 0 !important; } .phone { padding: 0 !important; border-radius: 0 !important; box-shadow: none !important; }')
                box = page.locator('.screen').bounding_box()
                if errors or missing:
                    sys.exit(f'{web_lang} {slide}: {errors} {missing}')
                png = page.screenshot(clip=box)
                page.close()
                img = Image.open(io.BytesIO(png)).convert('RGB')
                target_h = round(TARGET_W * img.height / img.width)
                img = img.resize((TARGET_W, target_h), Image.Resampling.LANCZOS)
                dest = out_dir / f'{slide}.webp'
                img.save(dest, 'WEBP', quality=86, method=6)
                print(dest.relative_to(SITE), img.size, dest.stat().st_size // 1024, 'KB')
        browser.close()


if __name__ == '__main__':
    main(sys.argv[1:] or ['en', 'zh'])
