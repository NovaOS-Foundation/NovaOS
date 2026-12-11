# SPDX-License-Identifier: MIT
"""Rapprocher les emplacements de source et les instructions sans modifier les ELF."""
import collections
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess as sp
import sys
import analyser

def exiger(ok, objet):
    if not ok:
        raise ValueError(objet)

def nm(f):
    out = sp.check_output(["llvm-nm", "-n", "-S", "--defined-only", "-C", f], text=True)
    return [(int(a,16), int(b,16), d) for line in out.splitlines()
            if len(row := line.split(None,3)) == 4 for a,b,c,d in [row]
            if c in ("t","T") and int(b,16) and d.endswith(
                ("::annuler_pour", "Unite>::verifier", "Memory>::release_page", "Memory>::allocate_page"))]

def instructions(p, h, raw):
    out = sp.check_output(["llvm-objdump","-d","--disassemble-zeroes",p],text=True)
    result = {}
    for line in out.splitlines():
        m = re.match(r"^([0-9a-f]{16}): ((?:[0-9a-f]{2} )*[0-9a-f]{2}) *\t(.*)$", line)
        if not m:
            continue
        ip = int(m[1],16)
        data = bytes.fromhex(m[2])
        exiger(ip not in result and len(data)>0, hex(ip))
        exiger(data == raw[h["offset"] + ip-h["va"]:h["offset"]+ip-h["va"]+len(data)],hex(ip))
        result[ip] = (data,m[3])
    exiger(next(iter(result)) == h["va"] and b"".join(v[0] for v in result.values())
            == raw[h["offset"]:h["offset"]+h["filesz"]],p)
    return result

def deplacements(x,y,g,d,u,v):
    a,b = nm(x),nm(y)
    moves = []
    for ip,n,s in a:
        (dst,) = [t for t,m,k in b if k == s and m == n]
        if dst != ip:
            moves.append((ip, dst, n, s))
    exiger(len(moves)==(2 if x.name=="x86" else 4), (a,b))
    def place(ip):
        for start,end,n,s in moves:
            if start <= ip < start + ((n+15)//16)*16:
                return end + ip-start
        return ip
    left,right = instructions(x,g,u), instructions(y,d,v)
    exiger({place(ip) for ip in left}==right.keys() and len(left)==len(right), "décodage")
    refs=[]
    for ip,(old,ins) in left.items():
        dest=place(ip)
        new,texte=right[dest]
        if old==new:
            continue
        exiger(len(old)==len(new) and len(old)>=5, (hex(ip),ins,texte))
        if old[0] in (0xe8,0xe9):
            nature="call" if old[0]==0xe8 else "jmp"
        elif "(%rip)" in ins and "(%rip)" in texte:
            nature="rip"
        elif old[0]==15 and 128<=old[1]<144:
            nature="jcc"
        else:
            raise ValueError((hex(ip),ins,texte))
        positions=[]
        for j in range(1,len(old)-3):
            if old[:j]!=new[:j] or old[j+4:]!=new[j+4:]:
                continue
            t=ip+len(old)+int.from_bytes(old[j:j+4],"little",signed=True)
            s=dest+len(new)+int.from_bytes(new[j:j+4],"little",signed=True)
            if place(t)==s and hex(t) in ins and hex(s) in texte:
                positions.append((j,t,s))
        exiger(len(positions)==1,(hex(ip),ins,texte,positions))
        j,t,s=positions[0]
        refs.append([nature,hex(ip),hex(dest),hex(t),hex(s),old.hex(),new.hex()])
    return dict(symboles=[[hex(p),hex(q),n,s] for p,q,n,s in moves],references=refs,
                instructions=len(left),types=dict(collections.Counter(r[0] for r in refs)))

def sources(repo, rev, filename):
    return sp.check_output(["git","-C",repo,"show",rev+":novaOS/"+filename]).splitlines()

def lignes(g,u,v,repo):
    off,n=g["offset"],g["filesz"]
    entries={}
    files={}
    for i,(l,r) in enumerate(zip(u[off:off+n],v[off:off+n],strict=True)):
        if l==r:
            continue
        j=off+i-i%8
        if j in entries:
            continue
        ptr,size,old,col=struct.unpack_from("<QQII",u,j-16)
        ptr2,size2,new,col2=struct.unpack_from("<QQII",v,j-16)
        pos=ptr-g["va"]+off
        exiger((ptr,size,col)==(ptr2,size2,col2) and off<=pos<pos+size<=off+n and i%8<4,hex(i))
        nom=u[pos:pos+size].decode()
        if nom not in files:
            files[nom]=[sources(repo,k,nom) for k in (
                "ecffd2ac6f36e5bd0c86c276f683efe614f26202","a16d0ebd3c67c7d98f4183cd90e7621a23c30fa3")]
        avant,apres=files[nom]
        exiger(0<old<=len(avant) and 0<new<=len(apres) and avant[old-1]==apres[new-1], (nom,old,new))
        entries[j]=[nom,old,new,col,hex(j-off),hashlib.sha256(avant[old-1]).hexdigest()]
    return list(entries.values())

def analyse(path,repo):
    res={}
    for nom,r in json.loads((path/"segments.json").read_text()).items():
        x,y=(path/d/nom for d in ("corrigeBuild","candidatBuild"))
        a,u,_=analyser.lire(x)
        b,v,_=analyser.lire(y)
        exiger(all(a[k]==b[k] for k in ("isa","type","entry")) and len(a["load"])==len(b["load"]),nom)
        body={}
        for i,(g,d) in enumerate(zip(a["load"],b["load"],strict=True)):
            exiger(all(g[k]==d[k] for k in g if k!="sha256"), (nom,i))
            if g["sha256"]==d["sha256"]:
                continue
            if (i,g["flags"])==(1,5):
                body["text"]=deplacements(x,y,g,d,u,v)
            elif (i,g["flags"])==(2,4):
                body["rodata"]=lignes(g,u,v,repo)
            else:
                raise ValueError((nom,i))
        res[nom]=body
    return res

if __name__=="__main__":
    print(json.dumps(analyse(Path(sys.argv[1]),Path(sys.argv[2])),sort_keys=True,indent=2))
