"""Interpretable single-slice CT descriptors, experimental V2.

No neural-network training; not a clinically validated severity model.
Missing measurements are NaN plus explicit group availability, never clean zeros.
V1 remains in embedding.py. V2 requires its own independent reference library.
"""
from dataclasses import dataclass, field, asdict
import argparse
import hashlib
import json
import numpy as np
from scipy import ndimage as ndi
import embedding as v1

VERSION = '2.1.0-experimental'
GROUPS = v1.GROUPS
CONTEXT_NAMES = (*v1.NAMES[:9], 'metal_context_rms', 'metal_bright_q95',
         'metal_dark_q95', *v1.NAMES[12:])
NAMES = v1.NAMES


@dataclass(frozen=True)
class Config:
    metal_descriptor: str = 'legacy'
    metal_seed_hu: float = 4500.
    metal_grow_hu: float = 2500.
    metal_min_area_mm2: float = 1.
    metal_near_mm: float = 3.
    metal_far_mm: float = 60.
    fine_sigma_mm: float = 1.
    coarse_sigma_mm: float = 8.
    min_context_area_mm2: float = 100.

    def __post_init__(self):
        if self.metal_descriptor not in ('legacy','context'):
            raise ValueError('metal_descriptor must be legacy or context')
        if not all(np.isfinite([v for k,v in asdict(self).items() if k!='metal_descriptor'])):
            raise ValueError('Config must be finite')
        if not (0 < self.metal_grow_hu < self.metal_seed_hu and
                2 < self.metal_near_mm < self.metal_far_mm and
                0 < self.fine_sigma_mm < self.coarse_sigma_mm and
                self.metal_min_area_mm2 > 0 and self.min_context_area_mm2 > 0):
            raise ValueError('Invalid physical-scale configuration')

    @property
    def model_id(self):
        return VERSION + ':' + hashlib.sha256(json.dumps(asdict(self),sort_keys=True).encode()).hexdigest()[:16]


@dataclass
class Encoding:
    values: np.ndarray
    valid: np.ndarray  # five group flags, not features
    reasons: dict
    metadata: dict
    model_id: str
    protocol: str
    anchor_state: str
    mask_source: str
    calibrated: bool = False
    reference_id: str | None = None

    def __post_init__(self):
        self.values=np.asarray(self.values,dtype=float).copy()
        self.valid=np.asarray(self.valid,dtype=bool).copy()
        if self.values.shape!=(15,) or self.valid.shape!=(5,):
            raise ValueError('Expected 15 values and 5 availability flags')
        available=np.repeat(self.valid,3)
        if not np.isfinite(self.values[available]).all():
            raise ValueError('Available features must be finite')
        if not self.calibrated and (self.values[available]<0).any():
            raise ValueError('Raw measurements must be nonnegative')
        if not np.isnan(self.values[~available]).all():
            raise ValueError('Unavailable features must be NaN, never zero')

    def to_dict(self):
        names=CONTEXT_NAMES if self.metadata.get('metal_descriptor')=='context' else NAMES
        return dict(version=VERSION,model_id=self.model_id,protocol=self.protocol,
            anchor_state=self.anchor_state,mask_source=self.mask_source,calibrated=self.calibrated,reference_id=self.reference_id,
            features={n:float(x) if np.isfinite(x) else None for n,x in zip(names,self.values)},
            available=dict(zip(GROUPS,self.valid.tolist())),reasons=self.reasons,metadata=self.metadata)


def _body(image,spacing):
    labels,n=ndi.label(image>-600)
    if not n:return np.zeros(image.shape,bool)
    sizes=np.bincount(labels.ravel());sizes[0]=0
    mask=labels==sizes.argmax()
    # Padding prevents closing from deleting a body at the image border.
    pad=int(np.ceil(5/spacing.min()))+2
    mask=np.pad(mask,pad)
    mask=ndi.binary_closing(mask,iterations=max(1,int(np.ceil(2/spacing.max()))))
    mask=ndi.binary_fill_holes(mask)[pad:-pad,pad:-pad]
    return mask


def _candidate_mask(image,spacing,cfg):
    labels,n=ndi.label(image>cfg.metal_grow_hu)
    if not n:return np.zeros(image.shape,bool)
    seeds=np.unique(labels[image>cfg.metal_seed_hu]);seeds=seeds[seeds>0]
    size=np.bincount(labels.ravel())*spacing.prod()
    selected=seeds[size[seeds]>=cfg.metal_min_area_mm2]
    return np.isin(labels,selected)


def _motion(image,spacing,excluded):
    smooth=ndi.gaussian_filter(image.clip(-1000,1200),.65/spacing)
    grad=np.array(np.gradient(smooth,*spacing));mag=np.hypot(*grad)
    pos=np.array(np.nonzero((mag>120)&~excluded))
    if pos.shape[1]==0:raise ValueError('insufficient_nonmetal_edges')
    normal=grad[:,pos[0],pos[1]]/mag[tuple(pos)];step=normal/spacing[:,None]
    inside=np.all((pos>=5*abs(step))&(pos+5*abs(step)<=np.array(image.shape)[:,None]-1),axis=0)
    pos,normal,step=pos[:,inside],normal[:,inside],step[:,inside]
    def profile(offset):
        return sum(v*ndi.map_coordinates(g,pos+offset*step,order=1) for v,g in zip(normal,grad))
    peak=profile(0);keep=(peak>=profile(-1))&(peak>profile(1))
    if keep.sum()<25:raise ValueError('insufficient_nonmetal_edges')
    traces=np.array([[profile(sign*d)[keep] for d in (2,3,4,5)] for sign in (-1,1)])
    traces=np.clip(traces/peak[keep],-1,1)
    wing=np.abs(traces).mean(axis=1).max(axis=0);echo=traces[:,1:].max(axis=(0,1)).clip(0)
    return np.array([*np.quantile(wing,[.75,.90]),np.quantile(echo,.90)]),int(keep.sum())


def encode(hu,spacing,center=None,*,protocol='unspecified',metal_mask=None,config=None):
    """Return Encoding. A supplied mask must be independent and image-aligned.

    protocol identifies a caller-defined anatomy/acquisition stratum. 'unspecified'
    is allowed for raw exploration, but prohibited in reference calibration.
    """
    cfg=config or Config();image=np.asarray(hu,dtype=float);sp=np.asarray(spacing,dtype=float)
    if image.ndim!=2 or min(image.shape)<16 or not np.isfinite(image).all():
        raise ValueError('Supply one finite 2D HU slice, each side >=16 pixels')
    if sp.shape!=(2,) or not np.all(np.isfinite(sp)&(sp>=.2)&(sp<=1.5)):
        raise ValueError('Expected spacings in [0.2,1.5] mm')
    assumed=center is None
    center=(np.array(image.shape)-1)/2 if assumed else np.asarray(center,dtype=float)
    if center.shape!=(2,) or not np.all(np.isfinite(center)&(center>=0)&(center<image.shape)):
        raise ValueError('Invalid rotation center')
    if not isinstance(protocol,str) or not protocol.strip():raise ValueError('protocol must be a nonempty string')
    if metal_mask is not None:
        metal=np.asarray(metal_mask)
        if metal.shape!=image.shape or metal.dtype!=bool:raise ValueError('metal_mask must be aligned boolean array')
        metal=metal.copy();source='external'
    else:metal=_candidate_mask(image,sp,cfg);source='automatic_hysteresis'
    legacy_anchor_mask=metal if metal_mask is not None else image>2000
    if cfg.metal_descriptor=='legacy' and metal_mask is None:source='automatic_2000HU'
    body=_body(image,sp);area=float(sp.prod())
    distance=ndi.distance_transform_edt(~metal,sampling=sp) if metal.any() else np.full(image.shape,np.inf)
    raw=np.full(15,np.nan);valid=np.zeros(5,bool);reasons={}
    meta=dict(center_row_col=center.tolist(),center_assumed=assumed,
        metal_descriptor=cfg.metal_descriptor,
        spacing_mm=sp.tolist(),body_area_mm2=float(body.sum()*area),
        candidate_area_mm2=float(metal.sum()*area),candidate_components=int(ndi.label(metal)[1]),
        high_density_outside_candidates=int(np.sum((image>2000)&~metal)),
        legacy_anchor_pixels=int(legacy_anchor_mask.sum()),
        cautions=['Candidate mask is not a confirmed implant segmentation.'])
    if assumed:meta['cautions'].append('Ring center assumes an uncropped centered reconstruction.')
    def assign(group,operation):
        try:
            value=np.asarray(operation(),float)
            if value.shape!=(3,) or not np.isfinite(value).all() or (value<0).any():
                raise ValueError('invalid_group_measurement')
            raw[group*3:group*3+3]=value;valid[group]=True
        except ValueError as exc:reasons[GROUPS[group]]=str(exc)

    anchored=[]
    tissue=(image>-200)&(image<250)
    support=ndi.distance_transform_edt(np.pad(tissue,1),sampling=sp)[1:-1,1:-1]>2
    meta['soft_support_mm2']=float(support.sum()*area)
    if meta['soft_support_mm2']>=600:
        smooth=ndi.gaussian_filter(image.clip(-200,250),.75/sp)
        high=image-smooth;vals=high[support]
        mad=1.4826*np.median(abs(vals-np.median(vals)))
        size=2*np.rint(2/sp).astype(int)+1
        local=np.sqrt(ndi.uniform_filter((high*support)**2,size).clip(0))
        interior=ndi.uniform_filter(support.astype(float),size)>.95
        def noise():
            if interior.sum()<50:raise ValueError('insufficient_noise_windows')
            return [mad,*np.quantile(local[interior],[.25,.5])]
        assign(0,noise)
        def blur(arr):return ndi.gaussian_filter(arr,3/sp)[support]
        band=(smooth[support]-blur(smooth*support)/blur(support.astype(float))).clip(-100,100)
        bg=1.4826*np.median(abs(band-np.median(band)))
        y,x=(np.nonzero(support)-center[:,None])*sp[:,None]
        def streak():
            lines=[]
            my,mx=(np.nonzero(legacy_anchor_mask)-center[:,None])*sp[:,None]
            for theta in np.deg2rad(np.arange(0,180,2)):
                d=np.rint(x*np.cos(theta)+y*np.sin(theta)).astype(int)
                contrast=v1._contrasts(d-d.min(),band,32/area);lines.append(contrast)
                if mx.size:
                    index=np.unique(np.rint(mx*np.cos(theta)+my*np.sin(theta)).astype(int))-d.min()-2
                    index=index[(index>=0)&(index<len(contrast))]
                    anchored.extend(contrast[index].tolist())
            return v1._summary(np.concatenate(lines),bg)
        assign(1,streak)
        radial=v1._rings(x,y,vals,area)
        meta['ring_valid_radii']=int(np.isfinite(radial).sum())
        assign(2,lambda:v1._summary(radial,mad))
    else:
        for group in GROUPS[:3]:reasons[group]='insufficient_soft_tissue'

    def metal_context():
        if not metal.any():raise ValueError('no_high_confidence_metal_candidate')
        roi=body&(distance>cfg.metal_near_mm)&(distance<=cfg.metal_far_mm)
        # Exclude high-density cores before filtering, not just before statistics.
        weights=(body&(distance>2)).astype(float)
        def normalized(sigma):
            denominator=ndi.gaussian_filter(weights,sigma/sp)
            numerator=ndi.gaussian_filter(image.clip(-1000,3000)*weights,sigma/sp)
            return numerator/np.maximum(denominator,1e-12),denominator
        fine,df=normalized(cfg.fine_sigma_mm);coarse,dc=normalized(cfg.coarse_sigma_mm)
        roi&=(df>.2)&(dc>.2)
        meta['metal_context_mm2']=float(roi.sum()*area)
        if roi.sum()*area<cfg.min_context_area_mm2:raise ValueError('insufficient_metal_context')
        residual=(fine-coarse)[roi]
        meta['context_input_clipped_fraction']=float(np.mean((image[roi]<-1000)|(image[roi]>3000)))
        return [np.sqrt(np.mean(residual**2)),np.quantile(residual.clip(0),.95),np.quantile((-residual).clip(0),.95)]
    def legacy_metal():
        if np.isfinite(anchored).sum()<3:raise ValueError('insufficient_dense_anchored_tracks')
        return v1._summary(np.array(anchored),bg)
    assign(3,metal_context if cfg.metal_descriptor=='context' else legacy_metal)
    def motion():
        value,n=_motion(image,sp,(distance<=5)|~body);meta['motion_edge_count']=n;return value
    assign(4,motion)
    anchor_present=metal.any() if cfg.metal_descriptor=='context' else legacy_anchor_mask.any()
    return Encoding(raw,valid,reasons,meta,cfg.model_id,protocol,
        'candidate_present' if anchor_present else 'no_candidate',source)


@dataclass
class Reference:
    model_id: str
    profiles: dict = field(default_factory=dict)
    min_count: int = 10

    @property
    def reference_id(self):
        digest=hashlib.sha256(self.model_id.encode())
        for key,profile in sorted(self.profiles.items()):
            digest.update(json.dumps(key).encode())
            for name in ('median','scale','valid','counts'):
                digest.update(np.asarray(profile[name],dtype='<f8').tobytes())
        return digest.hexdigest()


def _key(e):return (e.protocol,e.anchor_state,e.mask_source)


def calibrate(references,*,patient_ids,min_count=10):
    refs=list(references)
    patient_ids=list(patient_ids)
    if len(patient_ids)!=len(refs) or any(not isinstance(p,str) or not p.strip() for p in patient_ids):
        raise ValueError('One trustworthy nonempty patient/group ID per reference is required')
    if not isinstance(min_count,int) or isinstance(min_count,bool) or min_count<10:
        raise ValueError('At least 10 independent references per available group are required')
    if not refs:raise ValueError('No reference data')
    model=refs[0].model_id
    if any(e.calibrated or e.model_id!=model or e.protocol=='unspecified' for e in refs):
        raise ValueError('Use raw V2 references with matched model and explicit protocol')
    result=Reference(model,min_count=min_count)
    for key in sorted({_key(e) for e in refs}):
        group_refs=[(pid,e) for pid,e in zip(patient_ids,refs) if _key(e)==key]
        med=np.full(15,np.nan);scale=np.full(15,np.nan);available=np.zeros(5,bool);counts=[]
        for i in range(5):
            # One median log-feature row per patient, regardless of slice count.
            patients=sorted({pid for pid,e in group_refs if e.valid[i]})
            x=[np.median([np.log1p(e.values[i*3:i*3+3]) for pid,e in group_refs if pid==patient and e.valid[i]],axis=0) for patient in patients]
            counts.append(len(x))
            if len(x)<min_count:continue
            x=np.asarray(x);m=np.median(x,axis=0)
            med[i*3:i*3+3]=m;scale[i*3:i*3+3]=np.maximum(1.4826*np.median(abs(x-m),axis=0),.05)
            available[i]=True
        result.profiles[key]=dict(median=med,scale=scale,valid=available,counts=counts)
    return result


def embed(raw,reference):
    if raw.calibrated or raw.model_id!=reference.model_id:raise ValueError('Raw model/reference mismatch')
    profile=reference.profiles.get(_key(raw));z=np.full(15,np.nan);valid=np.zeros(5,bool)
    reasons=dict(raw.reasons)
    if profile is not None:
        valid=raw.valid&profile['valid'];idx=np.repeat(valid,3)
        z[idx]=(np.log1p(raw.values[idx])-profile['median'][idx])/profile['scale'][idx]
    for i,g in enumerate(GROUPS):
        if raw.valid[i] and not valid[i]:reasons[g]='missing_matched_reference_group'
    return Encoding(z,valid,reasons,dict(raw.metadata),raw.model_id,raw.protocol,raw.anchor_state,raw.mask_source,True,reference.reference_id)


def scores(vector):
    if not vector.calibrated:raise ValueError('Scores require an independently calibrated encoding')
    return {g:float(max(0,np.median(vector.values[i*3:i*3+3]))) if vector.valid[i] else None for i,g in enumerate(GROUPS)}


def retrieve(query,gallery,*,query_patient_id,gallery_patient_ids,k=5,groups=None,min_groups=3):
    """One fixed common subspace per call, one result per other patient.

    Caller is responsible for trustworthy patient/projection-family IDs. Availability
    is not a feature. Similarities from different calls/subspaces are not comparable.
    """
    gallery=list(gallery);ids=list(gallery_patient_ids)
    if not query_patient_id or len(ids)!=len(gallery) or any(not x for x in ids):
        raise ValueError('Trustworthy patient/group IDs are required')
    if not query.calibrated or any(not e.calibrated for e in gallery):raise ValueError('Calibrated V2 vectors required')
    if not query.reference_id:raise ValueError('Query calibration fingerprint required')
    if not isinstance(k,int) or isinstance(k,bool) or k<1 or not isinstance(min_groups,int) or isinstance(min_groups,bool) or not 1<=min_groups<=5:
        raise ValueError('Invalid k/min_groups')
    eligible=[];excluded={}
    for i,e in enumerate(gallery):
        if ids[i]==query_patient_id:excluded[i]='same_patient';continue
        if e.reference_id!=query.reference_id:excluded[i]='incompatible_calibration';continue
        if e.model_id!=query.model_id or _key(e)!=_key(query):excluded[i]='incompatible_stratum';continue
        eligible.append(i)
    if not eligible:raise ValueError('No independent compatible gallery candidates')
    if groups is None:
        common=query.valid.copy()
        for i in eligible:common&=gallery[i].valid
    else:
        if not groups or len(set(groups))!=len(groups) or any(g not in GROUPS for g in groups):raise ValueError('Invalid groups')
        common=np.array([g in groups for g in GROUPS])
        if not np.all(query.valid[common]):raise ValueError('Query lacks requested groups')
        retained=[]
        for i in eligible:
            if np.all(gallery[i].valid[common]):retained.append(i)
            else:excluded[i]='missing_requested_groups'
        eligible=retained
    if common.sum()<min_groups:raise ValueError('Too few common groups for comparable retrieval')
    idx=np.repeat(common,3);q=query.values[idx];qnorm=np.linalg.norm(q)
    if qnorm==0:raise ValueError('Zero query norm')
    candidates=[]
    for i in eligible:
        v=gallery[i].values[idx];norm=np.linalg.norm(v)
        if norm==0:excluded[i]='zero_gallery_norm';continue
        candidates.append((i,float(np.clip(q@v/(qnorm*norm),-1,1))))
    candidates.sort(key=lambda item:(-item[1],item[0]));seen=set();selected=[]
    for i,similarity in candidates:
        if ids[i] in seen:excluded[i]='duplicate_patient';continue
        seen.add(ids[i]);selected.append((i,similarity))
    if not selected:raise ValueError('No nonzero independent gallery candidates')
    return dict(indices=[i for i,_ in selected[:k]],similarities=[v for _,v in selected[:k]],
        groups=[g for i,g in enumerate(GROUPS) if common[i]],excluded=excluded,
        returned=min(k,len(selected)),eligible_unique_patients=len(selected))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dicom');parser.add_argument('--protocol',default='unspecified')
    parser.add_argument('--center',type=float,nargs=2,metavar=('ROW','COL'))
    parser.add_argument('--metal-descriptor',choices=['legacy','context'],default='legacy')
    args=parser.parse_args()
    result=encode(*v1.read_ct(args.dicom),center=args.center,protocol=args.protocol,config=Config(metal_descriptor=args.metal_descriptor))
    print(json.dumps(result.to_dict(),ensure_ascii=False,allow_nan=False,indent=2))
