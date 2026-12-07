"""Benchmark analítico da cadeia STEP -> EngineeringModel -> SimulationEngine."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

try:
    import cadquery as cq
except ImportError:
    cq = None

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))


@unittest.skipUnless(cq is not None, 'Dependência opcional: pip install cadquery')
class TestStepToStructural(unittest.TestCase):
    def setUp(self):
        from geometry_engine.step_sections import read_step_section_model
        from simulation_engine.beam_bending import calculate_vertical_point_load
        self.read_model = read_step_section_model
        self.calculate = calculate_vertical_point_load

        self.tmp = tempfile.TemporaryDirectory()
        self.step = Path(self.tmp.name)/'i_beam.step'
        # Três sólidos não fundidos: alma, mesa inferior, mesa superior.
        solids = [cq.Workplane().box(1000, 100, 10).translate((500, 0, z)).val()
                  for z in (-95, 95)]
        solids.append(cq.Workplane().box(1000, 6, 180).translate((500, 0, 0)).val())
        cq.exporters.export(cq.Compound.makeCompound(solids), str(self.step))

    def tearDown(self):
        self.tmp.cleanup()

    def test_multi_body_section_and_beam_analysis(self):
        model = self.read_model(self.step, [0,125,250,375,500,625,750,875,1000])
        self.assertEqual(model.body_count,3)
        iyy=6*180**3/12+2*(100*10**3/12+1000*95**2)
        izz=2*10*100**3/12+180*6**3/12
        for section in model.sections:
            self.assertEqual(len(section.contributing_body_ids),3)
            self.assertAlmostEqual(section.area_mm2,3080,delta=.001)
            self.assertAlmostEqual(section.centroid_z_mm,0,delta=.001)
            self.assertAlmostEqual(section.iyy_mm4,iyy,delta=.01)
            self.assertAlmostEqual(section.izz_mm4,izz,delta=.01)
            self.assertAlmostEqual(section.iyz_mm4,0,delta=.01)
        result=self.calculate(model,100,900,500,1000,205000)
        self.assertAlmostEqual(result.reaction_a_n,500)
        self.assertAlmostEqual(result.reaction_b_n,500)
        self.assertAlmostEqual(result.displacement_at_load_mm,1000*800**3/(48*205000*iyy),delta=1e-10)
        self.assertAlmostEqual(result.max_sampled_nominal_bending_stress_mpa,(1000*800/4)*100/iyy,delta=1e-9)
        self.assertLess(result.displacement_refinement_difference_pct,1e-8)

    def test_invalid_ranges_fail(self):
        with self.assertRaises(ValueError):
            self.read_model(self.step,[-50,500])
        model=self.read_model(self.step,[0,500,1000])
        with self.assertRaises(ValueError):
            self.calculate(model,100,900,1000,1000,205000)


if __name__ == '__main__':
    unittest.main()
