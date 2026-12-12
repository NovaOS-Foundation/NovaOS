# SPDX-License-Identifier: MIT
"""Revue hors ligne des points de mesure du 82574L. Ne modifie aucun ELF."""
import hashlib
import json
from pathlib import Path
import re
import runpy
import struct
import subprocess
import sys

lire = runpy.run_path("novaOS/docs/validation/v025-reception-elf/analyser.py")["lire"]
llvm = Path("/opt/homebrew/opt/llvm/bin")
a = Path(sys.argv[1])
t = a.parent / "v025-tardif-1212"
sha = lambda x: hashlib.sha256(x).hexdigest()
appel = {0x5c:0x1571, 0x862:0x1d1a, 0xa31:0x1662, 0x1b9b:0x1d1a,
         0x1bb8:0x1d16, 0x1d0c:0x1662, 0x1fae:0x1571}
fermeture = "83fc3527b6abcbbe9f3783aa7c640a24873c20a388a967eeae3104e0ffe4b814"
symboles = ("nova_start", "nova_vtd_racine_observable", "nova_vtd_etape_commune",
            "nova_vtd_reemploi_observable","nova_vtd_arret_observable","NOVA_VTD_ETAPE",
            "novaos::hardware::physical_dma::port_82574::IRQ",
            "<novaos::hardware::physical_dma::port_82574::Port>::fermer")


def examiner(d, acteur, noyau):
    p, e = d/"82574-candidat.elf",d/"produits/q35"
    k=p.read_bytes()
    assert sha(k)==acteur and sha(e.read_bytes())==noyau
    elf,x,_=lire(p)
    g,r=elf["load"]
    assert g["va"]==elf["entry"]==0x1000000 and g["flags"]==5 and g["filesz"]==31205
    assert r["va"]==0x1008000 and r["flags"]==4 and r["filesz"]==6568
    code=x[g["offset"]:g["offset"]+g["filesz"]]
    adresses=[0x15d2,0x1699,0x16cc,0x173e,0x17a4]
    for pc in adresses:
        assert code[pc:pc+2]==b"\x0f\x05"
    assert code[0x1d16:0x1d18]==b"\x0f\x0b" and sha(code[0x1662:0x174f])==fermeture
    texte=subprocess.check_output([llvm/"llvm-objdump","--no-show-raw-insn","-d",p],text=True)
    instructions={int(m[1],16):m[2].strip() for m in re.finditer(r"^\s*100([\da-f]{4}):[ \t]+(.+)$",texte,re.M)}
    for pc in adresses:assert instructions[pc]=="syscall" and pc+2 in instructions
    for pc,dst in appel.items():
        assert instructions[pc].startswith("je" if pc==0x1bb8 else "callq")
        assert "0x100%04x "%dst in instructions[pc] and dst in instructions
    assert "0x401020" in instructions[0x1bac] and "$0x1," in instructions[0x1bb4]
    assert "0x401058" in instructions[0x157c]
    for pc,c in ((0x15d2,"0x10025"),(0x1699,"0x10040"),(0x16cc,"0x10040"),(0x173e,"0x10025")):
        avant=[s.split("#")[0] for i,s in instructions.items() if pc-22<=i<pc]
        assert any("$"+c+"," in s for s in avant) and any(("$0xb8," if c=="0x10025" else "$0x80,") in s for s in avant)
    for pc,offset,dst in ((0x1644,0x9980,0x7760),(0x167e,0x9970,0x79a0)):
        assert "0x100%04x"%offset in instructions[pc] and dst in instructions
        assert struct.unpack_from("<Q",x,r["offset"]+offset-0x8000)[0]==0x1000000+dst
    nm=subprocess.check_output([llvm/"llvm-nm","-C","--defined-only",e],text=True).splitlines()
    points={}
    for s in symboles:
        z,=[l for l in nm if l.endswith(" "+s)]
        points[s]=z.split()[:2]
    assert not any(l.endswith(" NOVA6A_JOURNAL") for l in nm)
    brut=lire(e)[0]
    dep=lire(d/"produits/q35.stripped")[0]
    for j in (brut,dep):
        el=(e if j is brut else d/"produits/q35.stripped").read_bytes()
        assert el.count(k)==1
        assert sum(el[u["offset"]:u["offset"]+u["filesz"]].count(k) for u in j["load"] if u["flags"]==4)==1
    assert brut["load"]==dep["load"]
    releve={hex(0x1000000+i):s for i,s in instructions.items() if i in appel or
            0x1571<=i<0x17b0 or 0x1b9b<=i<0x1bc0 or 0x1cf0<=i<0x1d1a}
    return code,points,instructions,dict(pilote=acteur, noyau=noyau, symboles=points,
                            plages=[sha(code[i:j]) for i,j in ((0x1500,0x1770),(0x1662,0x174f),(0x1c20,0x1d1a))],
                            temoins=releve)


assert sys.flags.optimize==0
x,ancien,code1,avant=examiner(t,"8f8333da59ddc493f79b73bfff907b7790a2d02cdec305b20074a4ffe85ab692",
                       "ad7cd94b2628374c4fb26d4d8318690102a5ff1db1bd406a6c142e3a8cac6700")
y,nouveau,code2,apres=examiner(a,"ed49a68891716faeaa46d1760b66e423d5895b64c55945b7deaee27483f1fdc7",
                         "c22ea17129763e6a8e0eed3023038060707dfdc0436a43de5a44bbb61557d772")
assert ancien==nouveau and avant["plages"]==apres["plages"]
bornes=[0,0x1500,0x1770,0x1c20,0x1d1a,0x3f00,0x6c65,len(x)]
zones={}
for i,j in zip(bornes,bornes[1:]):
    noms=f"{0x1000000+i:x}..{0x1000000+j:x}"
    zones[noms]=sum(u!=v for u,v in zip(x[i:j],y[i:j],strict=True))
assert sum(zones.values())==11142
# Les trois zones disjointes ci-dessous gardent leurs frontières
# d'instructions. Chaque différence doit porter sur une destination
# d'appel direct encore décodable. Le corps appelé peut avoir changé.
for lo, hi, attendu in (
    (0, 0x1500, {-2: 31, 219: 12, 221: 4}),
    (0x1770, 0x1c20, {-2: 16, 221: 1}),
    (0x1d1a, 0x3f00, {-2: 64, 219: 11, 221: 2}),
):
    adresses = {i for i in code1 if lo <= i < hi}
    assert adresses == {i for i in code2 if lo <= i < hi}
    frequences = {}
    differences = set()
    for i in adresses:
        if code1[i] == code2[i]:
            continue
        def destination(code):
            m = re.fullmatch(r"callq\s+0x100([0-9a-f]{4})", code[i].split("<")[0].strip())
            assert m and int(m[1], 16) in code
            return int(m[1], 16)
        delta = destination(code2) - destination(code1)
        frequences[delta] = frequences.get(delta, 0) + 1
        assert x[i] == y[i] == 0xe8
        differences.update(j for j in range(i+1, i+5) if x[j] != y[j])
    assert frequences == attendu
    assert differences == {i for i in range(lo, hi) if x[i] != y[i]}
# Seulement des égalités locales, aucun réarrangement des produits.
decalages={}
for i in range(0x3f00,0x6c65):
    if x[i]==y[i]:continue
    debut=y.find(x[i:i+32])
    if debut>=0 and y.find(x[i:i+32],debut+1)<0:
        k=str(debut-i)
        decalages[k]=decalages.get(k,0)+1
print(json.dumps(dict(avant=avant,apres=apres,zones=zones,fenetres_uniques_32=decalages),indent=2,sort_keys=True))
