"""Optional Streamlit tests; skipped when UI dependencies are not installed."""
import importlib.util
import unittest
from pathlib import Path
HAS_STREAMLIT = importlib.util.find_spec('streamlit') is not None
APP = Path(__file__).resolve().parents[1] / 'projects/app.py'

@unittest.skipUnless(HAS_STREAMLIT, 'Install requirements-app.txt to test the UI')
class AppTests(unittest.TestCase):

    def test_nfl_team_game_and_season_switch(self):
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_file(str(APP), default_timeout=30).run()
        app.sidebar.selectbox[1].set_value('SF').run()
        self.assertFalse(app.exception)
        self.assertEqual(app.metric[0].value, '6-11-0')
        self.assertEqual(len(app.dataframe[0].value), 17)
        self.assertEqual(len(app.dataframe[1].value), 2)
        app.sidebar.selectbox[0].set_value('2023 · REG').run()
        self.assertFalse(app.exception)
        self.assertEqual(app.metric[0].value, '12-5-0')
if __name__ == '__main__':
    unittest.main()
