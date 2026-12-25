"""Checks the site before it goes live. Standard library only.
Run:  python3 tools/check.py   (exits with an error if anything is wrong)

Prices live in four places: the cart (js/main.js), the order log script
(backend/google-apps-script.gs), the page text and the comparison table.
These tests fail when one of them is changed and the others are forgotten."""
import json, pathlib, re, sys, unittest
sys.dont_write_bytecode = True
import build
ROOT = build.ROOT
PAGES = [ROOT / src.name for src in build.sources()]
read = lambda path: (ROOT / path).read_text(encoding='utf-8')
MAIN_JS = read('js/main.js')
CATALOG = {pid: (int(price), int(was)) for pid, price, was in re.findall(r"^  (\w+):\{id:.*?price:(\d+),was:(\d+)", MAIN_JS, re.M)}
def number(text):
    return int(text.replace(',', ''))
def matched(pattern, path):
    found = re.search(pattern, read(path))
    assert found, f'{pattern} not found in {path}'
    return found.group(1)

class Pages(unittest.TestCase):
    def test_built_pages_are_up_to_date(self):
        for src in build.sources():
            with self.subTest(page=src.name):
                self.assertTrue(read(src.name) == build.render(src), 'run: python3 tools/build.py')

    def test_local_links_and_files_exist(self):
        texts = {p.name: p.read_text(encoding='utf-8') for p in PAGES} | {'main.js': MAIN_JS}
        for name, text in texts.items():
            for ref in re.findall(r'(?:href|src|srcset)="((?!https?:|mailto:|data:|[#/$])[^"$]+)"', text):
                with self.subTest(file=name, ref=ref):
                    self.assertTrue((ROOT / re.split(r'[?#]', ref)[0]).is_file())
        for page in re.findall(r"\['([\w-]+\.html)'", MAIN_JS):  # menu and tab bar
            self.assertTrue((ROOT / page).is_file(), page)

    def test_sitemap_lists_every_public_page(self):
        public = {re.search(r'rel="canonical" href="([^"]+)"', p.read_text(encoding='utf-8')) for p in PAGES}
        listed = re.findall(r'<loc>(.*?)</loc>', read('sitemap.xml'))
        self.assertEqual(sorted(listed), sorted(m.group(1) for m in public if m))

    def test_images_have_alt_text_and_size(self):
        for page in PAGES:
            for tag in re.findall(r'<img[^>]*>', page.read_text(encoding='utf-8')):
                with self.subTest(page=page.name, tag=tag[:80]):
                    for attribute in ('alt=', 'width=', 'height='):
                        self.assertIn(attribute, tag)

class Prices(unittest.TestCase):
    def test_order_log_uses_the_same_prices(self):
        server = {pid: int(price) for pid, price in re.findall(r"^  (\w+):\s*\{ name: '.*?', +price: (\d+) \}", read('backend/google-apps-script.gs'), re.M)}
        self.assertEqual(len(CATALOG), 4)
        self.assertEqual(server, {pid: price for pid, (price, _) in CATALOG.items()})

    def test_every_price_in_the_text_is_real(self):
        single, bundle = CATALOG['workout'][0], CATALOG['bundle'][0]
        real = {amount for pair in CATALOG.values() for amount in pair}
        real |= {bundle - single, single + CATALOG['nutrition'][0] - bundle}  # upgrade cost, bundle saving
        for path in [*(f'pages/{p.name}' for p in PAGES), 'js/main.js']:
            text = read(path)
            amounts = re.findall(r'PKR (\d[\d,]*)', text) + re.findall(r'<s>(?:PKR )?(\d[\d,]*)</s>', text) + re.findall(r'instead of (\d[\d,]*)', text)
            for amount in amounts:
                with self.subTest(file=path, amount=amount):
                    self.assertIn(number(amount), real)

    def test_comparison_table_matches_the_catalog(self):
        row = re.search(r'<th scope="row">Price</th>(.*)</tr>', read('pages/programs.html')).group(1)
        shown = [(number(now), number(was)) for was, now in re.findall(r'<s>([\d,]+)</s> <b>PKR ([\d,]+)</b>', row)]
        self.assertEqual(shown, [CATALOG[pid] for pid in ('workout', 'nutrition', 'bundle')])

    def test_choices_match_the_order_log(self):
        for name, script_name in (('GOALS', 'GOALS'), ('TRAIN', 'TRAIN'), ('PAY', 'PAYMENTS'), ('slots', 'SLOTS')):
            with self.subTest(list=name):
                site = re.findall(r"'([^']+)'", matched(rf'const {name} = \[(.*?)\];', 'js/main.js'))
                log = re.findall(r"'([^']+)'", matched(rf'const {script_name} = \[(.*?)\];', 'backend/google-apps-script.gs'))
                self.assertEqual(site, log)

class Settings(unittest.TestCase):
    def test_whatsapp_number_is_the_same_everywhere(self):
        configured = matched(r"WHATSAPP: '(\d+)'", 'js/config.js')
        for page in PAGES:
            for number_used in re.findall(r'https://wa\.me/(\d+)', page.read_text(encoding='utf-8')):
                self.assertEqual(number_used, configured, page.name)
        for path, pattern in (('js/main.js', r'>(\+92 \d+ \d+)</a>'), ('backend/google-apps-script.gs', r"WHATSAPP_DISPLAY = '([^']+)'")):
            self.assertEqual(re.sub(r'\D', '', matched(pattern, path)), configured, path)

    def test_security_policy_matches_the_hosting_config(self):
        config = json.loads((ROOT.parent / 'vercel.json').read_text(encoding='utf-8'))
        headers = {h['key']: h['value'] for h in config['headers'][0]['headers']}
        self.assertTrue(headers['Content-Security-Policy'].startswith(build.CSP))

if __name__ == '__main__':
    unittest.main()
