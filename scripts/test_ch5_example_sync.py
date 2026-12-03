"""기존 수업에 새 해설이 적용되고 조별 기록이 유지되는지 확인한다."""
import copy
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'server'))
with patch.dict(os.environ, {'CH5_ADMIN_KEY': 'local-test'}):
    import ch5_feed_server as feed


class ExampleSyncTest(unittest.TestCase):
    def test_existing_class_updates_without_losing_judgments(self):
        with tempfile.TemporaryDirectory() as temporary, patch.object(feed, 'UPLOAD_DIR', temporary):
            db = feed.fresh_db()
            lion = next(p for p in db['posts'] if p['seedKey'] == 'n-lion-escape')
            expected = copy.deepcopy(lion)
            lion['answer']['explain'] = '이전 해설'
            lion['secret']['clue'] = '이전 근거'
            lion['comments'][0]['text'] = '이전 댓글'
            judgment = feed.judgment_key(lion['id'], 1)
            db['judgments'][judgment] = {'verdict': 'fake'}
            student = {'id': 'student', 'seed': False, 'status': 'approved', 'title': '학생이 쓴 글'}
            db['posts'].append(student.copy())
            old_ids = [p['id'] for p in db['posts']]

            self.assertTrue(feed.sync_examples(db))
            self.assertEqual(lion, expected)
            self.assertEqual([p['id'] for p in db['posts']], old_ids)
            self.assertEqual(db['judgments'][judgment], {'verdict': 'fake'})
            self.assertIn(student, db['posts'])
            state = json.dumps(db, sort_keys=True)
            photos = set(Path(temporary).iterdir())
            self.assertFalse(feed.sync_examples(db))
            self.assertEqual(json.dumps(db, sort_keys=True), state)
            self.assertEqual(set(Path(temporary).iterdir()), photos)


if __name__ == '__main__':
    unittest.main()
