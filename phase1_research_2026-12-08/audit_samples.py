"""Reproduce the downloaded scoring sample audit; never executes upstream code."""
from pathlib import Path
import io, json, pickle, hashlib
import numpy as np

ROOT = Path(__file__).resolve().parent
E = ROOT / 'evidence'
class Restricted(pickle.Unpickler):
    def find_class(self, module, name):
        if module in ('numpy', 'numpy.core.multiarray', 'numpy._core.multiarray') and name in ('ndarray', 'dtype', '_reconstruct', 'scalar'):
            return super().find_class(module, name)
        raise ValueError((module, name))

def load(name):
    return Restricted(io.BytesIO((E/'AAPM_datachallenge/scoring/1_data_dicts'/name).read_bytes())).load()

def stats(a):
    return dict(shape=list(a.shape), dtype=str(a.dtype), finite=bool(np.isfinite(a).all()),
                min=float(a.min()), max=float(a.max()), quantiles=np.quantile(a.astype(float),[0,.01,.5,.99,1]).tolist())

base, metal, structures, parameters = [load(x+'.pkl') for x in ('base','wmetal','structures','parameters')]
result = {'keys':list(base), 'parameters':parameters, 'cases':{}}
groups = {}
for k,b in base.items():
    groups.setdefault(hashlib.sha256(b.tobytes()).hexdigest(),[]).append(k)
    m=structures[k]['metal']; y,x=np.where(m); w=metal[k]
    result['cases'][k]={'base':stats(b),'wmetal':stats(w),'mask':stats(m),
       'mask_pixels':int(m.sum()),'mask_bbox_row_col_inclusive':[int(y.min()),int(y.max()),int(x.min()),int(x.max())],
       'base_in_mask_median':float(np.median(b[m])), 'wmetal_in_mask_median':float(np.median(w[m])),
       'fraction_mask_over_2000':float(np.mean(w[m]>2000)),
       'structure_fields':list(structures[k]),
       'high_density_overlap_identity':float(np.mean(w[m]>2000)),
       'high_density_overlap_transpose':float(np.mean(w.T[m]>2000)),
       'high_density_overlap_flipud':float(np.mean(w[::-1][m]>2000)),
       'high_density_overlap_fliplr':float(np.mean(w[:,::-1][m]>2000))}
result['exact_base_groups']=list(groups.values())
raw=np.fromfile(E/'29.metalart.img_512x512x1.raw',dtype='<f4').reshape(512,512)
sino=np.fromfile(E/'29.metalart.sino_900x1000.raw',dtype='<f4').reshape(1000,1,900)
submission=np.fromfile(E/'AAPM_datachallenge/scoring/submission/01.raw',dtype='<f4').reshape(512,512)
result['box29']={'image':stats(raw),'sinogram':stats(sino),
                 'equals_wmetal29':bool(np.array_equal(raw,metal['29'])),
                 'max_abs_diff_wmetal29':float(np.max(np.abs(raw-metal['29'])))}
result['submission01']={'stats':stats(submission),'equals_base':bool(np.array_equal(submission,base['01'])),
                        'equals_wmetal':bool(np.array_equal(submission,metal['01']))}
(E/'sample_audit.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
try:
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axs=plt.subplots(1,3,figsize=(12,4))
    for ax,a,title in zip(axs,[base['29'],raw,raw-base['29']],['base 29 (HU)','Box metal-artifact 29 (HU)','Difference (HU)']):
        im=ax.imshow(a,cmap='gray',vmin=-160 if title!='Difference (HU)' else -300,vmax=240 if title!='Difference (HU)' else 300)
        ax.contour(structures['29']['metal'],levels=[.5],colors=['red'],linewidths=.6)
        ax.set_title(title);ax.set_xlabel('column');ax.set_ylabel('row')
    fig.tight_layout();fig.savefig(E/'case29_overlay.png',dpi=150);plt.close(fig)
except ImportError:
    from PIL import Image, ImageDraw
    canvas=Image.new('RGB',(1536,550),'white')
    draw=ImageDraw.Draw(canvas)
    m=structures['29']['metal']
    edge=m & ~(np.roll(m,1,0)&np.roll(m,-1,0)&np.roll(m,1,1)&np.roll(m,-1,1))
    for i,(a,title) in enumerate([(base['29'],'base 29 HU'),(raw,'Box 29 HU'),(raw-base['29'],'difference HU')]):
        lo,hi=(-160,240) if i<2 else (-300,300)
        gray=np.uint8(np.clip((a-lo)/(hi-lo),0,1)*255)
        rgb=np.repeat(gray[:,:,None],3,axis=2);rgb[edge]=[255,0,0]
        canvas.paste(Image.fromarray(rgb),(512*i,38));draw.text((512*i+8,8),title+'; red=metal mask',fill='black')
    canvas.save(E/'case29_overlay.png')
print(json.dumps({k:result[k] for k in ['exact_base_groups','box29','submission01']},indent=2))
print('case29',json.dumps(result['cases']['29'],indent=2))
