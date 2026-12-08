"""우리 조 게시물이 이미 있어도 라운드 예시 화면에는 운영실 예시 세 편만 보인다."""
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'server'))
with patch.dict(os.environ, {'CH5_ADMIN_KEY': 'local-test'}):
    import ch5_feed_server as feed


class ExampleFeedTest(unittest.TestCase):
    def test_read_round_with_existing_student_posts(self):
        with tempfile.TemporaryDirectory() as temp, \
             patch.object(feed, 'UPLOAD_DIR', temp), \
             patch.object(feed, 'DB_PATH', os.path.join(temp, 'class.json')), \
             patch.object(feed, 'DB', {}), \
             patch.object(feed.Handler, 'log_message', lambda *args: None):
            feed.DB.update(feed.fresh_db())
            feed.DB['accounts'] = {'1': {'name': '수업 신문', 'handle': 'class_news'}}
            for fmt in feed.ROUNDS:
                for team in (1, 2):
                    feed.DB['posts'].append(dict(id=f'{fmt}-team-{team}', format=fmt, seed=False,
                        status='approved', team=team, title=f'{team}조가 만든 글', body='우리 조의 게시물',
                        author={'name': '우리 조'}, secret={'truth': 'real'}))
            server = feed.ThreadingHTTPServer(('127.0.0.1', 0), feed.Handler)
            server.daemon_threads = True
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                with sync_playwright() as pw:
                    with pw.chromium.launch(channel='chromium', args=['--use-gl=angle', '--use-angle=d3d11', '--ignore-gpu-blocklist']) as browser:
                        page = browser.new_page()
                        for fmt in feed.ROUNDS:
                            with self.subTest(fmt=fmt):
                                with feed.lock:
                                    feed.DB.update(round=fmt, phase='read')
                                    feed.save_and_broadcast()
                                page.goto(f'http://127.0.0.1:{server.server_port}/chapter05/feed.html?team=1')
                                page.wait_for_function('f => S.data?.round === f', arg=fmt)
                                if page.locator('#tut').is_visible():
                                    page.locator('#tut [data-tut=done]').first.click()
                                if page.locator('#rounds').is_visible():
                                    page.locator(f'[data-round="{fmt}"]').click()
                                cards = page.locator('#feed [data-open]')
                                expected = {p['id'] for p in feed.DB['posts'] if p.get('seed') and p['format'] == fmt}
                                expect(cards).to_have_count(3)
                                self.assertEqual(set(cards.evaluate_all('(els) => els.map(e => e.dataset.open)')), expected)
                                if fmt == 'news':
                                    page.set_viewport_size({'width': 390, 'height': 844})
                                    cards.nth(1).click()
                                    page.get_by_role('button', name='이전 게시물').click()
                                    expect(page.locator('#pmCount')).to_have_text('1 / 3')
                                    page.get_by_role('button', name='다음 게시물').click()
                                    expect(page.locator('#pmCount')).to_have_text('2 / 3')
                                    page.go_back()
                                    expect(page.locator('#pm')).to_be_hidden()
                                    expect(cards.nth(1)).to_be_visible()
                                    page.set_viewport_size({'width': 1280, 'height': 720})
                                expect(page.locator('#filters .cnt')).to_have_text('3개')
                                page.locator('#filters [data-filter=mine]').click()
                                expect(cards).to_have_count(1)
                                expect(cards).to_have_attribute('data-open', f'{fmt}-team-1')
                                page.locator('#filters [data-filter=seed]').click()
                                expect(cards).to_have_count(3)
            finally:
                server.shutdown()
                server.server_close()
                thread.join()


if __name__ == '__main__':
    unittest.main()
