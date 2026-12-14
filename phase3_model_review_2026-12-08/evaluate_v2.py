"""Development regression (AAPM previously inspected) and new-seed toy sanity checks."""
from pathlib import Path
import csv,sys,json,hashlib,platform,argparse,importlib.util
from unittest.mock import patch
import numpy as np
import scipy
from scipy import ndimage as ndi

ROOT=Path(__file__).resolve().parent;WORK=ROOT.parent
sys.path.insert(0,str(WORK/'ct_artifact'));sys.path.insert(0,str(WORK/'phase2_fixed_implant_2026-12-08'))
import embedding_v2 as v2
import benchmark
import run_experiment as old
OUT_PREFIX='default_'


def csvwrite(name,rows):
    with (ROOT/(OUT_PREFIX+name)).open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)

def trend(values):
    if not all(x is not None for x in values):return dict(complete=False,up=False,monotone=False)
    x=np.array(values);tol=max(1e-8,1e-6*np.max(abs(x)))
    return dict(complete=True,up=bool(x[-1]>x[0]+tol),monotone=bool(np.all(np.diff(x)>=-tol)))

def main(mode):
    global v2,OUT_PREFIX
    module_path=WORK/'ct_artifact/embedding_v2.py'
    if mode=='context-candidate':
        module_path=ROOT/'candidates/embedding_v2_context_candidate.py'
        spec=importlib.util.spec_from_file_location('context_candidate',module_path)
        v2=importlib.util.module_from_spec(spec);sys.modules[spec.name]=v2;spec.loader.exec_module(v2)
        OUT_PREFIX='candidate_reproduced_'
    _,b,a,s,p=old.init();rows=[];details=[]
    source_hash=old.sha(module_path)
    for variant in ['hard','feather2mm']:
        for i,k in enumerate(old.CASES):
            A=a[k].astype(float);B=b[k].astype(float);m=s[k]['metal'];sp=old.FOV[i]/512
            distance=ndi.distance_transform_edt(~m,sampling=sp);t=np.clip(distance/2,0,1);smooth=t*t*(3-2*t)
            for alpha in old.ALPHAS:
                beta=alpha if variant=='hard' else 1-(1-alpha)*smooth
                image=B+beta*(A-B);image[m]=A[m]
                if alpha==1:image=A.copy()
                e=v2.encode(image,(sp,sp),protocol='AAPM-development')
                row=dict(variant=variant,case=k,cluster=hashlib.sha256(b[k].tobytes()).hexdigest(),alpha=alpha,
                    full_available=bool(e.valid.all()),any_available=bool(e.valid.any()),available_groups=int(e.valid.sum()))
                row.update({g+'_valid':bool(e.valid[j]) for j,g in enumerate(v2.GROUPS)})
                row.update({name:float(x) if np.isfinite(x) else None for name,x in zip(v2.NAMES,e.values)})
                row.update(candidate_area_mm2=e.metadata['candidate_area_mm2'],context_area_mm2=e.metadata.get('metal_context_mm2'),
                    body_area_mm2=e.metadata['body_area_mm2'],reasons=json.dumps(e.reasons,ensure_ascii=False))
                rows.append(row);details.append(dict(variant=variant,case=k,alpha=alpha,**e.to_dict()))
            print(variant,k,flush=True);csvwrite('v2_per_image.csv',rows)
    old.dump(ROOT/(OUT_PREFIX+'v2_details.json'),details)
    trends=[];summary=[];baseline=list(csv.DictReader((WORK/'phase2_fixed_implant_2026-12-08/per_image.csv').open(encoding='utf-8-sig')))
    baseline_complete={k:all(r['status']=='ok' for r in baseline if r['variant']=='hard' and r['case']==k) for k in old.CASES}
    for variant in ['hard','feather2mm']:
        for name in v2.NAMES[9:12]:
            for k in old.CASES:
                subset=[r for r in rows if r['variant']==variant and r['case']==k]
                trends.append(dict(variant=variant,case=k,cluster=subset[0]['cluster'],feature=name,
                    v1_complete=baseline_complete[k],**trend([r[name] for r in subset])))
            sub=[r for r in trends if r['variant']==variant and r['feature']==name]
            common=[r for r in sub if r['v1_complete'] and r['complete']]
            clusters=sorted({r['cluster'] for r in sub})
            summary.append(dict(variant=variant,feature=name,complete=sum(r['complete'] for r in sub),
                endpoint_up=sum(r['up'] for r in sub),monotone=sum(r['monotone'] for r in sub),
                common_v1_v2=len(common),common_up=sum(r['up'] for r in common),common_monotone=sum(r['monotone'] for r in common),
                cluster_up=float(np.mean([np.mean([r['up'] for r in sub if r['cluster']==c]) for c in clusters])),
                cluster_monotone=float(np.mean([np.mean([r['monotone'] for r in sub if r['cluster']==c]) for c in clusters]))))
    csvwrite('v2_trends.csv',trends)
    coverage={variant:dict(n=sum(r['variant']==variant for r in rows),
        full=sum(r['full_available'] for r in rows if r['variant']==variant),
        any=sum(r['any_available'] for r in rows if r['variant']==variant),
        groups={g:sum(r[g+'_valid'] for r in rows if r['variant']==variant) for g in v2.GROUPS}) for variant in ['hard','feather2mm']}
    # Unchanged definitions must agree with V1 whenever V1 returned a vector.
    for r in rows:
        prev=next(z for z in baseline if z['variant']==r['variant'] and z['case']==r['case'] and float(z['alpha'])==r['alpha'])
        if prev['status']=='ok':
            for name in v2.NAMES[:(12 if mode=='default' else 9)]:assert np.isclose(r[name],float(prev[name]),rtol=1e-10,atol=1e-10),(r['case'],name)
    # Independent numeric seeds, same old simulator: checks engineering behavior only.
    toy=[]
    for seed in range(4100,4112):
        with patch.object(benchmark,'encode',lambda image,spacing: image.copy()):images=list(benchmark.phantom(seed))
        new=[v2.encode(image,(1,1),protocol='toy') for image in images]
        old_vectors=[]
        for image in images:
            try:old_vectors.append(benchmark.encode(image,(1,1)))
            except ValueError:old_vectors.append(None)
        for group in range(5):
            positive=new[group+1];control=new[6 if group==3 else 0]
            available=bool(positive.valid[group] and control.valid[group]);idx=group*3
            oldpos=old_vectors[group+1];oldctrl=old_vectors[6 if group==3 else 0]
            toy.append(dict(seed=seed,group=v2.GROUPS[group],v2_available=available,
                v2_up=bool(positive.values[idx]>control.values[idx]) if available else None,
                v1_available=oldpos is not None and oldctrl is not None,
                v1_up=bool(oldpos[idx]>oldctrl[idx]) if oldpos is not None and oldctrl is not None else None,
                v2_positive=float(positive.values[idx]) if positive.valid[group] else None,
                v2_control=float(control.values[idx]) if control.valid[group] else None))
        print('toy',seed,flush=True)
    csvwrite('toy_new_seeds.csv',toy)
    assert old.sha(module_path)==source_hash
    result=dict(coverage=coverage,metal_trends=summary,
        toy={g:dict(n=12,v2_available=sum(r['v2_available'] for r in toy if r['group']==g),
            v2_up=sum(r['v2_up'] is True for r in toy if r['group']==g),v1_up=sum(r['v1_up'] is True for r in toy if r['group']==g)) for g in v2.GROUPS},
        unchanged_prefix_dimensions=12 if mode=='default' else 9,unchanged_prefix_match=True,mode=mode,
        model_sha256=source_hash,python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__,
        model_id=v2.Config().model_id,config=v2.asdict(v2.Config()))
    old.dump(ROOT/(OUT_PREFIX+'comparison.json'),result)
    print(json.dumps(result,ensure_ascii=False,indent=2),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--mode',choices=['default','context-candidate'],default='default')
    main(parser.parse_args().mode)
