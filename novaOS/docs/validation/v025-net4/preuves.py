# SPDX-License-Identifier: MIT
"""Relire les huit démarrages archivés. Aucun accès aux magasins ni au matériel."""
from hashlib import sha256
import json
from pathlib import Path
import statistics
import subprocess
import sys

REV = "199cbd43cd7ff8dd911dd3fbd2a86d2a7c7fda44"
HERE = Path(__file__).resolve().parent
V = HERE.parents[2] / "tests/vtd_natif"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def q35(folder):
    end=read(folder/'retrait.json')
    c=read(folder/'controle.json')
    j=c['ovmf']
    x,y=j['avant'],j['apres']
    require(end['copie_supprimee'] and end['verrou_libere'] and c['verrou_libere'] and not end['avant_ouverture'],'retrait Q35')
    entry,=end['controles']
    require(entry['essai']=='isolation' and entry['bases_verifiees'],'profil Q35')
    require(end['original']==x['fichier']==entry['avant'] and entry['apres']==y['fichier'],'chaîne Q35')
    require(x['bases']==y['bases']==end['bases'] and set(end['bases'])=={'CustomMode','SecureBootEnable','PK','KEK','db','dbx'},'bases Q35')
    allowed=dict(certdb='04000000',VendorKeysNv='01')
    require(x['exceptions']=={} and y['exceptions']==entry['initialisations']==allowed,'variables Q35')
    return j


def arm(folder):
    j=read(folder/'controle.json')
    require(j['retrait'] and j['avant']==j['apres'] and j['verrou']['liberation'],'retrait Arm')
    x,y=(j['controle'][k]['bases'] for k in ('avant','apres'))
    require(x==y==dict.fromkeys(('PK','KEK','db','dbx'),'absente'),'bases Arm')
    return j


def trial(folder, machine, ram, profile, receipt):
    arm64 = machine == 'arm'
    d = folder / machine
    j = arm(d) if arm64 else q35(d)
    builds = [json.loads(s) for s in (folder/'build').read_text().splitlines()
              if s.startswith('{"acteur.elf":')]
    require(len(builds)==2, 'deux constructions')
    build = builds[int(arm64)]
    require(build['.novacoreutils.json']==receipt, 'construction')
    if arm64:
        require(j['revision']==REV and j['recu']==receipt and
                j['acteur']==build['acteur.elf'] and j['kernel']==build['novaos'], 'Arm')
        image = j['cd']
    else:
        meta = read(d/'entrees.json')
        require(meta['revision']==REV and all(meta[k]==v for k,v in build.items()), 'Q35')
        image = meta['image']
    cmd = j['commande']
    target = 'virt,gic-version=2' if arm64 else 'q35,accel=tcg,smm=on,sata=off'
    for k,v in [('-m',str(ram)),('-smp','1'),('-nic','none'),('-machine',target),
                ('-cpu','cortex-a72' if arm64 else 'max,-x2apic')]:
        require(cmd.count(k)==1 and cmd[cmd.index(k)+1]==v,k)
    require('-icount' not in cmd and (not arm64 or cmd[cmd.index('-accel')+1]=='tcg'),'TCG')
    serial = d/'serie.log'
    result = json.loads(subprocess.check_output([sys.executable,'-B',V/f'isolation_{machine}.py','relire',serial]))
    require(result==j['resultat'],'verdict relu')
    bail = [s for s in serial.read_bytes().splitlines(keepends=True) if s.startswith(b'BAIL ')]
    expected = read(HERE.parent/'v025-pcie-voisins/isolation.json')[machine]['bail_sha256']
    require(len(bail)==1771 and sha256(b''.join(bail)).hexdigest()==expected,'BAIL')
    cycles = result[profile]
    robust = profile=='net4'
    require(len(cycles)==dict(net4=10,net3=4,net2=2)[profile],'effectif')
    summary = []
    ticks = []
    for i,c in enumerate(cycles):
        g = 10+i
        loss = int(g in (12,13,16,17))
        require((c['profil'],c['niveau'])==
                ('ALX' if g%2 else 'TGP','EL0' if arm64 else 'Ring3'),'groupe')
        require([c[k] for k in ('tx','rx','octets_tx','octets_rx')]==[410,404,71434,71066],'comptes')
        require(c['dialogue_sha256']=='519f6401499f225b0bb550018737d636512eb542564823bb99d81e86c0f5ca8c'
                and c['concordance_charge']=='e284698f63254f24','dialogue')
        line = {k:c[k] for k in ('profil','processus','pages')}
        if profile!='net2':
            require(c['generation']==g and c['tx_du']==c['rx_du']==loss
                    and c['cadre']==('retenu' if loss else 'rendu'),'dettes')
            line.update({k:c[k] for k in ('generation','cadre','tx_du','rx_du')})
        if robust:
            require(c['sortie_imposee']==bool(loss) and c['reprise_de']==
                    (g-2 if g in (14,15,18,19) else None),'cycle')
            line.update({k:c[k] for k in ('tas','retenus_total','sortie_imposee','reprise_de')})
        if g%2 and not arm64:
            times = [m['ticks'] for m in c['mesures'] if m['utile']==256]
            require(len(times)==3 and min(times)>0,'durées')
            ticks.extend(times)
        summary.append(line)
    out = dict(profile=profile,machine=machine,MiB=ram,build=build,image=image,
               serial=digest(serial),bail=expected,cycles=summary)
    for name in ('contre','negatifs'):
        count = 30 if name=='negatifs' else dict(net4=783,net3=166,net2=71)[profile]
        line = (d/name).read_text().rstrip().splitlines()[-1]
        require(line.split()[-3:]==[str(count),'altérations','refusées'],'contre-épreuves')
        out[name]=count
    if ticks:
        m=statistics.median(ticks)
        out['ALX_256']=dict(ticks=ticks,median=m,mad=statistics.median(abs(t-m) for t in ticks))
    return out


def main(z):
    receipt = digest(z/'f/tech.json')
    require(read(z/'f/tech.json')['novaOS']==REV,'version')
    runs=[]
    for group,ram,profile in [('f',384,'net4'),('fg',4096,'net4'),('f3',384,'net3'),('f2',384,'net2')]:
        require(digest(z/group/'tech.json')==receipt,'reçu commun')
        for machine in ('q35','arm'):
            runs.append(trial(z/group,machine,ram,profile,receipt))
    for i in range(2):
        require(runs[i]['build']==runs[i+2]['build'],'mêmes binaires aux deux tailles')
    print(json.dumps(dict(revision=REV,receipt=receipt,runs=runs),indent=2,ensure_ascii=False))


if __name__=='__main__':
    main(Path(sys.argv[1]))
