import unittest
from studio.render_techniques import graphics_plan, TECHNIQUES
from studio.render import normalise_storyboard
class TechniquesTest(unittest.TestCase):
    def test_all_11_never_claim_native_implementation_at_plan_time(self):
        report=graphics_plan({"location":"shop","visual":"a pigeon at a checkout"})
        self.assertEqual({r["technique"] for r in report},set(TECHNIQUES))
        self.assertEqual(len(report),11)
        self.assertFalse(any(r["status"]=="applied" for r in report))
        self.assertEqual(next(r["status"] for r in report if r["technique"]=="flow_maps"),"not_applicable")
    def test_rain_and_puddle_require_actual_effects(self):
        report={r["technique"]:r["status"] for r in graphics_plan({"visual":"rain and puddle on rough stone beside trees"})}
        for key in ("displacement_mapping","fractal_trees","alpha_masking","particle_systems","planar_reflections"):
            self.assertEqual(report[key],"missing")
    def test_normalised_plan(self):
        row=normalise_storyboard({"title":"Example","scenes":[{"seconds":1,"visual":"rain on station"}]})["scenes"][0]
        self.assertEqual(len(row["graphics_plan"]),11)
if __name__=="__main__": unittest.main()
