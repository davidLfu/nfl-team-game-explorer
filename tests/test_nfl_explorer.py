import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"projects"))
from run_all import load
from common import read_csv


class NFLExplorerTests(unittest.TestCase):
    def test_two_real_seasons_and_team_game_breakdowns(self):
        module=load("nfl")
        from explore import explore
        for season,filename in ((2024,"games.csv"),(2023,"games_2023.csv")):
            with self.subTest(season=season),tempfile.TemporaryDirectory() as folder:
                result=module.run(ROOT/"projects/nfl/data"/filename,folder,season)
                self.assertEqual(result["accepted_rows"],272)
                database=Path(folder)/"warehouse.sqlite"
                sf=explore(database,team="SF")[0]
                self.assertEqual(sf["games"],17)
                games=explore(database,"games",team="SF")
                self.assertIsNone(games[0]["computed_rest_days"])
                self.assertEqual(len(explore(database,"games",game=games[0]["game_id"])),2)
                self.assertEqual(explore(database,team="' OR 1=1 --"),[])

    def test_postseason_scope_and_no_data_preserve_warehouse(self):
        module=load("nfl")
        with tempfile.TemporaryDirectory() as folder:
            result=module.run(output=folder,scope="POST")
            self.assertEqual(result["accepted_rows"],13)
            path=Path(folder)/"warehouse.sqlite"
            before=path.read_bytes()
            with self.assertRaisesRegex(ValueError,"No completed games"):
                module.run(output=folder,season=2000)
            self.assertEqual(path.read_bytes(),before)


if __name__=="__main__":
    unittest.main()
