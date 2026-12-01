"""Checks for the statically generated documentation site."""
import json
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1] / 'docs'


class Page(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.ids = []
        self.references = []
        self.feed(source)
        self.close()

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if data.get('id'):
            self.ids.append(data['id'])
        for attr in ('href', 'src'):
            if attr in data:
                self.references.append(data[attr])


class DocumentationSiteTests(unittest.TestCase):
    def test_internal_links_and_anchors_resolve(self):
        files = [ROOT / 'index.html', *sorted((ROOT / 'guide').glob('*.html'))]
        self.assertGreater(len(files), 1)
        pages = {p.resolve(): Page(p.read_text(encoding='utf-8')) for p in files}
        for path, page in pages.items():
            self.assertEqual(len(page.ids), len(set(page.ids)), str(path))
            for reference in page.references:
                parsed = urlsplit(reference)
                if parsed.scheme or parsed.netloc:
                    continue
                target = (path.parent / unquote(parsed.path)).resolve() if parsed.path else path
                with self.subTest(page=path.name, reference=reference):
                    self.assertTrue(target.exists(), f'Missing {reference}')
                    if parsed.fragment and target in pages:
                        self.assertIn(parsed.fragment, pages[target].ids)

    def test_search_index_points_to_generated_pages(self):
        index = json.loads((ROOT / 'search-index.json').read_text(encoding='utf-8'))
        self.assertGreater(len(index), 1)
        for item in index:
            with self.subTest(title=item['title']):
                self.assertTrue((ROOT / item['url']).is_file())
                self.assertTrue(item['text'])


if __name__ == '__main__':
    unittest.main()
