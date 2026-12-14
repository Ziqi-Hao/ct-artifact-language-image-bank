"""Reproduce the conditional, phantom-clustered audit in the accompanying report."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from benchmark import *

ref=calibrate([v for i in range(32) for v in phantom(i,False)])
x=np.array([list(phantom(i)) for i in range(2000,2040)])
z=embed(x,ref)
e=scores(z)
s=e.max(2)
a=lambda v: auc(v[:,1:6].ravel(),v[:,[0,6]].ravel())
print("any",a(s),a(z[:,:,0]))
print("dense", (x[:,:,9]>0).sum(0))
for j,g in enumerate(GROUPS):
 print(g,auc(e[:,j+1,j],e[:,6 if j==3 else 0,j]),auc(e[:,j+1,j],np.delete(e[:,:,j],j+1,axis=1).ravel()),"ablation",a(np.delete(e,j,axis=2).max(axis=2)))
rng=np.random.default_rng(402)
idx=rng.integers(40,size=(2000,40))
aa=np.array([a(s[i]) for i in idx])
dd=np.array([a(s[i])-a(z[i,:,0]) for i in idx])
print("CIs",np.quantile(aa,[.025,.975]),np.quantile(dd,[.025,.975]))
gallery=np.array([list(phantom(i))[1:6] for i in range(32,44)]).reshape(-1,15)
for q,gal in [(x,gallery),(z,embed(gallery,ref))]:
 q=q[:,1:6].reshape(-1,15)
 m=(q/np.linalg.norm(q,axis=1,keepdims=True))@(gal/np.linalg.norm(gal,axis=1,keepdims=True)).T
 pred=m.argmax(1)%5
 cm=np.zeros((5,5),int)
 np.add.at(cm,(np.arange(200)%5,pred),1)
 print(cm,cm.trace())
 if q[0,0]==x[0,1,0]: p0=pred.copy()
 else: p1=pred
d=((p1==np.arange(200)%5)*1-(p0==np.arange(200)%5)*1).reshape(40,5)
print("diff",d.mean(),np.quantile(d[idx].mean((1,2)),[.025,.975]))
