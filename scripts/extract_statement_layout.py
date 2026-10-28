"""Reads the question labels out of the Mother's and Father's Foundation Statement pages (after their own script has
built every part) into backend/foundation_statement_layout.json, which the "Download" PDF uses.
Run again whenever either statement page changes:  python scripts/extract_statement_layout.py
"""
import asyncio
import json
import pathlib

from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAGES = ROOT / "frontend" / "public" / "foundation"
OUT = ROOT / "backend" / "foundation_statement_layout.json"

WALK = r"""() => {
  const form = document.getElementById('foundationForm');
  let cur = { title: 'About You and Your Children', fields: [] };
  const out = [cur];
  const radios = {};
  const text = (el) => (el ? el.textContent.replace(/\s+/g, ' ').trim() : '');
  form.querySelectorAll('h2.section-title, h3.subhead, h3.area-title, input, textarea').forEach((el) => {
    if (el.matches('h2.section-title')) { cur = { title: text(el), fields: [] }; out.push(cur); return; }
    if (el.matches('h3')) { cur.fields.push({ sub: text(el) }); return; }
    const name = el.name;
    if (!name || el.type === 'hidden' || name === 'confirm_sign' || name === 'sig_typed') return;
    if (el.type === 'checkbox') {
      const label = el.closest('label');
      cur.fields.push({ name, type: 'check', label: text(label && label.querySelector('span')) || name });
      return;
    }
    if (el.type === 'radio') {
      const opt = text(el.closest('label')) || el.value;
      if (radios[name]) { radios[name].options[el.value] = opt; return; }
      const fs = el.closest('fieldset');
      const f = { name, type: 'radio', label: text(fs && fs.querySelector('legend')) || name, options: { [el.value]: opt } };
      radios[name] = f;
      cur.fields.push(f);
      return;
    }
    let label = el.id ? text(form.querySelector('label[for="' + el.id + '"]')) : '';
    if (!label) label = el.getAttribute('aria-label') || el.placeholder || name;
    const row = el.closest('.inline-row');
    const spans = row ? row.querySelectorAll(':scope > span') : [];
    const unit = spans.length ? text(spans[spans.length - 1]) : '';
    cur.fields.push({ name, type: el.tagName === 'TEXTAREA' ? 'long' : 'text', label, unit });
  });
  return out.filter((s) => s.fields.some((f) => f.name));
}"""


async def main():
    layout = {}
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path="/pw-browsers/chromium_headless_shell-1208/chrome-linux/headless_shell")
        page = await browser.new_page()
        for role in ("mother", "father"):
            await page.goto((PAGES / f"{role}-foundation-statement.html").as_uri())
            layout[role] = await page.evaluate(WALK)
        await browser.close()
    OUT.write_text(json.dumps(layout, indent=1, ensure_ascii=False))
    print({r: sum(len(s["fields"]) for s in v) for r, v in layout.items()}, "->", OUT)


asyncio.run(main())
