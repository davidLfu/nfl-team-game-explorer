import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"projects"))
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from run_all import load

class FocusTests(unittest.TestCase):

    def test_nfl_runtime_checks_detect_corrupted_transformation(self):
        module = load('nfl')
        game = dict(game_id='g', home_team='A', away_team='B', home_score='7', away_score='3', home_rest='7', away_rest='6')
        rows = [dict(game_id='g', team='A', opponent='B', points_for=7, points_against=3, is_home=1, rest_advantage_days=1), dict(game_id='g', team='B', opponent='A', points_for=3, points_against=7, is_home=0, rest_advantage_days=-1)]
        self.assertTrue(all(module.check_transformations([game], rows).values()))
        rows[0]['rest_advantage_days'] = 99
        with self.assertRaisesRegex(ValueError, 'consistency checks failed'):
            module.check_transformations([game], rows)
if __name__ == '__main__':
    unittest.main()
