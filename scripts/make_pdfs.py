"""Print the clinic PDFs from their web pages (make pdfs). Needs the test browser."""

import argparse
import html
from pathlib import Path

from playwright.sync_api import sync_playwright

from assistant import config

# Fills the contents page from the real headings, so the two can never differ.
FILL_CONTENTS = """() => {
  const nav = document.querySelector('nav');
  if (!nav) return;
  for (const heading of document.querySelectorAll('h2, h3')) {
    if (nav.previousElementSibling === heading) continue;
    const line = document.createElement('p');
    line.className = heading.tagName === 'H2' ? 'chapter' : 'section';
    line.textContent = heading.textContent;
    nav.append(line);
  }
}"""
SMALL_TEXT = "font: 8pt Helvetica, Arial, sans-serif; color: #52606D; width: 100%; padding: 0 22mm"


def print_pdfs(folder: Path, only: str | None = None) -> list[Path]:
    """Prints folder/source/<id>.html to folder/<id>.pdf, or beside it if there is no source."""
    pages = folder / "source" if (folder / "source").is_dir() else folder
    sources = sorted(pages.glob(f"{only or '*'}.html"))
    made = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page()
        for source in sources:
            page.goto(source.resolve().as_uri())
            page.evaluate(FILL_CONTENTS)
            page.evaluate("() => document.fonts.ready.then(() => true)")
            title = html.escape(page.title())
            target = folder / f"{source.stem}.pdf"
            page.pdf(
                path=target,
                format="A4",
                print_background=True,
                display_header_footer=True,
                # Wider than the 18 mm where the reader looks for headers and footers.
                margin={"top": "24mm", "bottom": "24mm", "left": "22mm", "right": "22mm"},
                header_template=f'<div style="{SMALL_TEXT}">Health Farm Diagnostics: {title}</div>',
                footer_template=f'<div style="{SMALL_TEXT}">Page <span class="pageNumber"></span>'
                ' of <span class="totalPages"></span></div>',
            )
            made.append(target)
        browser.close()
    return made


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--doc", help="print only this PDF id")
    parser.add_argument("--folder", type=Path, default=config.ROOT / "documents")
    options = parser.parse_args()
    made = print_pdfs(options.folder, options.doc)
    if not made:
        raise SystemExit(f"No page called {options.doc or '*'}.html in {options.folder}")
    for path in made:
        print(f"Printed {path.name}")
