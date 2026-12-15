import csv, statistics as st, math
from pathlib import Path
import sys
root=Path(__file__).resolve().parent
f=Path(sys.argv[1]) if len(sys.argv)>1 else root/'raw/repeat/trials.csv'
groups={}
with f.open() as src:
    for row in csv.DictReader(src):
        key=tuple(int(row[k]) for k in ('shuffle','stride','bytes'))
        trial=int(row['trial'])
        ns=float(row['seconds'])*1000
        samples=groups.setdefault(key,{})
        if trial in samples or not 0<ns<math.inf: raise ValueError(row)
        samples[trial]=ns
expected={(s,d,q*2**k) for s in (0,1) for d in (1,8) for k in range(10,26) for q in range(5,9)}
if set(groups)!=expected or any(set(g)!=set(range(1,11)) for g in groups.values()):
    raise ValueError('Incomplete run: '+str(f))
with f.with_name('summary.csv').open('w',newline='') as dst:
    w=csv.writer(dst)
    w.writerow('shuffle stride bytes min_ns mean_ns median_ns max_ns sd_ns cv_percent'.split())
    for key,g in sorted(groups.items()):
        v=list(g.values())
        w.writerow([*key,min(v),st.mean(v),st.median(v),max(v),st.stdev(v),100*st.stdev(v)/st.mean(v)])
print('PASS 2560 trials, 256 groups:',f.with_name('summary.csv'))
