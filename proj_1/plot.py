from pathlib import Path
import csv
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
root=Path(__file__).resolve().parent
data=root/'raw/baseline'
out=root/'figs'
out.mkdir(exist_ok=True)
x=[2**k*q for k in range(10,26) for q in range(5,9)]
ys=[]
for shuffle in (0,1):
    for stride in (1,8):
        rows=(data/f'shuffle{shuffle}_stride{stride}.txt').read_text().splitlines()[3:]
        assert [int(r.split()[0]) for r in rows]==x
        y=[1000*float(r.split()[1]) for r in rows]
        assert all(0<v<1e6 for v in y)
        ys.append(y)
with (root/'results_agate.csv').open('w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['bytes','seq1_ns','seq8_ns','random1_ns','random8_ns','random_over_seq1','random_over_seq8'])
    for n,a,b,c,d in zip(x,*ys):
        w.writerow([n]+[round(v,5) for v in (a,b,c,d,c/a,d/b)])

fig,axes=plt.subplots(2,1,figsize=(11,7.6))
for i,ax in enumerate(axes):
    ax.set_xscale('log',base=2)
    ax.set_yscale('log')
    ax.set_ylim(1,210 if i else 25)
    ticks=[1,2,4,8,16]+([32,64,128] if i else [])
    ax.set_yticks(ticks)
    ax.set_yticklabels(ticks)
    ax.minorticks_off()
    ax.grid(axis='y',color='#e0e6eb')
    for j,color in enumerate(['#126986','#cc502a']):
        ax.plot(x,ys[2*i+j],'.-',color=color,label=['Stride 1','Stride 8'][j],lw=1.6)
    for n,label in [(32768,'L1d  32 KiB'),(262144,'L2  256 KiB'),(25*2**20,'L3  25 MiB')]:
        ax.axvline(n,color='#667788',ls='--',lw=1)
        ax.text(n*1.08,.92,label,transform=ax.get_xaxis_transform(),fontsize=9,color='#445566')
    ax.set_xticks([2**k for k in range(13,29,2)])
    ax.set_xticklabels('8K 32K 128K 512K 2M 8M 32M 128M'.split())
    ax.set_title(['Sequential access','Random access'][i],loc='left',weight='bold')
    ax.set_ylabel('ns / access')
    for side in ['top','right']: ax.spines[side].set_visible(False)
    ax.legend(loc='upper left',bbox_to_anchor=(0,0.88),frameon=False,ncol=2)
axes[1].set_xlabel('Allocated array size   (K = KiB, M = MiB)')
fig.suptitle('Pointer chasing on Rice CLEAR   /   Intel Xeon E5-2640 v4',fontsize=15,weight='bold')
fig.text(.08,.02,'Dashed lines show reported capacity per cache instance. Each point is the minimum of 10 trials of 1 million accesses. Y ranges differ.',fontsize=9)
fig.tight_layout(rect=[0,.045,1,.97])
fig.savefig(out/'cache.png',dpi=180)

fig.savefig(out/'cache.pdf')
plt.close(fig)

import subprocess, sys
subprocess.run([sys.executable, str(root/'summarize.py')], check=True)
with (root/'raw/repeat/summary.csv').open() as f:
    rows=list(csv.DictReader(f))
fig,axes=plt.subplots(2,1,figsize=(10,6),sharex=True)
for i,ax in enumerate(axes):
    for stride,color in [('1','#126986'),('8','#cc502a')]:
        subset=[r for r in rows if r['shuffle']==str(i) and r['stride']==stride]
        ax.plot(x,[float(r['cv_percent']) for r in subset],'.-',color=color,label='Stride '+stride)
    ax.set_xscale('log',base=2)
    ax.set_ylim(0,26)
    ax.set_ylabel('Sample CV (%)')
    ax.set_title(['Sequential','Random'][i],loc='left',weight='bold')
    ax.grid(axis='y',alpha=.3)
    ax.legend(ncol=2)
axes[1].set_xticks([2**k for k in range(13,29,2)])
axes[1].set_xticklabels('8K 32K 128K 512K 2M 8M 32M 128M'.split())
axes[1].set_xlabel('Allocated array size (K = KiB, M = MiB)')
fig.suptitle('Timing variability across 10 trials per size | agate',weight='bold')
fig.tight_layout(rect=[0,0,1,.96])
fig.savefig(out/'variation.png',dpi=160)
fig.savefig(out/'variation.pdf')
