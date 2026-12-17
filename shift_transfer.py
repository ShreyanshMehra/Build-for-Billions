"""Sixth simulator: alternating work shifts, household phone swaps and rotating crews."""
import random
from datetime import datetime, timedelta
from collections import defaultdict
from pathlib import Path
import subprocess
from fragment_grouping import join_fragments
from ring_grouping import score
from transfer_test import write
from evaluation import metrics,groups

def population(seed, shared):
    rng=random.Random(seed)
    rows,truth=[],{}
    def token():
        return f"{rng.getrandbits(80):020x}"
    def person():
        return dict(name=rng.choice(("Manu","Anju","Jaya","Amin","Rani"))+" "+rng.choice(("Roy","Dev","Pal","Das","Rai")),
                    dob=str((datetime(1960,1,1)+timedelta(days=rng.randrange(16000))).date()),
                    device_id=token(),sim_hash=token(),payout_account_hash=token())
    def visit(p,day,device,ring=None):
        k=token()
        rows.append(dict(p,application_id=k,ts=(datetime(2026,2,1)+timedelta(days=day,hours=rng.randrange(24))).isoformat(),
                         device_id=device,pin_code="721101",ifsc="SYNT0000011",channel="android",amount=1000*rng.randint(1,50)))
        if ring is not None: truth[k]=str(ring)
    for r in range(20):
        people=[person() for _ in range(rng.randint(3,6))]
        phones=[token() for _ in range(rng.choice((2,3,4)))]
        day=rng.randrange(28)
        for j in range(12):
            p=people[j%len(people)].copy()
            if r%3==1: p["payout_account_hash"]=people[(j//3)%len(people)]["payout_account_hash"]
            if r%3==2: p["sim_hash"]=token()
            visit(p,day+j//2,phones[(j//len(people)+j)%len(phones)],r)
    while len(rows)<5000:
        people=[person() for _ in range(rng.randint(2,4))]
        phones=[token(),token()]
        sharing=rng.random()<shared
        day=rng.randrange(40)
        for j in range(rng.randint(2,4)*len(people)):
            p=people[j%len(people)]
            device=phones[(j//len(people)+j)%2] if sharing else p["device_id"]
            visit(p,day+j//len(people),device)
            if len(rows)==5000:break
    return rows,truth

def benchmark():
    subprocess.run(["git","diff","--quiet","cc7a146","--","ring_grouping.py","fragment_grouping.py","outreach_rules.py","run.py"],check=True)
    jobs=[]
    for seed in range(240001,240011):
        for share in (.03,.35):
            rows,truth=population(seed,share)
            _,old=score(rows)
            jobs.append((seed,share,truth,old,join_fragments(rows,old)))
    results=[]
    for seed,share,truth,old,new in jobs:
        labels=[dict(application_id=k,ring_id=v) for k,v in truth.items()]
        true=groups(labels,"ring_id")
        old_neighbors={}
        for model,rs in (("previous",old),("candidate",new)):
            pred=groups(rs,"ring_id")
            neighbors={k:s for s in pred.values() for k in s}
            if model=="previous":old_neighbors=neighbors
            newly_mixed=set()
            for k in truth:
                newly_mixed.update(neighbors.get(k,set())-old_neighbors.get(k,set())-truth.keys())
            honest_changed=sum(bool(neighbors[k]-old_neighbors.get(k,set())-{k}) for k in neighbors.keys()-truth.keys())
            results.append(dict(seed=seed,share=share,model=model,exact=sum(v in pred.values() for v in true.values()),
                                newly_mixed=len(newly_mixed),honest_new_neighbors=honest_changed,**metrics(labels,rs)))
    return results

if __name__=="__main__":
    result=benchmark()
    write(Path("report/shift-transfer.csv"),result[0].keys(),result)
