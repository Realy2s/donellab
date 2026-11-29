import math
import unittest

import cozum


class TestIkiDegiskenliFonksiyonlar(unittest.TestCase):
    def test_paraboloid(self):
        s = cozum.hesapla_2b("x^2+y^2", -3, 3, -3, 3, 61)
        self.assertEqual(str(s["fx"]), "2*x")
        self.assertEqual(str(s["fy"]), "2*y")
        self.assertAlmostEqual(s["integral_isaretli"], 216.0, places=7)

    def test_duzlem_yuzey_alani(self):
        s = cozum.hesapla_2b("x+y", -1, 1, -1, 1, 51)
        self.assertAlmostEqual(s["integral_isaretli"], 0.0, places=8)
        self.assertAlmostEqual(s["yuzey_alani"], 4 * math.sqrt(3), places=7)

    def test_prefix_and_trigonometry(self):
        s = cozum.hesapla_2b("f(x,y)=sin(x)+cos(y)", -2, 2, -2, 2, 30)
        self.assertEqual(s["n_nokta"] % 2, 1)

    def test_stl(self):
        s = cozum.hesapla_2b("x+y", -1, 1, -1, 1, 25)
        triangles = cozum.yuzey_stl_ucgenleri_2b(s, 5)
        stl = cozum.stl_bayt(triangles)
        self.assertGreater(len(triangles), 0)
        self.assertEqual(len(stl), 84 + 50 * len(triangles))

    def test_unsafe_names_rejected(self):
        for expression in (
            "__import__('os').system('echo hacked')",
            "open('x')",
            "x.__class__",
            "x+y+z",
        ):
            with self.subTest(expression=expression):
                with self.assertRaises(ValueError):
                    cozum.ifade_oku_2b(expression)


if __name__ == "__main__":
    unittest.main()
