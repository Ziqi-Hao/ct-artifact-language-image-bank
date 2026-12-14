from acquire import *
ab=js(cache/'abs.json');ab['137']=js(cache/'extra_abs.json')
book={int(q['filename'][:2]):q for q in js(root/'books/manifest.json')}
def plain(t):return ' '.join(t.split())
def pg(p,n):
 with fitz.open(p) as d:
  return plain(re.sub(r'(?<=[a-z])-\s*\n(?=[a-z])','',unicodedata.normalize('NFKC',d[n-1].get_text())))
def pick(i):
 parts=ab[str(i)]
 pairs=[]
 for j,sec in enumerate(parts,1):
  t=plain(sec['text'])
  for si,line in enumerate(re.split(r'(?<=[.!?])\s+(?=[A-Z])',t)):
   line=line.strip()
   if len(line)<32:continue
   keywords=r'arte?i?facts?|artifacts?|motion|noise|ring|truncation|beam.hardening|photon|streak|contrast|metal|blurring|visibility|MAR|observer|image quality|interpretability|diagnostic|detection|dose|denoising|partial.volume|texture|volume averaging|sampling|FOV|windmill|helical|cardiac|breath|swallowing|low.dose|perceptual|readers|image reconstruction|detectability|quality assessment|diagnosability|classification|degradation|perception|radiology|language|negation|uncertainty|factual|retrieval|embeddings?|reports?|entities|natural language|sentence|RadLex|relation extraction|vision.language|dataset|lexicon|annotation'
   choices=[line]
   if len(line.split())>24:
    choices+=re.split(r'[;:] |, (?=(?:and |but |whereas |while |which |including |or |using |with |the |we |an? |to |for ))',line)
   for m,raw in enumerate(choices):
    if not raw or len(raw)<33:continue
    w=raw.split()
    text=' '.join(w[:23]) if len(w)>24 else raw
    if text not in t:continue
    matches=set(re.findall(r'\b(?:'+keywords+r')\b',text.lower(),re.I))
    score=min(3,len(matches))*3+(3 if len(w)<25 else -4)+(2 if m==0 else 0)+(.6 if 10<=len(w)<=23 else -1)-j*.55-si*.25
    if (not matches)or re.search(r'\b(p\s*[<=>]|anova|mean ±|standard deviation of|interquartile|respectively|significantly|copyright|patient age|retrospective study included|consecutively|multivariate)\b',text,re.I):score-=4
    if re.search(r'^(to (evaluate|investigate|quantify|compare|study|assess|test)|we (present|developed|propose)|this (study|paper))',text,re.I):score+=2
    pairs.append((score,text.rstrip(' ,:;'),j))
 if not pairs:raise ValueError(i)
 return max(pairs)[1]
def get(i):
 a=refs[i-1]; url=a['url'];local='';note=''
 if i in [7,36,30,43,48]:
  quote,loc,scope,url={
   7:('Sagittal CT image of posterior lumbar spinal fusion with the MAR technique applied shows lucency surrounding the L5 pedicle screw','图 2A 图注，比较同一图的 B 图','在线正文','https://pmc.ncbi.nlm.nih.gov/articles/PMC6975108/'),
   36:('“Streak” artifacts of venous origin','方法，伪影分类第 2 项','在线正文','https://pmc.ncbi.nlm.nih.gov/articles/PMC8051452/'),
   30:('a vision-language model (VLM) based pipeline that detects CT artefacts','IEEE Xplore · Abstract，In this study 句','在线摘要',url),
   43:('第三代CT 图像常见伪影产生因素和矫正技术','期刊 PDF 第 1 页，中文摘要','在线摘要',url),
   48:('Quality Control for Computed Tomography Scanners','Elsevier · 目录第 21 章标题','在线目录',url)}[i]
 elif i in book:
  f=book[i];local='books/'+f['filename'];url=f['source']
  n,quote,section={44:(5,'“artifacts”译成“伪像”不译成“伪影”','译者序，译名说明'),45:(3,'CT 常见伪影及处理方法','目录第五节'),46:(6,'CT 图像质量的评价方法','目录第一节'),47:(316,'small high density object appear as a larger lower density object','印刷页 289，11.6.4'),49:(15,'Noise power spectrum (NPS) at defined noise levels','NPS 项'),50:(34,'Example of ring artefacts in a water filled phantom.','印刷页 18，图 11'),51:(4,'本标准不适用于锥形束CT','印刷页 1，范围')}[i]
  loc=f'PDF 第 {n} 页，'+section;scope='试读内页' if i==44 else '试读目录' if i in (45,46) else '报告正文' if i>48 else '教材正文'
  assert norm(quote) in norm(pg(out/local if (out/local).exists() else root/local,n)),(i,quote)
 elif i in [8,37]:
  quote,loc={8:('Moderate streak artifact, interfering with the depiction of adjacent structures','表 1，条纹评分 2 分'),37:('motion artifacts in the pharynx together with clear, artifact-free images of the spine at the same level','方法，吞咽判据，图 4、5 前')}[i]
  local='papers/'+label(i)+'.xml';scope='XML 正文';url='https://pmc.ncbi.nlm.nih.gov/articles/'+ids[str(i)]['pmc']+'/'
  assert quote in plain(' '.join(ET.parse(out/local).getroot().itertext()))
 elif i==136:
  local='papers/R136.pdf';scope='预印本摘要';loc='arXiv 2604.13021 · PDF 第 1 页，Abstract'
  url='https://arxiv.org/pdf/2604.13021'
  quote='the two aggregators emphasize different properties of the learned representation'
  assert quote in pg(out/local,1)
 elif i==138:
  local='papers/R138.xml';scope='作者稿摘要';loc='NIHMS2154622 · Abstract，Merlin 训练数据段'
  url='https://pmc.ncbi.nlm.nih.gov/articles/PMC13082451/'
  quote='a 3D VLM that leverages both structured electronic health records (EHR) and unstructured radiology reports for pretraining'
  assert quote in plain(''.join(ET.parse(out/local).find('.//abstract').itertext()))
 elif i==2:
  local='papers/R002.txt';scope='网页摘要';loc='Abstract 首句';quote='Artifacts are commonly encountered in clinical CT and may obscure or simulate pathology.';assert quote in (out/local).read_text(encoding='utf8')
 elif i in (21,34,35,42,151,152,153,154,155):
  local='papers/'+label(i)+'.pdf';scope='PDF 摘要';loc='PDF 第 1 页，Abstract'
  url=next(q['url'] for q in js(apath(i))['files'] if q['file'].endswith('.pdf'))
  quote={21:'Image artefacts in computed tomography (CT) limit the diagnostic quality of the images.',34:'extraction of structured clinical data from unstructured radiology reports',35:'a novel, entity-aware metric, termed as Radiological Report (Text) Evaluation (RaTEScore)',42:'Many practical vision-language applications require models that understand negation',151:'semantically meaningful sentence embeddings that can be compared using cosine-similarity',152:'This paper presents SimCSE, a simple contrastive learning framework that greatly advances the state-of-the-art sentence embeddings.',153:'We present an easy and efficient method to extend existing sentence embedding models to new languages.',154:'a dataset annotated by doctors, performing a natural language inference task (NLI)',155:'to encourage the generation of factually complete and consistent radiology reports'}[i]
  assert quote in pg(out/local,1),(i,quote)
 else:
  quote=chosen.get(i) or pick(i);scope='PubMed 摘要';url='https://pubmed.ncbi.nlm.nih.gov/'+ids[str(i)]['pmid']+'/'
  if i==137:scope='PubMed 附摘要'
  j,s=next((j,s) for j,s in enumerate(ab[str(i)],1) if quote in plain(s['text']))
  st=plain(s['text']).index(quote)+1
  loc=(s['section'] or 'Abstract')+f' · 第 {j} 段，字符 {st}–{st+len(quote)-1}'
  for ext in ['xml','pdf','txt']:
   p=papers/(label(i)+'.'+ext)
   if not p.exists():continue
   if ext=='xml':lines=[plain(''.join(ET.parse(p).find('front').itertext()))]
   elif ext=='pdf':lines=[pg(p,n)for n in [1,2]]
   else:lines=[p.read_text(encoding='utf8')]
   match=next((n for n,t in enumerate(lines,1) if norm(quote)in norm(t)),None)
   if match:
    local='papers/'+p.name;loc+=('；另见 XML 前言区' if ext=='xml' else f'；另见 PDF 第 {match} 页' if ext=='pdf' else '；另见 TXT');break
 assert 0<len(quote.split())<=24 and len(quote)<360,(i,quote)
 return dict(i=i,scope=scope,loc=loc,quote=quote,url=url,local=local)
chosen={39:'limited quality due to other causes like high noise, beam hardening, or metallic artifacts',137:'Thirty-one Merlin-generated reports contained major errors that were not present in the source radiologist reports.'}
chosen.update({3:'this review classifies CT artifacts into ring, metal, motion, and scatter types',12:'Image artifacts and mediastinal and hilar depiction were graded and compared',72:'Motion-impaired CT images can result in limited or suboptimal diagnostic interpretation (with missed or miscalled lesions) and patient recall.',76:'a beam-hardening correction (BHC) method is used to suppress the artifacts induced by bone or other objects of high attenuation',78:'streak artefacts on the urinary tract generated by two contrast agents with a different iodine concentration and osmolarity',148:'All data used to train and validate models should indeed be consistent, standardised, traceable, correctly annotated, and de-identified'})
if __name__=='__main__':
 qs=[get(i)for i in range(1,156)]
 write(base/'quotes.json',qs)
 print(len(qs),'local',sum(bool(q['local'])for q in qs))
 print('cut',[(q['i'],q['quote'][:18],q['quote'][-18:])for q in qs if not q['quote'].endswith('.') and q['scope']=='PubMed 摘要'])
