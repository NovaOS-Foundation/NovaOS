# SPDX-License-Identifier: MIT
"""Observateur extérieur à la VM. Adresses fixes du banc, jamais fournies par le PE."""
import gzip
import json
from pathlib import Path
import socket
import struct
import subprocess as sp
import time

T = 0x6020000
V = 0xfed90000
P = 0x6001000
REG = [(0x1c,4),(0x20,8),(0x90,8),(0xb8,8),(0x80,8),(0x88,8),(0x34,4),
       (8,8),(16,8)]
POINTS = ("avant-allocation","allocation","avant-pret","avant-stop","enfant",
          "parent","retour","invalidation","sortie-efi","noyau")


def exige(ok, raison):
    if not ok:
        raise ValueError(raison)


def attendu(n, cas):
    # Construire séparément l'intégralité des onze pages, y compris les zéros.
    x = bytearray(11*4096)
    def mot(page, off, val):
        struct.pack_into("<Q", x, page*4096+off, val)
    mot(0,0,T+4097)
    if n >= 2:
        for i in range(2):
            racine = 2+3*i
            for j in (racine,racine+1):
                mot(j,0,T+(j+1)*4096+3)
            if i or n < 7:
                mot(1,512+128*i,T+4096*racine+1)
                mot(1,520+128*i,257+256*i)
                mot(racine+2,8,P+4096*i+1+2*i)
                mot(8,16*(i+1),0xe10001+(i<<16))
                mot(8,16*(i+1)+8,0x40020+8*i)
    count = 1+(n>=2)+(n>=7)
    manque = cas == 15 and n>=7
    for i in range(count):
        off = 64*i
        for j,lo in enumerate((0x11,0xd2,4) if i<2 else (0x10021,0x100e2,0x100000014)):
            mot(9,off+j*16,lo)
        if i==2 and manque:
            continue
        seq = 0x1101+i
        mot(9,off+48,(seq<<32)+0x65)
        mot(9,off+56,T+0xa008+8*i)
        mot(10,8+8*i,seq)
    if n>=8:
        mot(10,32,1)
    fin = count*64-16*manque
    return bytes(x),[0xc7000000,T,T+0x9000,T+0x8007,fin,fin,0,0x80d2008c222f0606,0xf00f4a]


def verifier(n,cas,brut):
    tables,regs = attendu(n,cas)
    taille = len(tables)+sum(sz for _,sz in REG)+4096*(n>0)
    exige(len(brut)==taille, "longueur du relevé")
    exige(brut[:len(tables)]==tables, "tables, file, acquittements ou génération")
    pos=len(tables)
    for (off,sz),v in zip(REG,regs,strict=True):
        lu=int.from_bytes(brut[pos:pos+sz],"little")
        exige(lu==v,f"registre {off:x} lu {lu:x}, attendu {v:x}")
        pos+=sz
    if n:
        exige(brut[pos:]==bytes(i^165 for i in range(256))*16,"contenu du prêt")


def connexion(p):
    s=socket.socket(socket.AF_UNIX)
    s.settimeout(45)
    limite=time.monotonic()+15
    while True:
        try:
            s.connect(p)
            return s
        except (FileNotFoundError,ConnectionRefusedError):
            if time.monotonic()>limite:
                s.close()
                raise
            time.sleep(.02)


def surveiller(d,cas,voisin=None,scenario=None):
    # Les sockets sont relatifs au dossier privé de la VM (longueur Darwin).
    with connexion("controle.sock") as q, connexion("borne.sock") as uart, q.makefile("rb") as f:
        exige("QMP" in json.loads(f.readline()),"salutation")
        def cmd(op,**args):
            q.sendall(json.dumps({"execute":op,"arguments":args}).encode()+b"\r\n")
            while True:
                v=json.loads(f.readline())
                if "event" not in v:
                    exige("return" in v,str(v))
                    return v["return"]
        cmd("qmp_capabilities")
        cmd("cont")
        points = POINTS
        hybride = voisin in ("hybride_nvme", "hybride_ahci")
        if hybride:
            import voisin_autonome
            exige(cas == 3 and scenario in voisin_autonome.CAS, "profil hybride")
            points += ("relais",)
        elif scenario is not None:
            import suite
            exige(voisin in ("suite_nvme","suite_ahci") and
                  ((cas==3 and scenario in suite.CAS) or (cas in (11,15) and scenario=="-")), "suite")
            if cas == 3:
                points += suite.PLUS
        for n,nom in enumerate(points):
            signal=uart.recv(1)
            exige(signal==bytes([65+n]),f"borne {nom} absente ou désordonnée ({signal.hex()})")
            cmd("stop")
            exige(not cmd("query-status")["running"],"arrêt VM")
            def lire(pa,sz):
                p=d/"lecture.bin"
                exige(not p.exists(),"sortie occupée")
                cmd("pmemsave",val=pa,size=sz,filename=str(p))
                data=p.read_bytes()
                p.unlink()
                exige(len(data)==sz,"lecture physique invitée courte")
                return data
            brut=lire(T,11*4096)+b"".join(lire(V+o,sz) for o,sz in REG)
            if n:
                brut+=lire(P,4096)
            (d/(nom+".gz")).write_bytes(gzip.compress(brut,mtime=0))
            if hybride:
                import suite
                suite.observer(d,cmd,lire,n,cas,voisin.split("_")[1],brut,scenario)
            elif scenario is not None:
                suite.observer(d,cmd,lire,n,cas,voisin[6:],brut,scenario)
            elif voisin in ("nvme","ahci"):
                import voisins
                voisins.observer(d,cmd,lire,n,cas,voisin,brut)
            else:
                verifier(n,cas,brut)
            cmd("cont")
            uart.sendall(scenario.encode("ascii") if n==10 else bytes([97+n]))
        if hybride:
            voisin_autonome.observer(d, cmd, uart, voisin.split("_")[1], scenario, lire)
        # Hors composition hybride, le noyau ne reçoit qu'un signal de reprise. Aucune page libérée.


def demarrer(args,d,image,err,descripteurs,scenario=None):
    import os
    cas=int(image.stem.split("-")[-1])
    ici=Path.cwd()
    with sp.Popen(args,cwd=d,stdin=sp.DEVNULL,stdout=sp.DEVNULL,stderr=err,
                  pass_fds=descripteurs) as proc:
        try:
            os.chdir(d)
            try:
                surveiller(d,cas,image.stem.split("-")[0],scenario)
            finally:
                os.chdir(ici)
            proc.wait(timeout=30)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
        return proc
