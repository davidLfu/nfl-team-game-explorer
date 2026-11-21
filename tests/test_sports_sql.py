import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"projects"))
"""Verify SQL outputs independently and exercise real database constraints."""
import json
import sqlite3
import sys
import tempfile
import unittest
from collections import defaultdict
from contextlib import closing
from pathlib import Path
PROJECTS = Path(__file__).resolve().parents[1] / 'projects'
sys.path.insert(0, str(PROJECTS))
from common import read_csv
from run_all import load
from warehouse import build

class SQLTests(unittest.TestCase):

    def test_nfl_sql_cohort_counts_match_raw_results(self):
        module = load('nfl')
        expected = defaultdict(lambda: [0, 0, 0])
        for row in read_csv(PROJECTS / 'nfl/data/games.csv'):
            if module.validate(row) is not None:
                continue
            advantage = int(row['home_rest']) - int(row['away_rest'])
            group = 'more_rest' if advantage > 0 else 'less_rest' if advantage < 0 else 'equal_rest'
            expected[group][0] += 1
            expected[group][1] += int(row['home_score']) > int(row['away_score'])
            expected[group][2] += row['home_score'] == row['away_score']
        with tempfile.TemporaryDirectory() as folder:
            module.run(output=folder)
            for row in read_csv(Path(folder) / 'rest_cohorts.csv'):
                self.assertEqual([int(row[k]) for k in ('games', 'home_wins', 'ties')], expected[row['home_rest_cohort']])
            with closing(sqlite3.connect(Path(folder) / 'warehouse.sqlite')) as conn:
                self.assertEqual(conn.execute('SELECT COUNT(*) FROM team_games').fetchone()[0], 544)
                self.assertEqual(conn.execute('SELECT COUNT(*) FROM dim_teams').fetchone()[0], 32)

    def test_each_database_enforces_duplicate_and_domain_constraints(self):
        cases = {'nfl': ('INSERT INTO fact_games SELECT * FROM fact_games LIMIT 1', "UPDATE fact_games SET home_team = 'NONPARTICIPANT'", 'UPDATE fact_games SET home_score = -1')}
        for name, statements in cases.items():
            with self.subTest(project=name), tempfile.TemporaryDirectory() as folder:
                load(name).run(output=folder)
                with closing(sqlite3.connect(Path(folder) / 'warehouse.sqlite')) as conn:
                    conn.execute('PRAGMA foreign_keys = ON')
                    self.assertEqual(conn.execute('PRAGMA foreign_key_check').fetchall(), [])
                    for sql in statements:
                        with self.assertRaises(sqlite3.IntegrityError):
                            conn.execute(sql)
                        conn.rollback()
if __name__ == '__main__':
    unittest.main()
