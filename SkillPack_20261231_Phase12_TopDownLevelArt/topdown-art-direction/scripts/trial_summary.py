"""Validate an anonymous, local junction study. Never open or upload player logs automatically.
The published CSV only contains a header. Run --self-test for invented, in-memory rows.
"""
import argparse
from collections import Counter,defaultdict
import csv
import json
import math
from pathlib import Path
import re
from statistics import median

HEADER='trial_id,session_tag,build_id,assignment,order_index,prior_exposure,task_id,entry_id,expected_branch,agent_id,floor_id,camera_id,device,input_id,assistance,route_precheck,view_state,first_branch,first_branch_s,elapsed_s,stop_reason,wrong_floor_hits,route_reversals,observation'.split(',')
GROUP='build_id assignment task_id entry_id expected_branch agent_id floor_id camera_id device input_id'.split()
LABELS={'prior_exposure':{'unseen','seen','unknown'},'assistance':{'none','map','prompt','other'},
        'route_precheck':{'pass','fail','unknown'},'view_state':{'clear','partial','hidden','unknown'},
        'stop_reason':{'completed','abandon','timeout','technical'},
        'observation':{'none','unsure','exploring','misread','occluded','wrong_floor','miss_click','lost','blocked','other'}}
DECIMALS={'first_branch_s','elapsed_s'}
INTS={'order_index','wrong_floor_hits','route_reversals'}


def require(cond,message):
    if not cond:
        raise ValueError(message)


def parse(rows):
    ids=set()
    sessions=set()
    for n,row in enumerate(rows,2):
        prefix=f'row {n}: '
        require(set(row)==set(HEADER) and all(isinstance(t,str) for t in row.values()),prefix+'columns')
        r=row.copy()
        for key,value in row.items():
            if key in LABELS:
                require(value in LABELS[key],prefix+key)
            elif key in INTS:
                require(re.fullmatch(r'[0-9]{1,7}',value),prefix+key)
                r[key]=int(value)
            elif key in DECIMALS:
                if key=='first_branch_s' and value=='':
                    r[key]=None
                else:
                    require(re.fullmatch(r'[0-9]+(?:\.[0-9]+)?',value),prefix+key)
                    r[key]=float(value)
                    require(math.isfinite(r[key]),prefix+key)
            else:
                require(re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,39}',value),prefix+key)
        require(r['trial_id'] not in ids,prefix+'duplicate trial_id')
        ids.add(r['trial_id'])
        key=(r['session_tag'],r['order_index'])
        require(r['order_index']>=1 and key not in sessions,prefix+'duplicate/invalid trial order')
        sessions.add(key)
        require(r['expected_branch']!='none',prefix+'specify a real branch')
        chosen=r['first_branch']!='none'
        require(chosen==(r['first_branch_s'] is not None),prefix+'choice time inconsistent')
        require(not chosen or r['first_branch_s']<=r['elapsed_s'],prefix+'choice after trial')
        require(r['stop_reason']!='completed' or chosen,prefix+'completion without a branch')
        yield r


def summarize(rows):
    rows=list(parse(rows))
    eligible=[]
    rejected=Counter()
    for r in rows:
        # These are predeclared first-exposure conditions. V is never used as an exclusion.
        why=('technical' if r['stop_reason']=='technical' else
             'unreachable_or_unverified' if r['route_precheck']!='pass' else
             'later_or_familiar' if r['order_index']!=1 or r['prior_exposure']!='unseen' else
             'assisted' if r['assistance']!='none' else '')
        if why:
            rejected[why]+=1
        else:
            eligible.append(r)
    buckets=defaultdict(list)
    for r in eligible:
        buckets[tuple(r[k] for k in GROUP)].append(r)
    def med(a):
        return median(a) if a else None
    output=[]
    for key,items in sorted(buckets.items()):
        chosen=[r for r in items if r['first_branch']!='none']
        correct=[r for r in chosen if r['first_branch']==r['expected_branch']]
        completed=[r for r in items if r['stop_reason']=='completed']
        output.append(dict(condition=dict(zip(GROUP,key)),n=len(items),correct_first=len(correct),
            incorrect_first=len(chosen)-len(correct),no_branch=len(items)-len(chosen),
            first_correct_fraction=len(correct)/len(items),completed=len(completed),
            median_choice_s=med([r['first_branch_s'] for r in chosen]),choice_time_n=len(chosen),
            median_completed_s=med([r['elapsed_s'] for r in completed]),completion_time_n=len(completed),
            stops=dict(Counter(r['stop_reason'] for r in items)),views=dict(Counter(r['view_state'] for r in items)),
            wrong_floor_events=sum(r['wrong_floor_hits'] for r in items),
            trials_with_wrong_floor=sum(r['wrong_floor_hits']>0 for r in items),
            route_reversals=sum(r['route_reversals'] for r in items)))
    require(sum(rejected.values())+len(eligible)==len(rows),'accounting')
    return dict(all_trials=len(rows),all_stops=dict(Counter(r['stop_reason'] for r in rows)),
                all_route_checks=dict(Counter(r['route_precheck'] for r in rows)),primary_n=len(eligible),
                excluded_once=dict(rejected),groups=output)


def self_test():
    def case(i,**extra):
        r=dict(zip(HEADER,('t'+str(i),'s'+str(i),'fixture','one','1','unseen','leave','south','north',
                'scout','yard','fixed','desktop','mouse','none','pass','clear','north','1.3','6.7',
                'completed','0','0','none')))
        r.update(extra)
        return r
    trials=[case(1),case(2,first_branch='east',wrong_floor_hits='2',view_state='hidden'),
            case(3,first_branch='none',first_branch_s='',stop_reason='timeout'),
            case(4,route_precheck='fail'),case(5,session_tag='s1',order_index='2',prior_exposure='seen'),
            case(6,assistance='map'),case(7,stop_reason='technical')]
    a=summarize(trials)
    g=a['groups'][0]
    require(a['primary_n']==3 and len(a['excluded_once'])==4,'exclusion strata')
    require([g[k] for k in ('correct_first','incorrect_first','no_branch','completed')]==[1,1,1,2],'outcomes')
    require(g['views']['hidden']==1 and g['wrong_floor_events']==2 and g['trials_with_wrong_floor']==1,'event count')
    require(summarize([])['groups']==[],'empty')
    bad=[[case(1),case(1)],[case(2),case(3,session_tag='s2')],[case(1,first_branch_s='8')],
         [case(1,first_branch='none')],[case(1,view_state='assumed')],[case(1,elapsed_s='nan')]]
    for item in bad:
        try:
            summarize(item)
        except ValueError:
            continue
        raise ValueError('accepted invalid controls')
    print('SYNTHETIC_SELF_TEST_OK: invented rows only, no player outcomes')


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--self-test',action='store_true')
    p.add_argument('--csv',type=Path)
    a=p.parse_args()
    if a.self_test:
        self_test()
    if a.csv:
        with a.csv.open(encoding='utf-8-sig',newline='') as f:
            src=csv.DictReader(f)
            require(src.fieldnames==HEADER,'Unexpected CSV header')
            print(json.dumps(summarize(src),ensure_ascii=False,indent=2,allow_nan=False))
    if not a.self_test and not a.csv:
        p.error('Pass a local --csv path or --self-test.')


if __name__=='__main__':
    main()
