import math
import unittest
import numpy as np
import sympy as sp
import cozum
import gemini_servisi


class TestSingleVariableFunctions(unittest.TestCase):
    def test_polynomial_symbolic_and_numeric(self):
        result = cozum.hesapla_1b("x^2+1", "0", "2")
        self.assertEqual(sp.simplify(result["turev"] - 2*cozum.x1), 0)
        self.assertEqual(sp.simplify(result["ters_turev"] - (cozum.x1**3/3 + cozum.x1)), 0)
        self.assertAlmostEqual(result["belirli_say"], 14/3, places=8)
        self.assertAlmostEqual(result["alan_say"], 14/3, places=8)

    def test_trigonometric_function(self):
        result = cozum.hesapla_1b("sin(x)+cos(x)", "0", "pi")
        self.assertTrue(np.all(np.isfinite(result["ys"])))

    def test_implicit_multiplication(self):
        self.assertEqual(cozum.ifade_oku_1b("2x+3"), 2*cozum.x1+3)
        self.assertEqual(cozum.ifade_oku_1b("x(x+1)"), cozum.x1*(cozum.x1+1))

    def test_reject_python_code(self):
        with self.assertRaises(ValueError):
            cozum.ifade_oku_1b("__import__('os').system('echo bad')")


class TestDoubleVariableFunctions(unittest.TestCase):
    def test_paraboloid(self):
        s = cozum.hesapla_2b("x^2+y^2", -3, 3, -3, 3, 61)
        self.assertEqual(str(s["fx"]), "2*x")
        self.assertEqual(str(s["fy"]), "2*y")
        self.assertAlmostEqual(s["integral_isaretli"], 216.0, places=7)
        self.assertAlmostEqual(s["hacim_pozitif"], 216.0, places=7)

    def test_plane_and_surface_area(self):
        s = cozum.hesapla_2b("x+y", -1, 1, -1, 1, 61)
        self.assertAlmostEqual(s["integral_isaretli"], 0.0, places=7)
        self.assertAlmostEqual(s["yuzey_alani"], 4*math.sqrt(3), places=7)
        self.assertGreater(s["hacim_pozitif"], 0)
        self.assertGreater(s["hacim_negatif"], 0)

    def test_safe_implicit_multiplication(self):
        self.assertEqual(sp.simplify(cozum.ifade_oku_2b("2*x*y+x^2") - cozum.ifade_oku_2b("2xy+x^2")), 0)

    def test_closed_2d_stl(self):
        s = cozum.hesapla_2b("x^2+y^2", -1, 1, -1, 1, 31)
        triangles = cozum.yuzey_stl_ucgenleri_2b(s, 5.0)
        stl = cozum.stl_bayt(triangles)
        self.assertGreater(len(triangles), 0)
        self.assertEqual(len(stl), 84 + 50*len(triangles))


class TestRotationalLegacy(unittest.TestCase):
    def test_original_rotation_and_stl_remain(self):
        s = cozum.hesapla("x^2+1", "0", "1", 24)
        self.assertAlmostEqual(s["hacim_say"], 28*math.pi/15, places=7)
        files = cozum.zip_icerigi(s, 5.0)
        self.assertTrue({"donel_cisim.stl", "diskler.stl", "etiket_eksen.stl", "grafik_2d.stl"}.issubset(files))


class TestGeminiSchema(unittest.TestCase):
    def test_schema_has_both_function_modes(self):
        self.assertIn("single", gemini_servisi.QUESTION_SCHEMA["properties"]["mode"]["enum"])
        self.assertIn("double", gemini_servisi.QUESTION_SCHEMA["properties"]["mode"]["enum"])
        self.assertIn("function", gemini_servisi.QUESTION_SCHEMA["required"])


if __name__ == "__main__":
    unittest.main()
