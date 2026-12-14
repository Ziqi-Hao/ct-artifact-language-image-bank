"""Frozen encoder stress test. Run --prepare, inspect overlays, then --run."""
import argparse, csv, hashlib, importlib.util, io, json, pickle, platform, sys, warnings
from pathlib import Path
import numpy as np
import scipy
from scipy import ndimage as ndi
from scipy.stats import spearmanr
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parent
WORK=ROOT.parent
E=WORK/'phase1_research_2026-12-08/evidence'
DATA=E/'AAPM_datachallenge/scoring/1_data_dicts'
CASES=[f'{i:02d}' for i in range(1,30)]
ALPHAS=[0.,.25,.5,.75,1.]
FOV=[500,500,500,650,650,360,360,360,360,360,500,500,500,500,500,500,500,355,355,355,500,500,500,500,500,500,500,500,500]
FEATURES=[3,4,5,9,10,11]

class Restricted(pickle.Unpickler):
    def find_class(self,module,name):
        if module in ('numpy','numpy.core.multiarray','numpy._core.multiarray') and name in ('ndarray','dtype','_reconstruct','scalar'):
            return super().find_class(module,name)
        raise ValueError((module,name))

def load(n):return Restricted(io.BytesIO((DATA/(n+'.pkl')).read_bytes())).load()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,obj):p.write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
def csvwrite(p,rows):
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def init():
    expected=json.loads((E/'baseline_hashes.json').read_text())
    for n,h in expected.items():assert sha(WORK/'ct_artifact'/n)==h,(n,'frozen source changed')
    download=json.loads((E/'downloads.json').read_text())
    for n,_,h in download:
        if n.startswith('AAPM_datachallenge/scoring/1_data_dicts/'):
            assert sha(E/n)==h,('input changed',n)
    spec=importlib.util.spec_from_file_location('frozen_embedding',WORK/'ct_artifact/embedding.py')
    encoder=importlib.util.module_from_spec(spec);spec.loader.exec_module(encoder)
    return encoder,load('base'),load('wmetal'),load('structures'),load('parameters')

def prepare(b,a,s,p):
    qa=[]
    for i,k in enumerate(CASES):
        m=s[k]['metal'];assert m.dtype==bool and m.any() and m.shape==a[k].shape==b[k].shape==(512,512)
        assert np.isfinite(a[k]).all() and np.isfinite(b[k]).all()
        spacing=FOV[i]/512
        assert np.allclose(p[k]['voxelsize'][:2],spacing,atol=1e-6)
        y,x=np.where(m)
        qa.append(dict(case=k,cluster=hashlib.sha256(b[k].tobytes()).hexdigest(),fov_mm=FOV[i],spacing_mm=spacing,
            mask_pixels=int(m.sum()),bbox=str([int(y.min()),int(y.max()),int(x.min()),int(x.max())]),
            mask_median_HU=float(np.median(a[k][m])),base_mask_median_HU=float(np.median(b[k][m])),
            fraction_mask_over2000=float(np.mean(a[k][m]>2000)),
            outside_mask_over2000=int(np.sum((a[k]>2000)&~m))))
    csvwrite(ROOT/'mask_qa.csv',qa)
    for start in (0,10,20):
        selected=CASES[start:start+10]
        fig,axs=plt.subplots(len(selected),2,figsize=(7,3*len(selected)),squeeze=False)
        for row,k in enumerate(selected):
            for col,arr in enumerate((b[k],a[k])):
                ax=axs[row,col];ax.imshow(arr,cmap='gray',vmin=-160,vmax=240)
                ax.contour(s[k]['metal'],levels=[.5],colors='red',linewidths=.6)
                ax.set_title(k+(' base' if col==0 else ' artifact')+'; red=original mask',fontsize=9);ax.axis('off')
        fig.tight_layout();fig.savefig(ROOT/f'mask_qa_{start+1:02d}_{start+len(selected):02d}.png',dpi=100);plt.close(fig)
    print('Prepared 29 overlays and mask_qa.csv',flush=True)

def diagnostics(image,spacing,m):
    tissue=(image>-200)&(image<250)
    support=ndi.distance_transform_edt(np.pad(tissue,1),sampling=spacing)[1:-1,1:-1]>2
    smooth=ndi.gaussian_filter(image.clip(-200,250),.75/spacing)
    blurred=ndi.gaussian_filter(smooth*support,3/spacing)[support]
    denom=ndi.gaussian_filter(support.astype(float),3/spacing)[support]
    band=smooth[support]-blurred/denom if denom.size else np.array([])
    clip=band.clip(-100,100)
    bg=float(1.4826*np.median(abs(clip-np.median(clip)))) if clip.size else None
    return dict(soft_support_mm2=float(support.sum()*spacing**2),
        band_clip_fraction=float(np.mean(abs(band)>=100)) if band.size else None,
        band_background_mad=bg,anchors_inside=int(np.sum((image>2000)&m)),anchors_outside=int(np.sum((image>2000)&~m)))

def run(enc,b,a,s,p):
    review=json.loads((ROOT/'mask_review.json').read_text(encoding='utf-8'))
    assert review['accepted_cases']==CASES
    rows=[];trends=[];group_ids={}
    metadata={'python':platform.python_version(),'numpy':np.__version__,'scipy':scipy.__version__,
        'matplotlib':matplotlib.__version__,'alphas':ALPHAS,'variants':['hard','feather2mm'],
        'encoder_sha256':sha(WORK/'ct_artifact/embedding.py'),'script_sha256':sha(Path(__file__)),
        'plan_sha256':sha(ROOT/'EXPERIMENT_PLAN.md'),'data_sha256':{n:sha(DATA/(n+'.pkl')) for n in ['base','wmetal','structures','parameters']}}
    dump(ROOT/'run_manifest.json',metadata)
    for variant in ['hard','feather2mm']:
        for i,k in enumerate(CASES):
            A=a[k].astype(float);B=b[k].astype(float);m=s[k]['metal'];sp=FOV[i]/512
            group=hashlib.sha256(b[k].tobytes()).hexdigest();group_ids.setdefault(group,[])
            if k not in group_ids[group]:group_ids[group].append(k)
            distance=ndi.distance_transform_edt(~m,sampling=sp)
            t=np.clip(distance/2,0,1);smooth=t*t*(3-2*t)
            series=[]
            for alpha in ALPHAS:
                beta=np.full(A.shape,alpha) if variant=='hard' else 1-(1-alpha)*smooth
                image=B+beta*(A-B);image[m]=A[m]
                if alpha==1:image=A.copy()
                assert np.array_equal(image[m],A[m])
                if alpha==1:assert np.array_equal(image,A)
                row=dict(variant=variant,case=k,cluster=group,alpha=alpha,spacing_mm=sp,status='ok',error='',warning='')
                row.update(diagnostics(image,sp,m))
                for width in [1,2,3]:
                    roi=(B>-200)&(B<250)&s[k]['external']&(distance>width)
                    assert roi.any()
                    err=np.sqrt(np.mean((image[roi]-B[roi])**2))
                    row[f'rmse_exclude_{width}mm_HU']=float(err);row[f'roi_{width}mm_pixels']=int(roi.sum())
                    if variant=='hard' or width>=2:
                        expected=alpha*np.sqrt(np.mean((A[roi]-B[roi])**2))
                        assert np.isclose(err,expected,atol=1e-8,rtol=1e-8)
                try:
                    with warnings.catch_warnings(record=True) as caught:
                        warnings.simplefilter('always');raw=enc.encode(image,(sp,sp))
                    assert raw.shape==(15,) and np.isfinite(raw).all()
                    row.update(dict(zip(enc.NAMES,raw.tolist())))
                    row['warning']=' | '.join(str(w.message) for w in caught)
                    row['metal_zero']=bool(np.all(raw[9:12]==0))
                except Exception as exc:
                    row['status']='rejected';row['error']=f'{type(exc).__name__}: {exc}'
                    row.update({name:None for name in enc.NAMES});row['metal_zero']=None
                rows.append(row);series.append(row)
            for j in FEATURES:
                name=enc.NAMES[j];values=[r[name] for r in series]
                complete=all(x is not None for x in values)
                trend=dict(variant=variant,case=k,cluster=group,feature=name,complete=complete,
                    endpoint_up=None,endpoint_delta=None,nondecreasing=None,strict_increasing=None,adjacent_down=None,spearman=None)
                if complete:
                    v=np.array(values);tol=max(1e-8,1e-6*np.max(abs(v)));diff=np.diff(v)
                    trend.update(endpoint_up=bool(v[-1]>v[0]+tol),endpoint_delta=float(v[-1]-v[0]),
                        nondecreasing=bool(np.all(diff>=-tol)),strict_increasing=bool(np.all(diff>tol)),
                        adjacent_down=int(np.sum(diff < -tol)),spearman=float(spearmanr(ALPHAS,v).statistic) if np.ptp(v)>tol else None)
                trends.append(trend)
            print(variant,k,'ok',sum(r['status']=='ok' for r in series),'/5',flush=True)
            csvwrite(ROOT/'per_image.csv',rows)
    csvwrite(ROOT/'per_case_trends.csv',trends)
    dump(ROOT/'anatomy_clusters.json',list(group_ids.values()))
    summary={'n_cases':29,'n_anatomy_clusters':len(group_ids),'n_images':len(rows),'rejections':[r for r in rows if r['status']!='ok'],'features':[]}
    rng=np.random.default_rng(20261208)
    for variant in ['hard','feather2mm']:
        for j in FEATURES:
            name=enc.NAMES[j];sub=[r for r in trends if r['variant']==variant and r['feature']==name]
            valid=[r for r in sub if r['complete']];entry=dict(variant=variant,feature=name,n_complete=len(valid),n_total=29,
                endpoint_up_count=sum(r['endpoint_up'] for r in valid),nondecreasing_count=sum(r['nondecreasing'] for r in valid),
                strict_increasing_count=sum(r['strict_increasing'] for r in valid),adjacent_down_count=sum(r['adjacent_down'] for r in valid),
                median_spearman=float(np.median([r['spearman'] for r in valid if r['spearman'] is not None])) if any(r['spearman'] is not None for r in valid) else None)
            for metric in ['endpoint_up','nondecreasing']:
                # Missing ladders count as failure in the cluster coverage-aware result.
                vals=[np.mean([float(r[metric]) if r['complete'] else 0. for r in sub if r['cluster']==g]) for g in group_ids]
                boot=np.array(vals)[rng.integers(0,len(vals),(2000,len(vals)))].mean(axis=1)
                entry[metric+'_cluster_mean']=float(np.mean(vals));entry[metric+'_cluster_ci95']=np.quantile(boot,[.025,.975]).tolist()
            summary['features'].append(entry)
    dump(ROOT/'summary.json',summary)
    for variant in ['hard','feather2mm']:
        fig,axs=plt.subplots(2,3,figsize=(12,7))
        for ax,j in zip(axs.flat,FEATURES):
            name=enc.NAMES[j]
            for k in CASES:
                sub=[r for r in rows if r['variant']==variant and r['case']==k]
                v=[r[name] if r[name] is not None else np.nan for r in sub]
                ax.plot(ALPHAS,v,alpha=.5,linewidth=.8)
            ax.set_title(name);ax.set_xlabel('Artifact interpolation alpha');ax.set_ylabel('Raw descriptor (ratio)' if 'prominence' in name else 'Raw descriptor (HU)')
        fig.suptitle(variant+' | 29 scenarios / 20 anatomy-array clusters; each line one scenario')
        fig.tight_layout();fig.savefig(ROOT/('trends_'+variant+'.png'),dpi=160);plt.close(fig)
    assert sha(WORK/'ct_artifact/embedding.py')==metadata['encoder_sha256']
    print(json.dumps(summary,ensure_ascii=False),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--prepare',action='store_true');parser.add_argument('--run',action='store_true');args=parser.parse_args()
    enc,b,a,s,p=init()
    if args.prepare:prepare(b,a,s,p)
    if args.run:run(enc,b,a,s,p)
