import unittest
import numpy as np
import pandas as pd
from streamlit.testing.v1 import AppTest
from risk import sample, portfolio, forecasts, simulate, stress


class RiskTests(unittest.TestCase):
    def setUp(self):
        self.p = sample()
        self.r = portfolio(self.p, [0.25] * 4)

    def test_sample(self):
        b, last = forecasts(self.r, 60, 0.95)
        self.assertEqual(len(b), 323)
        self.assertEqual((b.Loss > b.Historical).sum(), 25)
        self.assertEqual((b.Loss > b.Gaussian).sum(), 26)
        self.assertGreaterEqual(last["Historical ES"], last.Historical)

    def test_no_lookahead(self):
        b, _ = forecasts(self.r, 60, 0.95)
        self.r.iloc[60:] = -0.8
        alt, _ = forecasts(self.r, 60, 0.95)
        np.testing.assert_allclose(b.iloc[0, 1:], alt.iloc[0, 1:])

    def test_tail(self):
        _, last = forecasts(pd.Series([0, -0.01, -0.02, -0.03, -0.04]), 4, 0.75)
        self.assertAlmostEqual(last.Historical, 0.0325)
        self.assertAlmostEqual(last["Historical ES"], 0.04)

    def test_weights(self):
        with self.assertRaises(ValueError):
            portfolio(self.p, [-1, 1, 1, 0])

    def test_replay(self):
        self.assertAlmostEqual(stress(self.r).iloc[0], -0.432032, 5)

    def test_flat_paths(self):
        np.testing.assert_allclose(
            simulate(pd.Series([0.0, 0.0]), 12, 5), np.ones((5, 12))
        )

    def test_ui(self):
        app = AppTest.from_file("app.py").run(timeout=25)
        self.assertFalse(app.exception)
        self.assertEqual(app.metric[0].value, "7.74%")
