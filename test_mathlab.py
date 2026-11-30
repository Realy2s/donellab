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




class TestRegressionFixes(unittest.TestCase):
    def test_rotational_and_bounds_reject_code(self):
        for reader in (cozum.ifade_oku, cozum.sayi_oku, cozum.ifade_oku_2b):
            with self.subTest(reader=reader.__name__):
                with self.assertRaises(ValueError):
                    reader("__import__('os').system('echo bad')")

    def test_legacy_math_notation(self):
        self.assertEqual(cozum.sayi_oku('2pi'), 2*sp.pi)
        self.assertEqual(cozum.ifade_oku('sin x'), sp.sin(cozum.x))
        self.assertEqual(cozum.sayi_oku('1e-3'), sp.Rational(1, 1000))

    def test_exact_integral_pi(self):
        result = cozum.hesapla_1b('x', '0', 'pi')
        self.assertEqual(result['belirli_sem'], sp.pi**2/2)

    def test_reject_singularity_between_samples(self):
        for engine in (cozum.hesapla, cozum.hesapla_1b):
            with self.assertRaises(ValueError):
                engine('1/(x-0.123)', '0', '1')

    def test_nonfinite_bound_rejected(self):
        with self.assertRaises(ValueError):
            cozum.hesapla_2b('x+y', 0, float('inf'), 0, 1)

    def test_grid_limit_matches_ui(self):
        self.assertEqual(cozum.hesapla_2b('x+y', 0, 1, 0, 1, 151)['n_nokta'], 151)

    def test_gemini_schema_validation(self):
        data = {field: '' for field in gemini_servisi.QUESTION_SCHEMA['required']}
        data.update(mode='single', task='analysis', function='x^2')
        self.assertEqual(gemini_servisi.validate_question(data)['function'], 'x^2')
        data['mode'] = 'not-a-mode'
        with self.assertRaises(ValueError):
            gemini_servisi.validate_question(data)

    def test_gemini_bad_file_rejected_before_network(self):
        with self.assertRaises(ValueError):
            gemini_servisi.analyze_question('test-only', image_bytes=b'abc', image_mime_type='text/plain')

if __name__ == "__main__":
    unittest.main()
