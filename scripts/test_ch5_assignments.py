"""조 수 변경과 주제 재배정에서 기존 글과 배정을 보존한다."""
import copy
import json
import os
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'server'))
with patch.dict(os.environ, {'CH5_ADMIN_KEY': 'local-test'}):
    import ch5_feed_server as feed


class AssignmentTest(unittest.TestCase):
    def test_resize_and_reroll(self):
        for rd in feed.ROUNDS:
            with self.subTest(rd=rd), patch.object(feed, 'DB', {
                    'phase': 'make', 'round': rd, 'teamCount': 2, 'assign': {}, 'posts': []}), \
                    patch.object(feed, 'save_and_broadcast'):
                handler = Mock()
                feed.ensure_assignment()
                original = copy.deepcopy(feed.DB['assign'][rd])
                feed.Handler.admin_settings(handler, {'teamCount': 8})
                assigned = feed.DB['assign'][rd]
                for team, a in original.items():
                    self.assertEqual(assigned[team], a)
                self.assertEqual(len({a['topicId'] for a in assigned.values()}), 8)
                self.assertEqual(sum(a['truth'] == 'real' for a in assigned.values()), 4)
                for team in range(1, 9):
                    before = copy.deepcopy(assigned)
                    feed.Handler.admin_reassign(handler, {'team': team})
                    for key, a in assigned.items():
                        if key == str(team):
                            self.assertNotEqual(a['topicId'], before[key]['topicId'])
                            self.assertEqual(a['truth'], before[key]['truth'])
                        else:
                            self.assertEqual(a, before[key])
                    self.assertEqual(len({a['topicId'] for a in assigned.values()}), 8)
                with ThreadPoolExecutor(max_workers=8) as workers:
                    list(workers.map(lambda team: feed.Handler.admin_reassign(handler, {'team': team}), range(1, 9)))
                self.assertEqual(len({a['topicId'] for a in assigned.values()}), 8)
                saved = copy.deepcopy(assigned['8'])
                feed.Handler.admin_settings(handler, {'teamCount': 3})
                feed.Handler.admin_reassign(handler, {'team': 1})
                feed.Handler.admin_settings(handler, {'teamCount': 8})
                self.assertEqual(assigned['8'], saved)
                self.assertEqual(len({a['topicId'] for a in assigned.values()}), 8)
                with self.assertRaises(ValueError):
                    feed.Handler.admin_settings(handler, {'teamCount': 9})
                self.assertEqual(feed.DB['teamCount'], 8)

    def test_old_class_above_limit(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'class.json'
            path.write_text(json.dumps({'teamCount': 12, 'posts': [{'team': 11}]}), encoding='utf-8')
            with patch.object(feed, 'DB_PATH', str(path)):
                db = feed.read_db()
                self.assertEqual(db['teamCount'], 8)
                self.assertEqual(db['posts'], [{'team': 11}])


if __name__ == '__main__':
    unittest.main()
