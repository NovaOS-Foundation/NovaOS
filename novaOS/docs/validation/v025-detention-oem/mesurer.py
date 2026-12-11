# SPDX-License-Identifier: MIT
"""Contrôles des reçus invités, adaptés de la réception précédente."""
from pathlib import Path
import sys,hashlib,json
a=Path(sys.argv[1])
def h(p):return hashlib.sha256((a/p).read_bytes()).hexdigest()
def lire(p):return json.loads((a/p).read_bytes())
def must(v):
 if not v:raise ValueError("preuve")
d=dict(sha256={p:h(p) for p in ['segments.json','produits.json','recu.json','tech-avant.json','temoin82574/resultats.json','resultats-net4.json']},q35={},autres={},magasins={})
for k in ('temoin82574/preuves','smp/q35','net4/q35'):
 r=lire(k+'/retrait.json')
 must(r['copie_supprimee'] and r['verrou_libere'] and not r['avant_ouverture'])
 must({'PK','KEK','db','dbx'}<=r['bases'].keys())
 prev=r['original']
 for c in r['controles']:
  must(c['bases_verifiees'] and c['avant']==prev)
  prev=c['apres']
 d['magasins'][k]=dict(sha256=h(k+'/retrait.json'),controles=len(r['controles']),copie_retiree=True,verrou_libere=True)
for k in ('net4','smp'):
 for isa in ('q35','arm'):
  t=k+'/'+isa
  r=lire(t+'/controle.json')
  if isa=='arm':
   must('liberation' in r['verrou'] and r['retrait'] and r['avant']==r['apres'])
   for phase in ('avant','apres'):must(r['controle'][phase]['bases']=={n:'absente' for n in ('PK','KEK','db','dbx')})
   d['magasins'][t]=dict(sha256=h(t+'/controle.json'),controles=1,copie_retiree=True,verrou_libere=True)
   kernel=r['kernel']
   must(r['recu']==h('recu.json'))
  else:
   e=lire(t+'/entrees.json')
   must(e['.novacoreutils.json']==h('recu.json'))
   kernel=e['NOVAOS.ELF']
  v=dict(elf_charge=kernel,serie=h(t+'/serie.log'))
  if k=='net4':
   t='reprise/'+isa
   v['notifications']=lire(t+'/notifications')
   pages=lire(t+'/pages-valides')
   must(pages['sha256']==v['serie']==v['notifications']['sha256'])
   v['controles']={n:h(t+'/'+n) for n in ('pages-valides','negatifs-valides','contre-valides')}
  else:
   must(kernel==h('candidatBuild/products/'+('arm' if isa=='arm' else 'x86.stripped')))
   v['smp']=r.get('ovmf',r)['resultat']
  d['autres'][t]=v
r=lire('temoin82574/resultats.json')
for k in ('temoin82574/preuves',):
 p=lire(k+'/provenance.json')
 must(p['recu']==h('recu.json') and p['elf']==h('candidatBuild/products/q35'))
 for n in p['images']:
  t=k+'/'+n
  e=lire(t+'/entrees.json')
  must(e['noyau']==h('candidatBuild/products/q35.stripped') and e['image']==p['images'][n])
  d['q35'][n]=dict(profil=e['profil'],image=e['image'],serie=h(t+'/serie.log'),pcap=h(t+'/ethernet.pcap'),controle=h(t+'/controle.json'))
for c in r['cas']:
 n=c['profil']
 d['q35'][n].update(bilan=c['bilan'],lectures=c['lectures'],avis=r['avis'][n])
must(sum(m['controles'] for m in d['magasins'].values())==9)
must(set(d['q35'])=={'multi-msi','multi-msix','multi-reprise','multi-neuf','retard'})
for key, n in [('temoin82574/preuves',5),('net4/q35',1),('smp/q35',1)]:
 must(d['magasins'][key]['controles']==n)
for key in ('smp/arm','smp/q35'):
 v=d['autres'][key]['smp']
 must(v['cpu']==1 and v['tours']==1000 and v['ticks']>=4)
print(json.dumps(d,indent=2,sort_keys=True,ensure_ascii=False))
