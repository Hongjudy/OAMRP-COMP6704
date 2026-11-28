"""Read the distributed Excel files and check each reference schedule independently."""
from pathlib import Path
from types import SimpleNamespace
import sys
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'shared'))
from case_io import load,network,write_csv
from validate import validate


def verify():
    c=SimpleNamespace(planning_horizon=10080,turnaround_time=35,maintenance_duration=480,max_ground_time=1440)
    rows=[]
    for path in sorted((ROOT/'Cases').glob('*.xlsx')):
        f,a,r=load(path)
        for cap in (1,2,3):
            z=validate(c,f,a,r,cap)
        n=network(c,f,a)
        arcs=sum(map(len,n.S.values()))
        rows.append(dict(case=path.stem,flights=len(f),aircraft=len(a),high=sum(v.high for v in a.values()),
            ordinary_arcs=arcs,witness_objective_min=z,validated_capacities='1/2/3'))
    write_csv(ROOT/'Cases'/'index.csv',rows)
    print(*rows,sep='\n')


if __name__=='__main__':
    verify()
