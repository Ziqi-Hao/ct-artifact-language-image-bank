"""Post-run diagnostics, validation and figures; does not change the encoder."""
import csv, json, traceback
from collections import Counter
import numpy as np
from scipy import ndimage as ndi
import matplotlib.pyplot as plt
import run_experiment as ex

R=ex.ROOT
rows=list(csv.DictReader((R/'per_image.csv').open(encoding='utf-8-sig')))
trends=list(csv.DictReader((R/'per_case_trends.csv').open(encoding='utf-8-sig')))
enc,b,a,s,p=ex.init()
assert len(rows)==290
assert len({(r['variant'],r['case'],r['alpha']) for r in rows})==290
manifest=json.loads((R/'run_manifest.json').read_text())
assert ex.sha(R/'run_experiment.py')==manifest['script_sha256']
assert ex.sha(R/'EXPERIMENT_PLAN.md')==manifest['plan_sha256']
checks=[]
for case in ex.CASES:
    x=[r for r in rows if r['case']==case and r['alpha']=='1.0']
    assert x[0]['status']==x[1]['status']
    if x[0]['status']=='ok':
        assert all(x[0][name]==x[1][name] for name in enc.NAMES)

for r in rows:
    if r['status']=='ok':continue
    k=r['case'];alpha=float(r['alpha']);sp=float(r['spacing_mm']);m=s[k]['metal']
    B=b[k].astype(float);A=a[k].astype(float)
    dist=ndi.distance_transform_edt(~m,sampling=sp);t=np.clip(dist/2,0,1)
    beta=alpha if r['variant']=='hard' else 1-(1-alpha)*t*t*(3-2*t)
    image=B+beta*(A-B);image[m]=A[m]
    tissue=(image>-200)&(image<250)
    support=ndi.distance_transform_edt(np.pad(tissue,1),sampling=sp)[1:-1,1:-1]>2
    smooth=ndi.gaussian_filter(image.clip(-200,250),.75/sp)
    high=(image-smooth)[support]
    y,x=(np.nonzero(support)-np.array([[255.5],[255.5]]))*sp
    radial=enc._rings(x,y,high,sp*sp)
    checks.append(dict(variant=r['variant'],case=k,alpha=alpha,finite_radial_bins=int(np.isfinite(radial).sum()),
        soft_support_mm2=float(r['soft_support_mm2']),ring_support_below_minimum=bool(np.isfinite(radial).sum()<3)))
ex.csvwrite(R/'rejection_diagnostics.csv',checks)
# Confirm actual exception location on one example per rejected scenario.
stacks={}
for k in sorted({r['case'] for r in checks}):
    row=next(r for r in rows if r['case']==k and r['variant']=='hard' and r['status']!='ok')
    alpha=float(row['alpha']);m=s[k]['metal'];image=b[k].astype(float)+alpha*(a[k].astype(float)-b[k]);image[m]=a[k][m]
    try:enc.encode(image,(float(row['spacing_mm']),)*2)
    except Exception:stacks[k]=traceback.format_exc()
ex.dump(R/'rejection_tracebacks.json',stacks)

summary={
    'rows':len(rows),'success':sum(r['status']=='ok' for r in rows),'rejected':len(checks),
    'all_rejections_have_fewer_than_three_radial_bins':all(x['ring_support_below_minimum'] for x in checks),
    'rejected_cases':sorted({x['case'] for x in checks}),
    'zero_metal_responses':sum(r['metal_zero']=='True' for r in rows),
    'warning_count':sum(bool(r['warning']) for r in rows),
    'alpha1_variants_identical':True,'frozen_code_and_manifest_match':True,
    'hard_coverage_by_alpha':{str(alpha):sum(r['status']=='ok' for r in rows if r['variant']=='hard' and float(r['alpha'])==alpha) for alpha in ex.ALPHAS},
    'case06_hard':[{key:r[key] for key in ['alpha','metal_line_peak','metal_line_top3','metal_line_prominence','anchors_inside','anchors_outside','soft_support_mm2','band_background_mad','rmse_exclude_3mm_HU']} for r in rows if r['variant']=='hard' and r['case']=='06']}
ex.dump(R/'validation.json',summary)

# Four explicitly selected diagnostic examples, not representative performance samples.
selected=['01','06','21','29']
fig,axs=plt.subplots(4,5,figsize=(15,12))
for i,k in enumerate(selected):
    for j,alpha in enumerate(ex.ALPHAS):
        M=s[k]['metal'];im=b[k].astype(float)+alpha*(a[k].astype(float)-b[k]);im[M]=a[k][M]
        ax=axs[i,j];ax.imshow(im,cmap='gray',vmin=-160,vmax=240);ax.contour(M,levels=[.5],colors='red',linewidths=.5)
        entry=next(r for r in rows if r['variant']=='hard' and r['case']==k and float(r['alpha'])==alpha)
        peak=f"peak={float(entry['metal_line_peak']):.2f}" if entry['status']=='ok' else 'REJECTED'
        ax.set_title(f'{k} alpha={alpha:g} | {peak}',fontsize=10);ax.axis('off')
fig.suptitle('Selected diagnostics: 01/06 endpoint reversal; 21 rejection; 29 late decrease\nHU display [-160,240], original metal mask in red; not clinical severity labels')
fig.tight_layout();fig.savefig(R/'diagnostic_ladders.png',dpi=130);plt.close(fig)
fig,axs=plt.subplots(1,3,figsize=(13,4))
for k in selected:
    sub=[r for r in rows if r['variant']=='hard' and r['case']==k]
    axs[0].plot(ex.ALPHAS,[float(r['metal_line_peak']) if r['metal_line_peak'] else np.nan for r in sub],marker='o',label=k)
    axs[1].plot(ex.ALPHAS,[float(r['soft_support_mm2']) for r in sub],marker='o',label=k)
    axs[2].plot(ex.ALPHAS,[int(r['anchors_outside']) for r in sub],marker='o',label=k)
for ax,title,ylabel in zip(axs,['Metal-line peak','Adaptive soft-tissue support','Dense pixels outside true mask'],['HU','Area (mm2)','Pixel count >2000 HU']):
    ax.set_title(title);ax.set_xlabel('Artifact interpolation alpha');ax.set_ylabel(ylabel);ax.legend(title='Case')
fig.tight_layout();fig.savefig(R/'diagnostic_curves.png',dpi=150);plt.close(fig)
print(json.dumps(summary,ensure_ascii=False,indent=2))
for k in stacks:print(k,stacks[k].splitlines()[-4:])
