# SPDX-License-Identifier: MIT
"""Q35 sans NIC sauf profil fermé agents EFI explicitement isolé. Une copie inactive par campagne, une vérification par démarrage."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess as sp
import sys
import time

import foundation_q35 as f
from mesure_foundation import empreinte, exiger, original_inactif


def relire(texte, niveau="Ring3"):
    exiger(niveau in ("Ring3", "EL0"), "Niveau inconnu")
    serie = texte.splitlines()
    automatique = any(s.startswith("VIT") for s in serie)
    lignes = [s for s in serie if s.startswith(("BAIL ", "PROC ", "TIT ", "SMP arret ", "NET2 ", "NET3 ", "NET4 "))]
    def prendre():
        exiger(bool(lignes), "Trace incomplète")
        return lignes.pop(0)
    exiger(not any(x in texte for x in ("Panique", "Erreur fatale")), "Arrêt invité")
    vus = set()
    g = retenus = 0
    for profil in ("TGP", "ALX"):
        for cas in ((1, 2, 4, 0) if profil == "TGP" else (1, 2, 4, 3, 0)):
            g += 1
            m = re.fullmatch(rf"BAIL debut profil={profil} cas={cas} generation={g} "
                             r"pilote=(\d+) client=(\d+) racines=distinctes cadre=inaccessible", prendre())
            exiger(m and len(set(m.groups()) | vus) == len(vus) + 2, "Identités distinctes")
            vus.update(m.groups())
            prefixe = "BAIL appel pid=" + m[1]
            sorties = {m[1]: 12 if cas == 1 else 0, m[2]: 0}
            def appel():
                while lignes and lignes[0].startswith("PROC "):
                    fin = re.fullmatch(rf"PROC pid=(\d+) niveau={niveau} pc=0x[0-9a-f]+ sortie=(\d+)", prendre())
                    exiger(fin and sorties.pop(fin[1], None) == int(fin[2]), "Sortie utilisateur du cycle")
                suivant = prendre()
                if suivant.startswith(prefixe + " "):
                    exiger(m[1] in sorties, "Appel après sortie")
                return suivant

            for op in [4, 5, *([6]*13), 9, 9, 7]:
                exiger(appel() == prefixe + f" op={op} phase=Libre resultat=Ok(128)", "Station, anneaux, PHY, MAC")
            exiger(appel() == prefixe + " op=1 phase=Soumis resultat=Ok(128)", "Soumission")
            if cas == 2:
                exiger(appel() == prefixe + " op=2 phase=Incertain resultat=Err(12)", "Ancienne génération")
            if cas == 3:
                for t in (11, 12):
                    exiger(appel() == f"BAIL ALX t={t} consommateur=1 msi=absente intx=masque", "MSI absente")
                    exiger(appel() == prefixe + " op=2 phase=Soumis resultat=Ok(128)", "Attente ALX")
                exiger(appel() == prefixe + " op=8 phase=ArretIncomplet resultat=Ok(128)", "Arrêt sans crédit")
            if cas in (0, 4):
                for n in range(1, 258 if cas == 0 else 2):
                    if n > 1:
                        for op, phase in [(9, "Libre"), (1, "Soumis")]:
                            exiger(appel() == prefixe + f" op={op} phase={phase} resultat=Ok(128)", "Réarmement")
                    if n in (1, 255, 256, 257):
                        exiger(appel() == f"BAIL anneau numero={n} indice={(n-1)%256} offres={n+1} porte_tx={n%256}",
                               "Rotation ou publication")
                    exiger(appel() == prefixe + " op=2 phase=Livre resultat=Ok(128)", "Complétion")
                exiger(appel() == prefixe + " op=8 phase=Arret resultat=Ok(128)", "Arrêt")
                exiger(appel() == f"BAIL retrait ram generation={g} residu={str(cas == 4).lower()}", "Drainage")
                if not cas:
                    exiger(appel() == f"BAIL annulation ram generation={g} pret=258", "Dernier prêt RAM")
            if cas in (0, 3, 4):
                fin = "Ferme resultat=Ok(128)" if not cas else "Incertain resultat=Err(12)"
                exiger(appel() == prefixe + " op=3 phase=" + fin, "Restitution")
            if cas:
                retenus += 1
            lus, offres, prets = {0: (257, 258, 0), 4: (1, 2, 1)}.get(cas, (0, 2, 2))
            exiger(appel() == f"BAIL soldes generation={g} livres={lus} offres={offres} retenus_rx={prets}",
                   "Solde RX non démontré")
            en_vol = {0: 0, 4: 1}.get(cas, 3)
            exiger(appel() == f"BAIL fin generation={g} tiers=refuse mort=revoquee "
                   f"rappel={str(cas == 0).lower()} retenus={retenus} en_vol={en_vol} issue=Exit({12 if cas == 1 else 0})",
                   "Sortie ou quarantaine")
            exiger(not sorties, "Processus sans sortie")
    exiger(prendre() == "BAIL termine cycles=9 retenus=7", "Fin BAIL")
    bilan = dict(cycles=g, processus=len(vus), restitues=g-retenus, retenus=retenus)
    if any(x.startswith("NET4 ") for x in lignes):
        # Le pilote forcé n'exécute pas EXIT. Son code vient de join et
        # de l'état de mort observé dans la section critique de stop_process.
        cles = set()
        def attendu(x):
            exiger(prendre() == x, x)
        for g in range(2, 10):
            n = 258 + g % 2
            m = re.fullmatch(rf"TIT reserve g={g} pid=(\d+),(\d+),(\d+) cle=([1-9]\d*) n={n}",
                             prendre())
            exiger(m and len(set(m.groups()[:3]) | vus) == len(vus) + 3 and m[4] not in cles,
                   "Identité de réservation")
            st, pil, pair, cle = m.groups()
            vus.update((st, pil, pair))
            cles.add(cle)
            attendu(f"TIT refus g={g} pid={st} origine={g}")
            attendu(f"TIT refus g={g} pid={pil} origine={g-2}")
            attendu(f"TIT portal g={g} pid={pil} inhibe=1 depots=0")
            force = g in (6, 7)
            motif = "Demande" if g < 4 else "Revocation" if g >= 8 else "Sortie"
            etat = "Ouvert" if g in (4, 5) else f"Attente({motif})"
            attendu(f"TIT borne g={g} pid={pil} etat={etat} mort={str(force).lower()}")
            for pid in ((st, pair) if force else (pil, st, pair)):
                exiger(re.fullmatch(rf"PROC pid={pid} niveau={niveau} pc=0x[0-9a-f]+ sortie=0", prendre()),
                       "Sortie d'un acteur privé")
            attendu(f"TIT solde g={g} pid={pil} sortie={125 if force else 0} motif={motif} rendus={n+1} retenus=0")
    if lignes and lignes[0].startswith(("NET2 ", "NET4 ")):
        from lire_net2 import cycle
        commun = any(x.startswith("NET3 ") for x in lignes)
        robuste = lignes[0].startswith("NET4 ")
        generations = range(10,20) if robuste else range(10,22) if commun else (10,11)
        bilan["net4" if robuste else "net3" if commun else "net2"] = [
            cycle(lignes,niveau,n,vus,commun,robuste,automatique) for n in generations]
        if robuste:
            for x,y in zip(bilan["net4"],bilan["net4"][1:]):
                a,b=x["tas"],y["tas"]
                exiger((a[3],a[5],a[6])==(b[2],b[4],b[6]),"Continuité des allocations vivantes")
                exiger(a[8]+a[1]==b[7]+b[0],"Continuité des cadres entre baux")
            exiger(commun and prendre()=="NET4 fin retenus=4 anciens=7 libres=1","Rétention finale NET4")
            # Le témoin historique se termine ici. Pour le parcours étendu,
            # vérifier aussi les trois sorties réelles de chaque refus terminal.
            if commun:
                annonces = re.findall(r"^ANX refus g=(\d+) faute=(\d+) pid=(\d+),(\d+),(\d+) prive=1$", texte.replace("\r",""),re.M)
                exiger(len(annonces)==27 and texte.count("ANX terminal reserves=27 voisins=4 plein=refuse")==1,"fin des injections")
                for g,(numero,faute,st,pil,pair) in enumerate(annonces,20):
                    exiger(int(numero)==g and int(faute)==(1+(g-20)//2 if g<=34 else 9+(g-35)//2),"ordre des injections")
                    if g in (20, 21):
                        n = 258 + g % 2
                        m = re.fullmatch(rf"TIT reserve g={g} pid={st},{pil},{pair} cle=([1-9]\d*) n={n}", prendre())
                        exiger(m and m[1] not in cles, "Capacité avant perte de garde")
                        cles.add(m[1])
                    for pid in (pil,st,pair):
                        exiger(pid not in vus and re.fullmatch(rf"PROC pid={pid} niveau={niveau} pc=0x[0-9a-f]+ sortie=0",prendre()),"sortie du témoin terminal")
                        vus.add(pid)
                    if g in (20, 21):
                        attendu(f"TIT solde g={g} garde=perdue rendus=0 retenus={n+1}")
                bilan["prives"] = len(cles)
        elif commun:
            exiger(prendre()=="NET3 fin retenus=4 anciens=7","Rétention finale")
    exiger(lignes == ["SMP arret motif=normal coordinateur=0 attendus=0x1 en_ligne=0x1 ack=0x1 absents=0x0 muets=0x0"], "Fin unique")
    if automatique:
        from lire_vitesses import transitions
        exiger("net4" in bilan, "Vitesses hors NET4")
        bilan["vitesses"] = transitions(serie, bilan["net4"])
    if any(s.startswith("REN") for s in serie):
        from lire_renegociation import parcours
        exiger("vitesses" in bilan, "Renégociation sans armement automatique")
        bilan["renegociation"] = parcours(serie, bilan["net4"])
    return bilan


def image(b, dossier, *, oem=None):
    cmdline = "ethernet-bail-ram"
    if oem is not None:
        exiger(oem in ("tgp", "alx", "perte-tgp", "perte-alx", "wait", "revocation",
                       "intercale-meme-alx", "intercale-autre-alx")
               or re.fullmatch(r"rx-(long|coupe-tx|coupe-rx|due)-(tgp|alx)", oem)
               or re.fullmatch(r"mix-(tt|tr|rt|rr|tour|separe|rx|due|ferme|sans)-(tgp|alx)", oem)
               or oem == "mix-intercale-alx"
               or re.fullmatch(r"ferme-(ok|prefixe|sans|enfant|epoque|titre|garde|emission|incomplete|(sortie|retrait)-(avant|retour))-(tgp|alx)", oem)
               or re.fullmatch(r"obs-(rx|court|mini|asym|long|due|absent|discordant|etranger|curseur)-(tgp|alx)", oem)
               or re.fullmatch(r"nova-(dix|cent|mille|reprise|due)-(tgp|alx)", oem)
               or re.fullmatch(r"auto-(dix|cent|mille|descente|remontee|breve|due|vide|perime|relecture|resolution|changement)-(tgp|alx)", oem)
               or re.fullmatch(r"(avis|257|513|mort-avis|ferme-avis|wait-avis|trames|capacite|longueur|mort-trames|incomplet|cent|proposition|relecture|copie|retour|resolution|coupure|fermeture|bmsr-final|perte-active|perte-wait|perte-due|perte-breve|suivi-incomplet|tx-avant|tx-sans-fin|tx-tardif|tx-apres)-(tgp|alx)", oem),
               "Scénario OEM RAM inconnu")
        cmdline = "ethernet-oem-ram-" + oem
    stage = dossier / "stage"
    stage.mkdir()
    cible = f.BASE / "iso-x86_64-unknown-none"
    elf = cible / "novaos"
    acteur = cible / "acteur.elf"
    exiger(elf.read_bytes().count(acteur.read_bytes()) == 1, "Acteur embarqué")
    chargeur = f.R / "limine"
    noyau = stage / "NOVAOS.ELF"
    sp.run(["llvm-objcopy", "--strip-all", elf, noyau], check=True)
    conf = ("timeout: 0\neditor_enabled: no\nremember_last_entry: no\nserial: yes\n"
            "hash_mismatch_panic: yes\n/NovaOS IPC RAM\n    protocol: limine\n"
            "    path: boot():/NOVAOS.ELF#" + hashlib.blake2b(noyau.read_bytes()).hexdigest()
            + "\n    cmdline: " + cmdline + "\n").encode()
    (stage / "limine.conf").write_bytes(conf)
    boot = stage / "BOOTX64.EFI"
    shutil.copyfile(chargeur / "bin/BOOTX64.EFI", boot)
    sp.run([chargeur / "bin/limine", "enroll-config", boot, hashlib.blake2b(conf).hexdigest()], check=True)
    b.notices(stage / "TIERS.TXT", chargeur, dict(os.environ, TMPDIR=str(dossier),
              CARGO_TARGET_DIR=str(f.BASE / "iso-cargo")))
    support = dossier / "demarrage.img"
    digest = b.construire(support, stage, 68 << 20)
    recu = f.NOVA.parent / "components/.novacoreutils.json"
    preuves = {p.name: empreinte(p.read_bytes()) for p in (elf, acteur, noyau, boot, recu)}
    preuves.update(image=digest, revision=json.loads(recu.read_text())["novaOS"])
    (dossier / "entrees.json").write_text(json.dumps(preuves, indent=2) + "\n")
    return digest


def consoles(serie, relais_efi):
    if not relais_efi:
        return ["-serial", "file:" + str(serie)]
    # Le PE journalise sur 0xe9 et le noyau sur la série. Un seul flux
    # ordonné par QEMU, sans recoller deux journaux après exécution.
    exiger("," not in str(serie), "Chemin de console ambigu")
    return ["-chardev", "file,id=remise,path=" + str(serie) + ",mux=on",
            "-serial", "chardev:remise", "-device", "isa-debugcon,iobase=0xe9,chardev=remise"]


def demarrer(b, dossier, digest, precedent=None, *, lecteur=None, compter=False, grand=False,
             relais_efi=False, constat_dxe=False, agents=False):
    if agents:
        exiger(constat_dxe and relais_efi and not compter and lecteur is not None
               and lecteur.name == "agents_q35.py", "Sélection fermée des agents")
        import agents_q35
        e = json.loads((dossier / "entrees.json").read_bytes())
        agents_q35.selection([dossier.name], 4096 if grand else 384)
        agents_q35.contexte(e, digest)
    elif constat_dxe:
        exiger(relais_efi and not compter and lecteur is not None
               and lecteur.name in ("dxe_q35.py", "ouvertures_q35.py"),
               "Témoin DXE réservé au relais fermé")
    if precedent is None:
        precedent = b.OFF
    from confinement_local import restreindre
    journal, verrou = {}, {}
    try:
        action = "Observation EFI Q35 82574L sans backend" if agents else "Ethernet IPC RAM Q35 sans NIC"
        with b.qualification(f.PARTAGE, verrou, action=action):
            restreindre()
            original = b.records(original_inactif()["inactif"])
            db, = (b.h(v[1]) for k, v in original.items() if k[0] == "db")
            def inspecter(p):
                brut = p.read_bytes()
                etat = b.records(brut)
                bases = b.comparer_bases(original, etat, db)
                exiger(etat.get(b.regression.LIMINE) == original.get(b.regression.LIMINE), "Chargeur")
                return dict(fichier=b.h(brut), bases=bases,
                            exceptions=b.verifier_journal(brut, bases, b.regression.LIMINE))
            support = dossier / "demarrage.img"
            exiger(support.resolve(strict=True) == support and empreinte(support.read_bytes()) == digest
                   and b.h(b.FW.read_bytes()) == b.FW_SHA, "Entrées du démarrage")
            b.verifier_accord("initialisation-ovmf-a8", f.BANQUE, fichier=precedent,
                              firmware=b.FW_SHA, image=digest, essai=str(dossier))
            with b.utilisation(f.BANQUE, journal, attendu=precedent, inscriptible=True,
                               verifier_politique=inspecter) as (lecture, fd):
                owner = f.PARTAGE / ".qualification-utilitaires-exclusive.lock/owner.json"
                exiger(json.loads(owner.read_text())["pid"] == os.getpid(), "Verrou")
                serie = dossier / "serie.log"
                args = ["qemu-system-x86_64", "-machine", "q35,accel=tcg,smm=on,sata=off",
                        "-global", "driver=cfi.pflash01,property=secure,value=on", "-cpu", "max,-x2apic",
                        "-smp", "1", "-m", "4096" if grand else "384", "-nodefaults", "-nic", "none", "-display", "none",
                        "-monitor", "none", *consoles(serie, relais_efi), "-no-reboot",
                        "-drive", f"if=pflash,unit=0,format=raw,readonly=on,file={b.FW}",
                        "-add-fd", f"fd={fd.fileno()},set=95,opaque=banque-privee",
                        "-add-fd", f"fd={lecture.fileno()},set=95,opaque=lecture-banque",
                        "-drive", "if=pflash,unit=1,format=raw,file.driver=file,file.filename=/dev/fdset/95,file.locking=off",
                        "-drive", f"if=none,id=bootdisk,format=raw,snapshot=on,file={support}",
                        "-device", "virtio-blk-pci,addr=05.0,drive=bootdisk,disable-modern=on,romfile=,bootindex=1"]
                if compter:
                    args.extend(["-icount","shift=1,align=off,sleep=off"])
                if constat_dxe:
                    args.extend(["-qmp", "stdio"])
                if agents:
                    args = agents_q35.isoler(args)
                journal["commande"] = args
                with (dossier / "qemu.log").open("xb") as log, sp.Popen(
                        args, cwd=dossier, stdin=sp.PIPE if constat_dxe else sp.DEVNULL,
                        stdout=sp.PIPE if constat_dxe else log, stderr=log,
                        bufsize=0 if constat_dxe else -1,
                        pass_fds=(lecture.fileno(), fd.fileno())) as vm:
                    try:
                        fin = time.monotonic() + (600 if dossier.name.startswith(("257-", "513-")) else 150)
                        while vm.poll() is None and time.monotonic() < fin:
                            texte = serie.read_text(errors="replace") if serie.exists() else ""
                            if any(x in texte for x in ("SMP arret motif=", "Panique", "Erreur fatale")):
                                if constat_dxe and "SMP arret motif=normal " in texte:
                                    from mmio import live
                                    # Le canal stdio est celui de ce processus sous verrou.
                                    # La commande intervient après la décision, avant terminate.
                                    pci = live.Qmp(vm).call("query-pci")
                                    e = json.loads((dossier / "entrees.json").read_bytes())
                                    if agents:
                                        agents_q35.contexte(e, digest)
                                    else:
                                        v5 = lecteur.name == "ouvertures_q35.py"
                                        exiger(e["image"] == digest and e["format_nvs"] == (5 if v5 else 4)
                                               and e["usage_dxe"] == "DXE001"
                                               and e.get("usage_ouvertures") == ("OUV001" if v5 else None),
                                               "Provenance du relevé QMP")
                                    with (dossier / "qmp.json").open("x") as sortie:
                                        json.dump(dict(generation=e["generation"], image=digest,
                                                       phase="arret-bsp", pci=pci), sortie)
                                        sortie.write("\n")
                                break
                            time.sleep(.15)
                    finally:
                        if vm.poll() is None:
                            vm.terminate()
                        try:
                            vm.wait(timeout=10)
                        except sp.TimeoutExpired:
                            vm.kill()
                            vm.wait()
                            raise
            # Le lecteur propre à chaque révision intervient après le contrôle
            # de sortie du magasin, y compris si le dialogue est incomplet.
            journal["resultat"] = (relire(serie.read_text(errors="replace")) if lecteur is None else
                json.loads(sp.check_output([sys.executable,"-B",lecteur,"relire",serie])))
    finally:
        (dossier / "controle.json").write_text(json.dumps(dict(ovmf=journal,
            verrou_libere="liberation" in verrou), indent=2) + "\n")


def campagne(grand=False):
    b = f.charger(True)
    from mmio import accord
    dossier = f.R / "isolation"
    dossier.mkdir(mode=0o700)
    digest = image(b, dossier)
    f.creer(b, digest)
    try:
        accord(f.R, "initialisation-ovmf-a8", fichier=b.OFF, firmware=b.FW_SHA,
               image=digest, essai=str(dossier))
        sp.run([sys.executable, "-B", __file__, "demarrer4g" if grand else "demarrer", digest], check=True)
    finally:
        b.retirer(f.R)
        exiger(empreinte(b.FW.read_bytes()) == b.FW_SHA, "Original firmware")


if __name__ == "__main__":
    os.umask(0o077)
    if sys.argv[1:] in (["campagne"], ["campagne4g"]):
        campagne(sys.argv[1]=="campagne4g")
    elif len(sys.argv) == 3 and sys.argv[1] in ("demarrer","demarrer4g"):
        demarrer(f.charger(False), f.R / "isolation", sys.argv[2], grand=sys.argv[1]=="demarrer4g")
    elif len(sys.argv) == 3 and sys.argv[1] == "relire":
        print(json.dumps(relire(Path(sys.argv[2]).read_text(errors="replace"))))
    else:
        raise SystemExit("campagne | campagne4g | relire serie.log")
