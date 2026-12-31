"""Offline regressions, deliberately corrupted inputs, and synthetic readback checks."""
import json
from pathlib import Path
import sys
import unittest

sys.dont_write_bytecode=True
import verify as v
import pcg_bridge as pcg
import ue_selected_ism as ue

class Tests(unittest.TestCase):
    root=Path(__file__).resolve().parents[1]/'results'

    @classmethod
    def setUpClass(cls):
        cls.scene=json.loads((cls.root/'scene.json').read_text(encoding='utf8'))
        cls.base=v.read_table(cls.root/'base.csv')
        cls.edited=v.read_table(cls.root/'cut.csv')
        cls.kept=v.accepted(cls.base)
        cls.metrics=json.loads((cls.root/'blender.json').read_text(encoding='utf8'))

    def test_recorded_evidence(self):
        report=json.loads((self.root/'checks.json').read_text(encoding='utf8'))
        self.assertTrue(v.relaxed_equal(v.inspect(self.root),report))
        self.assertEqual(self.metrics['restored']['kept_sha256'],v.digest(self.kept))
        fresh=json.loads((self.root/'reopen.json').read_text(encoding='utf8'))
        self.assertEqual(fresh['kept_sha256'],v.digest(self.kept))
        self.assertEqual(fresh['verdict'],'PASS')
        self.assertEqual(self.metrics['negative_controls']['removed_route_references'],0)
        for name,summary in report['cases'].items():
            b=self.metrics['cases'][name]
            self.assertEqual(b['references'],summary['kept'])
            self.assertEqual(b['kept_sha256'],summary['kept_sha256'])
            self.assertEqual(b['host_mesh_vertices'],0)
            self.assertEqual(b['realized']['remaining_references'],0)
            self.assertEqual(b['realized']['unique_instance_keys'],summary['kept'])
            self.assertEqual(b['realized']['prototype_mismatches'],0)
            self.assertLessEqual(b['max_matrix_abs_error'],v.TOL_M)
            self.assertLessEqual(b['realized']['max_vertex_error_m'],v.TOL_M)
            self.assertGreaterEqual(b['realized']['disk_margin_from_realized_m'],-v.TOL_M)
            for field in ('vertices','faces','triangles'):
                total=sum(n*(len(obj[field]) if field=='vertices' else obj[field])
                          for obj,n in zip(self.scene['originals'],summary['variants']))
                self.assertEqual(b['realized']['mesh_'+field],total)

    def test_ue_schema_and_filters(self):
        self.assertEqual(pcg.COLUMNS,ue.COLUMNS)
        self.assertEqual(pcg.dry_run(self.root),json.loads((self.root/'pcg_dry_run.json').read_text(encoding='utf8')))
        header=(Path(__file__).resolve().parents[1]/'assets'/'P8ScatterRow.h').read_text(encoding='utf8')
        variables=[line.split(' = ')[0].split()[-1] for line in header.splitlines() if 'UPROPERTY(' in line]
        self.assertEqual(variables,pcg.FIELDS[1:])

    def test_edit_order_independent(self):
        self.assertEqual(v.delta(self.base,self.edited),v.delta(dict(reversed(list(self.base.items()))),self.edited))
        self.assertEqual(v.digest(self.kept),v.digest(dict(reversed(list(self.kept.items())))))

    def test_point_inside_segment(self):
        self.assertEqual(v.path_dist((0,1,100),[(-7,0),(7,0)]),1.)
        self.assertEqual(v.path_dist((4,3,0),[(0,0),(0,0)]),5.)

    def test_moved_control_detected(self):
        k=next(iter(v.accepted(self.edited)))
        bad={**self.edited,k:dict(self.edited[k],x=self.edited[k]['x']+.001)}
        with self.assertRaisesRegex(AssertionError,'Candidate drift'):
            v.delta(self.base,bad)

    def test_counterfeit_radius_detected(self):
        k=next(iter(self.kept))
        bad={**self.base,k:dict(self.base[k],radius=0.)}
        with self.assertRaisesRegex(AssertionError,'asset radius'):
            v.check_case(bad,self.scene,self.scene['cases']['base'])

    def test_too_close_detected(self):
        k,j=list(self.kept)[:2]
        bad={**self.base,k:{**self.base[k],**{s:self.base[j][s] for s in v.XYZ}}}
        with self.assertRaisesRegex(AssertionError,'Poisson'):
            v.check_case(bad,self.scene,self.scene['cases']['base'])

    def test_wrong_normal_detected(self):
        k=next(iter(self.kept))
        bad={**self.base,k:dict(self.base[k],slope=89.)}
        with self.assertRaisesRegex(AssertionError,'normal'):
            v.check_case(bad,self.scene,self.scene['cases']['base'])

    def test_incorrect_decision_detected(self):
        k=next(iter(self.kept))
        bad={**self.base,k:dict(self.base[k],reject=1)}
        with self.assertRaisesRegex(AssertionError,'Mask mismatch'):
            v.check_case(bad,self.scene,self.scene['cases']['base'])

    def test_optional_lock_before_road(self):
        a=v.xy_lock(self.base,2.15)
        b=v.xy_lock(self.edited,2.15)
        self.assertEqual(a.keys(),b.keys())
        self.assertTrue(v.accepted(b).keys()<=v.accepted(a).keys())
        self.assertGreaterEqual(v.nearest(a,2),2.15)
        wider=v.read_table(self.root/'wider.csv')
        self.assertLess(v.nearest(v.accepted(wider),2,True),0.)
        self.assertGreaterEqual(v.nearest(v.xy_lock(wider,2.15),2,True),0.)

    def test_readback_adapter_contract_with_stub(self):
        # Test data flow, never presented as an Unreal runtime.
        from types import SimpleNamespace as NS
        q=NS(x=0.,y=0.,z=.6,w=.8)
        t=NS(translation=NS(x=1.,y=2.,z=3.),rotation=q,scale3d=NS(x=1.,y=1.,z=1.))
        def fetch(index,world_space):
            self.assertTrue(world_space)
            self.assertEqual(index,0)
            return t
        asset=NS(get_name=lambda:'P8_01_Shale')
        comp=NS(get_editor_property=lambda key:asset,get_instance_count=lambda:1,get_instance_transform=fetch)
        actor=NS(get_components_by_class=lambda kind:[comp])
        selected=NS(get_selected_level_actors=lambda:[actor])
        stub=NS(EditorActorSubsystem=object,InstancedStaticMeshComponent=object,get_editor_subsystem=lambda kind:selected)
        self.assertEqual(ue.capture(stub),[[1,1.,2.,3.,0.,0.,.6,.8,1.,1.,1.]])
        asset.get_name=lambda:'Other'
        with self.assertRaisesRegex(RuntimeError,'Unknown mesh'):
            ue.capture(stub)

    def test_simulated_readback_permutation_and_sign(self):
        rows=[pcg.expected_row(r) for r in self.kept.values()][::-1]
        for i in range(4,8):
            rows[0][i]*=-1.
        self.assertEqual(pcg.compare(self.kept,rows)['matched'],len(rows))

    def test_simulated_readback_faults(self):
        for defect in ('missing','duplicate','wrong_y','variant','scale','rotation','nan'):
            with self.subTest(defect=defect):
                rows=[pcg.expected_row(r) for r in self.kept.values()]
                if defect=='missing':
                    rows.pop()
                elif defect=='duplicate':
                    rows[0]=rows[1]
                elif defect=='wrong_y':
                    rows[0][2]*=-1.
                elif defect=='variant':
                    rows[0][0]=(rows[0][0]+1)%3
                elif defect=='scale':
                    rows[0][8]+=.02
                elif defect=='rotation':
                    rows[0][6]*=-1.
                else:
                    rows[0][2]=float('nan')
                with self.assertRaises(AssertionError):
                    pcg.compare(self.kept,rows)

def run(out):
    Tests.root=Path(out)
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Tests)
    names=[t._testMethodName for t in suite]
    res=unittest.TextTestRunner(verbosity=2).run(suite)
    if not res.wasSuccessful() or res.skipped or res.testsRun!=len(names):
        raise AssertionError('Regression suite failed or was skipped')
    return dict(status='PASS',tests=res.testsRun,failures=len(res.failures),errors=len(res.errors),names=names,
                unreal_editor_executed=False,readback_fixture='synthetic transforms only')

if __name__=='__main__':
    run(Path(sys.argv[1]) if len(sys.argv)>1 else Tests.root)
