import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"projects"))
"""Behavior tests for the three Python and SQL sports data projects."""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
PROJECTS = Path(__file__).resolve().parents[1] / 'projects'
sys.path.insert(0, str(PROJECTS))
from common import clean, read_csv, wilson
from run_all import load
nfl = load('nfl')

class SportsTests(unittest.TestCase):

    def test_nfl_has_two_team_rows_per_game_and_balanced_points(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder)
            report = nfl.run(output=output)
            self.assertEqual(report['accepted_rows'], 272)
            rows = read_csv(output / 'fact_team_games.csv')
            self.assertEqual(len(rows), 544)
            self.assertEqual(sum((int(r['points_for']) for r in rows)), sum((int(r['points_against']) for r in rows)))
            self.assertEqual(len({(r['game_id'], r['team']) for r in rows}), len(rows))
            self.assertEqual(sum((int(r['games']) for r in read_csv(output / 'rest_cohorts.csv'))), 272)
            self.assertTrue(all((sum((r['team'] == team for r in rows)) == 17 for team in {r['team'] for r in rows})))

    def test_nfl_missing_scores_are_not_zero_score_games(self):
        row = next((r for r in read_csv(PROJECTS / 'nfl/data/games.csv') if nfl.validate(r) is None))
        self.assertIsNotNone(nfl.validate(dict(row, home_score='')))
        self.assertIsNotNone(nfl.validate(dict(row, home_rest='-1')))

    def test_key_replay_and_conflict_are_different(self):
        rows = [dict(id=1, value=2), dict(id=1, value=2), dict(id=1, value=3)]
        accepted, rejected, duplicates = clean(rows, ('id',), lambda r: None)
        self.assertEqual((len(accepted), len(rejected), duplicates), (1, 1, 1))

    def test_wilson_handles_small_samples_and_empty_cohort(self):
        self.assertEqual(wilson(0, 0), (None, None))
        low, high = wilson(0, 1)
        self.assertEqual(low, 0)
        self.assertGreater(high, 0.7)
if __name__ == '__main__':
    unittest.main()
