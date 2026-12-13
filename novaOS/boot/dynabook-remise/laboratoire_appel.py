#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Un seul démarrage Q35. CD historique ou disque amovible privé, sans OS."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys
import time

from construire_appel import ICI, PHOTO, taille
NOVA = ICI.parents[1]
sys.path.insert(0,str(NOVA/"boot/passif-cible"))
import laboratoire as lab
from support import PART, S, volume, notices
from support_a8 import fat_files
from archiver import png

exiger = lab.exiger
b = lab.b
h = b.h
APPEL = "95b6c68db4ad4abba6423e61c84dd83e3a94bcb1091399d3193c2fc32a9bc3cf"
QEMU = "b333f1df65c746ee63425d1fee34ec5d27bd5ef8478bfe5d354e0f67a4ba221b"
RACINE = lab.BASE/"OS-build"
PRODUIT = RACINE/"produit"
ISO = PRODUIT/"laboratoire.iso"
FIN = b"Expiration / aucun diagnostic"


def verifier_produit(unique=False):
    if unique:
        from construire_unique import UNIQUE, structure
        pe = (PRODUIT/"BOOTX64.EFI").read_bytes()
        exiger(h(pe) == UNIQUE and not (PRODUIT/"diagnostic.efi").exists(), "PE autonome")
        return dict(unique=UNIQUE, taille=structure(pe))
    enfant = (PRODUIT/"diagnostic.efi").read_bytes()
    appel = (PRODUIT/"BOOTX64.EFI").read_bytes()
    exiger(h(enfant) == PHOTO and h(appel) == APPEL and appel.count(enfant) == 1, "Couple PE")
    return dict(appel=APPEL, enfant=PHOTO, position=appel.index(enfant),
                taille=taille(appel), charge=taille(enfant))


def support(unique=False):
    recu = verifier_produit(unique)
    pe = (PRODUIT/"BOOTX64.EFI").read_bytes()
    racine = PRODUIT/"cd"
    racine.mkdir(mode=0o700)
    esp = racine/"esp.bin"
    blocs,_ = volume(0,"NOVAOS",pe)
    with esp.open("xb") as f:
        f.truncate(PART*S)
        for secteur, donnees in blocs.items():
            exiger(0 <= secteur*S < PART*S and secteur*S+len(donnees) <= PART*S, "FAT")
            f.seek(secteur*S)
            f.write(donnees)
    attendu = {"EFI/BOOT/BOOTX64.EFI":pe, "LICENCES.TXT":notices()}
    exiger(fat_files(esp.read_bytes(),(0,PART*S),"NOVAOS") == attendu,"ESP")
    exiger(not ISO.exists() and not ISO.is_symlink() and list(racine.iterdir()) == [esp],"Sortie")
    # El Torito, aucun support hôte exposé à la VM.
    sp.run(["xorriso","-as","mkisofs","-R","-J","-V","NOVAOS","-e","esp.bin",
            "-no-emul-boot","-efi-boot-part","--efi-boot-image","--protective-msdos-label",
            "-o",ISO,"."],cwd=racine,check=True)
    exiger(sp.check_output(["/usr/bin/tar","-xOf",ISO,"esp.bin"]) == esp.read_bytes(),"CD")
    recu.update(iso=lab.digest(ISO), esp=lab.digest(esp))
    lab.ecrire(PRODUIT/"support.json",recu)
    print(recu)


def pixels(q,d,rapport,debut):
    # Une seule paire d'actions sur le clavier virtuel, dans l'ordre des
    # invitations du premier parent. Aucun renvoi lors du repli du firmware.
    saisie = rapport["saisie"] = []
    marqueurs = (b"1/2 Appuyer sur D", b"2/2 Appuyer sur V")
    attente = None
    def touche(code):
        for enfoncee in (True,False):
            q.call("input-send-event", events=[{"type":"key","data":{
                "down":enfoncee,"key":{"type":"qcode","data":code}}}])
            saisie.append([code,enfoncee,round(time.monotonic()-debut,3)])
            if enfoncee:
                time.sleep(0.08)

    chemin = d/"vue.ppm"
    dernier = None
    groupes = rapport["ecrans"] = []
    fin = None
    while time.monotonic() - debut < 60:
        q.call("screendump",filename=chemin.name)
        p = chemin.read_bytes()
        instant = round(time.monotonic()-debut,3)
        cle = h(p)
        if dernier != cle:
            dernier = cle
            groupes.append(dict(ppm=cle, debut=instant, dimensions=p.split(b"\n",2)[1].decode(),
                                nombre=0))
        g = groupes[-1]
        g.update(fin=instant,nombre=g["nombre"]+1)
        if g["nombre"] == 1:
            nom = f"vue-{len(groupes)}.png"
            image = png(p)
            with (d/nom).open("xb") as f:
                f.write(image)
            g.update(png=nom,sha256=h(image))
        s = (d/"serie.log").read_bytes()
        etape = len(saisie)//2
        if etape < 2:
            if (s.count(marqueurs[etape]) == 1 and
                s.count(b"confirmation manuelle") == 1 and b"REFUS" not in s and
                FIN not in s and b"dynabook-remise-v1" not in s):
                if attente is None:
                    attente = instant
                    rapport.setdefault("invitations",[]).append(instant)
                elif instant - attente >= 1:
                    touche("dv"[etape])
                    attente = None
        if b"Photo 15 s" in s:
            rapport.setdefault("photo",instant)
        if b"Fin photo." in s:
            rapport.setdefault("retour",instant)
        if not fin and FIN in s:
            fin = instant
            rapport["expiration"] = instant
        if fin and instant >= fin+1:
            break
        time.sleep(0.35)


def vm(d,fds,code,rapport,disque=None):
    lecture,fd=fds
    qemu = Path(shutil.which("qemu-system-x86_64")).resolve(strict=True)
    exiger(lab.digest(qemu) == QEMU and "," not in str(ISO), "Émulateur")
    machine = "q35,accel=tcg,smm=on"
    transmettre = (lecture.fileno(),fd.fileno())
    if disque is None:
        support_vm = ["-drive",f"if=none,id=temoin,format=raw,readonly=on,file={ISO}",
                      "-device","ide-cd,drive=temoin,bus=ide.0,bootindex=1"]
    else:
        # Seul le fichier ordinaire déjà ouvert et relu, sans réouverture par chemin.
        machine += ",sata=off"
        transmettre += (disque.fileno(),)
        support_vm = ["-add-fd",f"fd={disque.fileno()},set=96,opaque=disque-prive",
                      "-drive","if=none,id=temoin,format=raw,readonly=on,file.driver=file,"
                      "file.filename=/dev/fdset/96,file.locking=off",
                      "-device","qemu-xhci,id=xhci,addr=05.0",
                      "-device","usb-storage,id=amovible,drive=temoin,bus=xhci.0,port=1,"
                      "bootindex=1,removable=on"]
    args = [str(qemu),"-machine",machine,
            "-global","driver=cfi.pflash01,property=secure,value=on","-cpu","max,-x2apic",
            "-smp","1","-m","384","-nodefaults","-nic","none","-display","none",
            "-monitor","none","-serial","file:serie.log","-no-reboot","-qmp","stdio",
            "-drive",f"if=pflash,unit=0,format=raw,readonly=on,file={code}",
            "-add-fd",f"fd={fd.fileno()},set=95,opaque=banque-privee",
            "-add-fd",f"fd={lecture.fileno()},set=95,opaque=lecture-banque",
            "-drive","if=pflash,unit=1,format=raw,file.driver=file,file.filename=/dev/fdset/95,file.locking=off",
            "-device","VGA,addr=02.0",*support_vm]
    rapport.update(commande=args, emulateur=QEMU)
    debut=time.monotonic()
    with (d/"qemu.log").open("xb") as erreur, sp.Popen(
            args, cwd=d, stdin=sp.PIPE, stdout=sp.PIPE, stderr=erreur,bufsize=0,
            pass_fds=transmettre) as proc:
        try:
            q = b.live.Qmp(proc)
            rapport["blocs"] = q.call("query-block")
            rapport["classes"] = [x["class_info"]["class"] for bus in q.call("query-pci")
                                   for x in bus["devices"]]
            exiger(all(c >> 8 != 2 for c in rapport["classes"]),"NIC")
            if disque is not None:
                temoin, = [x["inserted"] for x in rapport["blocs"] if x.get("device")=="temoin"]
                exiger(temoin["ro"] and temoin["drv"]=="raw","Lecture seule")
            pixels(q,d,rapport,debut)
            if disque is not None:
                rapport["usb"] = q.call("human-monitor-command", **{"command-line":"info usb"})
            rapport["compteurs"] = q.call("query-blockstats")
            q.call("quit")
            rapport["sortie"] = proc.wait(timeout=10)
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except sp.TimeoutExpired:
                    proc.kill()
                    proc.wait()
                    raise
            rapport["secondes"] = round(time.monotonic()-debut,3)
    exiger(rapport["sortie"] == 0,"Sortie QEMU")


def campagne(unique=False):
    recu = json.loads((PRODUIT/"support.json").read_text())
    exiger(recu == dict(verifier_produit(unique), iso=lab.digest(ISO),
                        esp=lab.digest(PRODUIT/"cd/esp.bin")), "Support modifié")
    exiger(sp.check_output(["/usr/bin/tar","-xOf",ISO,"esp.bin"]) == (PRODUIT/"cd/esp.bin").read_bytes(),
           "Vérifier le CD avant tout démarrage")
    campagne_fermee(recu,recu["iso"])


def campagne_amovible():
    from amovible import NOM, OCTETS, ouvrir, controler
    with ouvrir(PRODUIT,NOM,OCTETS) as disque:
        recu = controler(disque)
        p = PRODUIT/"support.json"
        exiger(p.is_file() and not p.is_symlink() and p.stat().st_nlink==1 and p.stat().st_size<=1024
               and p.read_bytes()==(json.dumps(recu,indent=2)+"\n").encode(),"Reçu disque")
        campagne_fermee(recu,recu["disque"],disque)


def campagne_fermee(recu,empreinte,disque=None):
    racine = RACINE/"q35"
    racine.mkdir(mode=0o700)
    banque = racine/"inactif/admission.fd"
    passage = {}
    verrou = {}
    rapport = dict(verrou=verrou,passage=passage,support=recu)
    try:
        action = "Dynabook, confirmation EFI Q35 sans NIC " + ("CD" if disque is None else "USB émulé")
        with lab.qualification(lab.PARTAGE,verrou,action=action):
            lab.restreindre()
            original = lab.original_inactif()["inactif"]
            initial = b.records(original)
            db, = (h(v[1]) for k,v in initial.items() if k[0] == "db")
            code = lab.code_verifie(b.FW,b.FW_SHA)
            rapport.update(original=h(original), code=b.FW_SHA)
            banque.parent.mkdir(mode=0o700)

            def inspecter(p):
                brut=p.read_bytes()
                etat=b.records(brut)
                bases=b.comparer_bases(initial,etat,db)
                exiger(etat.get(lab.regression.LIMINE)==initial.get(lab.regression.LIMINE),"Limine")
                return dict(fichier=h(brut),bases=bases,
                            exceptions=b.verifier_journal(brut,bases,lab.regression.LIMINE))

            def appliquer(profil,**param):
                lab.accord(racine,profil,**param)
                b.verifier_accord(profil,banque,**param)

            appliquer("copie-execution-a8",magasin=b.OFF,firmware=b.FW_SHA,image=empreinte)
            with banque.open("xb") as f:
                ident=os.fstat(f.fileno())
                f.write(original)
            try:
                banque.chmod(0o400)
                appliquer("initialisation-ovmf-a8",fichier=b.OFF,firmware=b.FW_SHA,
                          image=empreinte,essai=str(racine))
                with b.utilisation(banque,passage,attendu=b.OFF,inscriptible=True,
                                   verifier_politique=inspecter) as fds:
                    vm(racine,fds,code,passage,disque)
                if disque is None:
                    exiger(lab.digest(ISO) == empreinte,"CD après démarrage")
            finally:
                rapport["original_final"]=h(lab.original_inactif()["inactif"])
                exiger(rapport["original_final"]==b.OFF and lab.code_verifie(b.FW,b.FW_SHA)==code,
                       "Originaux")
                rapport["code_final"]=b.FW_SHA
                rapport["final"]=inspecter(banque)
                dernier=passage.get("apres",{}).get("fichier", b.OFF)
                exiger(rapport["final"]["fichier"]==dernier and os.path.samestat(ident,banque.lstat())
                       and banque.stat().st_nlink==1,"Conserver la copie pour arbitrage")
                banque.unlink()
                rapport["retrait_sous_verrou"]=not banque.exists()
    finally:
        try:
            if disque is not None:
                from amovible import controler
                rapport["apres_disque"] = controler(disque)
                exiger(recu==rapport["apres_disque"],"Disque après démarrage")
        finally:
            lab.ecrire(racine/"controle.json",rapport)


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("phase",choices=["support","campagne"])
    cli.add_argument("--unique",action="store_true")
    cli.add_argument("--amovible",action="store_true")
    args=cli.parse_args()
    exiger(not args.amovible or args.unique,"Le disque exige le PE autonome")
    exiger(not sys.flags.optimize and lab.NOVA == NOVA and
           NOVA.parent.name == "candidat" and lab.BASE.parent.name == "NovaOS" and
           lab.BASE.parents[1].name == "OS-build" and RACINE.resolve(strict=True)==RACINE and
           shutil.disk_usage(RACINE).free > 31*1024**3,"Assemblage privé")
    sp.run([sys.executable,"-B",NOVA.parent/"components/novacoreutils.py","check"],check=True)
    if args.amovible:
        if args.phase == "support":
            from amovible import construire
            recu = construire(PRODUIT)
            lab.ecrire(PRODUIT/"support.json",recu)
            print(recu)
        else:
            campagne_amovible()
    elif args.phase == "support":
        support(args.unique)
    else:
        campagne(args.unique)
