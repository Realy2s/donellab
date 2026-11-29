import math
import unittest
import numpy as np
import sympy as sp
import cozum

class TestMathLabIkiDegiskenli(unittest.TestCase):
    def test_paraboloid(self):
        s = cozum.hesapla_2b("x^2+y^2", -3, 3, -3, 3, 61)
        self.assertEqual(str(s["fx"]), "2*x")
        self.assertEqual(str(s["fy"]), "2*y")
        self.assertAlmostEqual(s["integral_isaretli"], 216.0, places=7)
        self.assertAlmostEqual(s["hacim_pozitif"], 216.0, places=7)
        self.assertAlmostEqual(s["hacim_negatif"], 0.0, places=7)

    def test_plane_and_surface_area(self):
        s = cozum.hesapla_2b("x+y", -1, 1, -1, 1, 61)
        self.assertAlmostEqual(s["integral_isaretli"], 0.0, places=7)
        self.assertAlmostEqual(s["yuzey_alani"], 4*math.sqrt(3), places=7)
        self.assertGreater(s["hacim_pozitif"], 0)
        self.assertGreater(s["hacim_negatif"], 0)

    def test_implicit_multiplication(self):
        a = cozum.ifade_oku_2b("2*x*y+x^2")
        b = cozum.ifade_oku_2b("2xy+x^2")
        self.assertEqual(sp.simplify(a-b), 0)

    def test_trigonometry_prefix(self):
        s = cozum.hesapla_2b("f(x,y)=sin(x)+cos(y)", -1, 1, -1, 1, 41)
        self.assertTrue(np.all(np.isfinite(s["Z"])))

    def test_rejects_python_code(self):
        with self.assertRaises(ValueError):
            cozum.ifade_oku_2b("__import__('os').system('echo unsafe')")

    def test_closed_stl_binary(self):
        s = cozum.hesapla_2b("x^2+y^2", -1, 1, -1, 1, 31)
        tris = cozum.yuzey_stl_ucgenleri_2b(s, 5.0)
        stl = cozum.stl_bayt(tris)
        self.assertGreater(len(tris), 0)
        self.assertEqual(len(stl), 84 + 50*len(tris))
        # Binary STL is valid: 80-byte header + 4-byte count + 50 bytes per facet.
        self.assertEqual(int.from_bytes(stl[80:84], 'little'), len(tris))

class TestMathLabDonelCisim(unittest.TestCase):
    def test_original_rotational_mode_remains_available(self):
        s = cozum.hesapla("x^2+1", "0", "1", 24)
        self.assertAlmostEqual(s["hacim_say"], 28*math.pi/15, places=7)
        self.assertTrue(cozum.govde_ucgenleri(s, 1.0))
        files = cozum.zip_icerigi(s, 5.0)
        self.assertTrue({"donel_cisim.stl", "diskler.stl", "etiket_eksen.stl", "grafik_2d.stl"}.issubset(files))

if __name__ == "__main__":
    unittest.main()
