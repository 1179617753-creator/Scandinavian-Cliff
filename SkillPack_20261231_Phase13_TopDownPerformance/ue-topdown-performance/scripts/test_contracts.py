#!/usr/bin/env python3
"""In-memory unit tests only. Synthetic UE rows are never used as performance observations."""
from copy import deepcopy
import csv,io,sys,unittest
from analyze import levels,hist,mask_summary,iou
import numpy as np
from ue_compare import TEMPLATE,HEADER,compare

def synthetic_meta(label):
    d=deepcopy(TEMPLATE)
    d.update(variant=label,runId='test-'+label,targetHz=50)
    d['conditions'].update({k:'TEST' for k in d['conditions']})
    d['conditions'].update(seed=0,outputWidth=100,outputHeight=100,dedicatedMiB=10,screenPercentage=100)
    d['artifacts'].update(traceLabel='TEST-'+label)
    d['experiment'].update(factor='TEST',setting=label)
    return d
def fake(n,gpu=''):
    f=io.StringIO();w=csv.DictWriter(f,fieldnames=HEADER);w.writeheader()
    for i in range(n):
        w.writerow(dict(segment='test',repeat=0,frame=i,frame_ms=10+10*i,gpu_ms=gpu,game_ms=2,draw_ms=4))
    return f.getvalue()
class Cases(unittest.TestCase):
    def setUp(self):
        self.a=synthetic_meta('A');self.b=synthetic_meta('B')
    def test_quantile_and_missing_gpu(self):
        d=compare(self.a,fake(3),self.b,fake(2,'1'))
        p=d['segments'][0]
        self.assertEqual(p['baseline']['metrics']['frame_ms']['p95'],29)
        self.assertEqual(p['p95_B_minus_A']['frame_ms'],-9.5)
        self.assertIsNone(p['p95_B_minus_A']['gpu_ms'])
        self.assertFalse(d['sourceVerified'])
        self.assertAlmostEqual(p['baseline']['missedFrameFraction'],1/3)
    def test_rhi_mismatch(self):
        self.b['conditions']['rhi']='TEST2'
        with self.assertRaisesRegex(ValueError,'rhi'):compare(self.a,fake(1),self.b,fake(1))
    def test_mixed_resolution(self):
        self.b['conditions']['outputWidth']=88
        with self.assertRaises(ValueError):compare(self.a,fake(1),self.b,fake(1))
    def test_missing_factor(self):
        self.b['experiment']['setting']=self.a['experiment']['setting']
        with self.assertRaises(ValueError):compare(self.a,fake(1),self.b,fake(1))
    def test_trace_not_shared(self):
        self.b['artifacts']=self.a['artifacts']
        with self.assertRaises(ValueError):compare(self.a,fake(1),self.b,fake(1))
    def test_duplicate_frame(self):
        s=fake(1)
        with self.assertRaises(ValueError):compare(self.a,s,self.b,s+s.splitlines()[-1])
    def test_invalid_clock(self):
        for x in ('nan','inf','-1'):
            with self.assertRaises(ValueError):compare(self.a,fake(1,x),self.b,fake(1))
    def test_invalid_units(self):
        with self.assertRaises(ValueError):compare(self.a,fake(1).replace('frame_ms','fps'),self.b,fake(1))
    def test_empty_input(self):
        with self.assertRaises(ValueError):compare(self.a,fake(0),self.b,fake(1))
    def test_round_up_blocks(self):
        self.assertEqual([r['bytes'] for r in levels(5,3,'BC7')],[32,16,16])
        self.assertEqual([r['bytes'] for r in levels(1,1,'BC1')],[8])
        self.assertEqual([r['bytes'] for r in levels(8,1,'RGBA8')],[32,16,8,4])
    def test_counter_overflow(self):
        with self.assertRaises(ValueError):hist(np.array([[255]],dtype=np.uint8))
    def test_identity_not_occupancy(self):
        v=mask_summary(np.array([[0,3,4]]),np.array([[0,4,3]]),3)
        self.assertEqual(v['idDeltaPx'],2);self.assertEqual(v['occupiedXorPx'],0);self.assertEqual(v['heroIoU'],0)
        self.assertIsNone(iou(np.array([False]),np.array([False])))
if __name__=='__main__':unittest.main(verbosity=2)
