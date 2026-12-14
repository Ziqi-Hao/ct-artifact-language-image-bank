from common import *
pmids=[]
lookup={}
for a in articles:
 m=re.search(r'pubmed.ncbi.nlm.nih.gov/(\d+)',a['url'])
 if m:pmids.append(m[1])
 elif a['id'] not in [34,35,42,43,151,152,153,154,155]:lookup[a['doi'].lower()]=a
q=' OR '.join('"'+x+'"[doi]' for x in lookup)
s=eutils('esearch',dict(db='pubmed',term=q,retmax=100))
pmids+= [e.text for e in ET.fromstring(s).findall('.//IdList/Id')]
pmids+=['9371218','39101954','40640444','38923797','36484886','33735270','34660678','36239330','26872262','41088536']
allrec={}
for i in range(0,len(pmids),30):
 rec=ET.fromstring(eutils('efetch',dict(db='pubmed',id=','.join(pmids[i:i+30]),retmode='xml')))
 for x in rec.findall('PubmedArticle'):
  def el(key):return ''.join(x.find('.//'+key).itertext()) if x.find('.//'+key) is not None else ''
  pm,doi,pmc=el('PMID'),el('ArticleId[@IdType="doi"]'),el('ArticleId[@IdType="pmc"]')
  for a in articles:
   if (doi and a['doi'].lower()==doi.lower()) or a.get('pmid')==pm or ('/'+pm+'/')in a['url'] or (pmc and pmc in a['url']):
    k=str(a['id'])
    ids[k]=dict(pmid=pm,pmc=pmc,pm_doi=doi,pm_title=el('ArticleTitle'))
    allrec[k]=[dict(section=y.get('Label',''),text=' '.join(''.join(y.itertext()).split())) for y in x.findall('.//Article/Abstract/AbstractText')]
    break
 print(len(allrec))
for a in articles:
 k=str(a['id'])
 if k not in ids:
  pmc=re.search(r'PMC\d+',a['url']);ids[k]=dict(pmid=a.get('pmid',''),pmc=a.get('pmc') or (pmc[0] if pmc else ''))
write(base/'ids.json',ids);write(cache/'abs.json',allrec)
print('no abs',[k for k in ids if not allrec.get(k)],'pmc',sum(bool(x['pmc'])for x in ids.values()))
