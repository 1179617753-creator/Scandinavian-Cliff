"""What-if tests on real GLB channels in memory. No engine/importer retiming is implied."""
from pathlib import Path
import sys
import numpy as np
from glb import Asset,C,need
from audit import read,sheet,contact,merged_contact,LIMIT

def sweep(root,out):
    rows=[]
    for tag in 'AB':
        meta=read(root/'telemetry'/(tag+'.json'))
        pitch=meta['params']['stride']
        for clip in ('Walk_RM','Walk_IP'):
            a=Asset(root/'GLB'/(tag+'_'+clip+'.glb')).geometry().tracks(40,30)
            original=a.keys.copy()
            times=np.arange(321)/240
            cases=[(1,1.),(2,1.),(4,1.)] if clip=='Walk_RM' else [(1,.95),(1,1.),(1,1.05)]
            for hop,speed in cases:
                # Keep the duration, the exact remaining keys, and linearly interpolate TRS.
                a.keys={k:(t[::hop],v[::hop]) for k,(t,v) in original.items()}
                pose=a.fk(times)
                stats=[]
                for side in 'LR':
                    ii=np.where(np.isin(a.gid,meta['marks']['sole'+side]))[0]
                    v=np.concatenate([chunk for _,chunk in a.deform(pose,ii)])@C[:3,:3]
                    stats.append(contact(v,clip,pitch*speed,side)[0])
                s=merged_contact(stats)
                # The 30-Hz tick measure is not a retained-key metric after thinning.
                fail=[]
                if s['xy_mm']>LIMIT['contact_xy_mm']: fail.append('SLIDE')
                if s['z_abs_mm']>LIMIT['contact_z_mm']: fail.append('FLOOR')
                if hop>1: need('FLOOR' in fail,'MISSED_DROP',tag)
                if speed!=1.: need('SLIDE' in fail,'MISSED_SPEED',tag)
                if hop==1 and speed==1.: need(not fail,'BASELINE',tag)
                rows.append(dict(asset=tag+'_'+clip,kept_keys=40//hop+1,key_rate_hz=30/hop,
                            probe_rate_hz=240,cycle_s=40/30,root_speed_multiplier=speed if clip=='Walk_IP' else '',
                            compensation_m_s=pitch*speed*.75 if clip=='Walk_IP' else '',
                            xy_mm=s['xy_mm'],xy_at_30hz_ticks_mm=s['key_xy_mm'],z_abs_mm=s['z_abs_mm'],
                            z_min_mm=s['z_min_mm'],status='+'.join(fail) if fail else 'PASS'))
    if out.exists(): raise FileExistsError(out)
    sheet(out,rows)
    print('Measured',len(rows),'conditions. Baseline passes',sum(x['status']=='PASS' for x in rows))

if __name__=='__main__': sweep(Path(sys.argv[1]),Path(sys.argv[2]))
