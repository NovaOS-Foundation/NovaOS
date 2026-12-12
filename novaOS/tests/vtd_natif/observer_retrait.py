# SPDX-License-Identifier: MIT
"""Points de lecture du seul pilote Q35 identifié. Aucun registre invité écrit."""
from functools import cache
import os
import struct
import subprocess

from mesure_foundation import BASE, anneaux, empreinte, exiger

# Sélection avant lecture, jamais de repli selon les octets rencontrés.
# Même séquence de fermeture que vitesses. Le SHA complet reste propre
# au candidat, y compris les localisations de source en lecture seule.
# Sélection distincte de mesure après revue des deux images et des sites.
# Les autres points communs ne dispensent jamais du contrôle du pilote entier.
OBSERVE = "irq82574-observation"
REV_OBSERVEE = "90b8f80d58a33a2002a2bd8284529ade61f3e712"
NOYAU_OBSERVE = "c22ea17129763e6a8e0eed3023038060707dfdc0436a43de5a44bbb61557d772"
RECU_OBSERVE = "76260091df8c63098843523b46c23bd9e0ab49916c907986f73f81b498595ecb"
MEMES_POINTS = ("irq82574-vitesses", "irq82574-renegociation", OBSERVE)
PLAGES_IRQ = {
    OBSERVE: "83fc3527b6abcbbe9f3783aa7c640a24873c20a388a967eeae3104e0ffe4b814",
    "irq82574-renegociation": "83fc3527b6abcbbe9f3783aa7c640a24873c20a388a967eeae3104e0ffe4b814",
    "irq82574-vitesses": "83fc3527b6abcbbe9f3783aa7c640a24873c20a388a967eeae3104e0ffe4b814",
    "irq82574": "2b0f2eaa0ed735d65db91975cd72ebda247d59b9157e2c4b270e29fa1aee0229",
    "irq82574-prise": "4dfa5be0686dafb70352ac9d27cb70b0c33d902254204ef836b0f855f1234689",
}
PROFILS = {
    OBSERVE: "ed49a68891716faeaa46d1760b66e423d5895b64c55945b7deaee27483f1fdc7",
    "irq82574-renegociation": "8f8333da59ddc493f79b73bfff907b7790a2d02cdec305b20074a4ffe85ab692",
    "irq82574-vitesses": "5fe2e8c47ecf7ded60cc36d9eac6a18d45175044b399bb6dabac298134934a18",
    "irq82574-prise": "b2cd8d152ea742191cb6359bc63e5c4b8eb3ce76cad549877a45e668f3d41957",
    "irq82574": "d832fa3fbdbbbb6656bf5ee32ef2dbf10a64a613fcfd7dc7f310222d186b2814",
    "bail5": "6ddc7a009ddf3a3fa932a60c8a8cd14d63e6b893360236903f5fc974931af02e",
    "cuivre": "3b9badd543bf872e28f79d1bda243f1e732c7346ab31bcef2a839b8ff23a6f5c",
    "isolation": "763746eca48597e87069343eec976293988daa189ebb4d205104872e72508487",
    "partage-vtd": "0e3a5aa5fdac31abd5a15440506990fb3ac8276ad6808c1e7629ff2a2079998d",
    "historique": "723a2278c96101677c24e0d1f7c4bb7fbb79e21bd10c6ed19700b326bb3b3c51",
    "retrait-oem": "bbd5e54a7640bb6e228cfb0a23dd6e85eeb666dd8a03400430cbb21d6adde134",
}
PROFIL = os.environ.get("NOVA_PROFIL_RETRAIT_Q35", "historique")
exiger(PROFIL in PROFILS, "Profil de lecture Q35 inconnu")
PILOTE = PROFILS[PROFIL]
MESURE_MSI = os.environ.get("NOVA_MESURE_MSI", "0") == "1"
exiger(os.environ.get("NOVA_MESURE_MSI", "0") in ("0", "1")
       and (not MESURE_MSI or PROFIL in ("irq82574-renegociation", OBSERVE))
       and (PROFIL != OBSERVE or MESURE_MSI), "Mesure MSI hors profil")
RAPPELS_MSI = {
    "multi-msi": b"e1000e_irq_msi_notify_postponed Sending MSI postponed by ITR",
    "multi-msix": b"e1000e_irq_msix_notify_postponed_vec Sending MSI-X postponed by EITR[0]",
}
# Deux instructions syscall et leurs retours dans natif::fermer, ELF EXEC fixe.
CLASSIQUES = {0x100156c: "appel", 0x100156e: "retour",
          0x100159a: "rappel", 0x100159c: "refus"}
FERMETURE_IRQ = {0x10016af: "appel", 0x10016b1: "retour",
                 0x10016e2: "rappel", 0x10016e4: "refus"}
# L'édition multidébit déplace les quatre appels de 22 octets vers le bas.
# L'instruction UD2 est indépendante, elle se déplace dans l'autre sens.
def points_irq(profil):
    if profil in MEMES_POINTS:
        return {0x1001699: "appel", 0x100169b: "retour",
                0x10016cc: "rappel", 0x10016ce: "refus"}
    return FERMETURE_IRQ


POINTS = CLASSIQUES
RECEPTIONS = {}
PC_FAUTE = 0x1001b45
if PROFIL in PLAGES_IRQ:
    POINTS = points_irq(PROFIL)
    RECEPTIONS = {0x10015e8: "attente", 0x10015ea: "livraison",
                  0x1001754: "ancienne", 0x1001756: "perimee"}
    PC_FAUTE = 0x1001d03
    if PROFIL in MEMES_POINTS:
        RECEPTIONS = {0x10015d2: "attente", 0x10015d4: "livraison",
                      0x100173e: "ancienne", 0x1001740: "perimee"}
        PC_FAUTE = 0x1001d16
NOMINAUX = ("multi-msi", "multi-msix")
CAS = (*NOMINAUX, "multi-faute", "multi-piloteperdu", "irqinattendue")
TRACES = ("serie.log", "qemu.log", "ethernet.pcap")


def verifier_implantation(profil, image, noyau):
    exiger(profil in PROFILS and empreinte(image) == PROFILS[profil] and noyau.count(image) == 1,
           "Pilote ou implantation différente, revoir les points avant campagne")
    if profil == OBSERVE:
        exiger(empreinte(noyau) == NOYAU_OBSERVE, "Noyau Q35 étranger à la mesure")
    # Les ELF admis ont été désassemblés séparément. Vérifier la plage
    # exécutable commune depuis la préparation du message jusqu'au second verdict.
    exiger(image[:6] == b"\x7fELF\x02\x01" and struct.unpack_from("<HH", image, 16) == (2, 62),
           "ELF EXEC x86_64")
    points = points_irq(profil) if profil in PLAGES_IRQ else CLASSIQUES
    debut, fin = 0x1001555, 0x10015ad
    attendu = "70d60d2613a152ddc619527bd92f3bfa88882fe162687dcf706ee55f659f9c5b"
    if profil in PLAGES_IRQ:
        # Séquences de 237 octets épinglées séparément avant la campagne.
        debut, fin = ((0x1001662, 0x100174f) if profil in MEMES_POINTS
                      else (0x1001678, 0x1001765))
        attendu = PLAGES_IRQ[profil]
    table, = struct.unpack_from("<Q", image, 32)
    taille, nombre = struct.unpack_from("<HH", image, 54)
    exiger(taille == 56, "En-tête de segment")
    plages = []
    for i in range(nombre):
        genre, droits, position, base, _, longueur = struct.unpack_from("<IIQQQQ", image, table+i*taille)
        if genre == 1 and droits & 1 and base <= debut and fin <= base + longueur:
            plages.append(image[position+debut-base:position+fin-base])
    exiger(len(plages) == 1 and empreinte(plages[0]) == attendu,
           "Séquence de fermeture différente")
    for pc in (k for k, v in points.items() if v in ("appel", "rappel")):
        exiger(plages[0][pc-debut:pc-debut+2] == b"\x0f\x05" and pc in points and pc+2 in points,
               "Appel ou retour non identifié")


def verifier_entrees_observees(provenance):
    exiger(provenance["revision"] == REV_OBSERVEE and provenance["recu"] == RECU_OBSERVE
           and provenance["elf"] == NOYAU_OBSERVE and provenance["pilote"] == PROFILS[OBSERVE],
           "Provenance de la mesure IRQ")


def pilote(elf):
    fichier, = (elf.parent / "build").glob("novaos-*/out/82574-natif.elf")
    image, noyau = fichier.read_bytes(), elf.read_bytes()
    verifier_implantation(PROFIL, image, noyau)
    if PROFIL == OBSERVE:
        import json
        recu = (BASE / "system/components/.novacoreutils.json").read_bytes()
        verifier_entrees_observees(dict(revision=json.loads(recu)["novaOS"], recu=empreinte(recu),
                                       elf=empreinte(noyau), pilote=empreinte(image)))
    return fichier


def empreintes(run):
    resultat = {}
    for nom in TRACES:
        data = (run / nom).read_bytes()
        resultat[nom] = [len(data), empreinte(data)]
    return resultat


@cache
def adresse_irq(elf):
    lignes = subprocess.check_output(
        ["/opt/homebrew/opt/llvm/bin/llvm-nm", "-C", "--defined-only", elf], text=True)
    adresse, = [int(x.split()[0], 16) for x in lignes.splitlines()
                if x.endswith(" b novaos::hardware::physical_dma::port_82574::IRQ")]
    return adresse


def jalon(d, run, journal, mode, n, elf):
    mesure = dict(etape=n, traces=empreintes(run))
    if mode in NOMINAUX:
        # Le noyau est arrêté sur son propre jalon, avant la reprise de TCG.
        brut = bytes.fromhex(d.command(f"m{adresse_irq(elf):x},8"))
        exiger(len(brut) == 8, "Lecture du suivi IRQ")
        mesure["suivi_irq"] = int.from_bytes(brut, "little")
    journal.setdefault("ordre", []).append(mesure)
    if n == 2 and mode in NOMINAUX:
        for adresse in (*POINTS, *RECEPTIONS):
            d.watch(adresse)


def reprendre(d, q, run, journal, mode):
    from multidomaines import tables
    from observateur import lecture

    while True:
        d.resume()
        pc = d.pc()
        if pc not in POINTS and pc not in RECEPTIONS:
            return
        exiger(mode in NOMINAUX, "Arrêt Ring 3 inattendu")
        # Paquet x86-64 du débogueur existant. Ne journaliser ni la clé ni le tampon.
        regs = bytes.fromhex(d.command("g"))

        def entier(i, n=8):
            exiger(len(regs) >= i+n, "Registres incomplets")
            return int.from_bytes(regs[i:i+n], "little")

        exiger(entier(128) == pc and entier(140, 4) & 3 == 3, "RIP ou privilège")
        if pc in RECEPTIONS:
            # La clé et les adresses de pile restent dans la VM. À la première
            # réception le message commence à RSP, à la seconde à RSP+128.
            phase = RECEPTIONS[pc]
            appel = phase in ("attente", "ancienne")
            premier = phase in ("attente", "livraison")
            tampon = entier(56) + (0 if premier else 128)
            code = pc if appel else pc-2
            exiger(d.command(f"m{code:x},2") == "0f05", "Instruction RECEIVE")
            if appel:
                cle = int.from_bytes(bytes.fromhex(d.command("m401058,8")), "little")
                exiger(cle and entier(40) == cle and entier(32) == tampon
                       and entier(24) == 184 and entier(0) == 0x10025, "Arguments RECEIVE")
            brut = bytes.fromhex(d.command(f"m{tampon:x},b8"))
            exiger(len(brut) == 184, "Message RECEIVE")
            if appel:
                exiger(brut == struct.pack("<IIQ", 1, 184, 2500 if premier else 1) + bytes(168),
                       "Entrée RECEIVE")
            elif premier:
                exiger(entier(0) == 0 and brut[24:] == struct.pack("<IIQQQ", 2, 0, 0, 0, 1)
                       + bytes(128), "Bit de progression reçu")
            else:
                exiger(entier(0) in (5, 10), "Ancienne racine encore utilisable")
            elf = BASE / "OS-build/vtd-remise-materielle/cargo/x86_64-unknown-none/release/novaos"
            brut_irq = bytes.fromhex(d.command(f"m{adresse_irq(elf):x},8"))
            exiger(len(brut_irq) == 8, "Observation du vecteur")
            journal.setdefault("receptions", []).append(dict(
                suivi_irq=int.from_bytes(brut_irq, "little"),
                phase=phase, pc=pc, cs=entier(140, 4), rax=entier(0),
                sortie=brut[24:].hex(), traces=empreintes(run)))
            d.remove(pc)
            continue
        nom = POINTS[pc]
        entree = nom in ("appel", "rappel")
        instruction = pc if entree else pc-2
        exiger(d.command(f"m{instruction:x},2") == "0f05", "Instruction PORTAL")
        e = dict(etape=nom, pc=pc, cs=entier(140, 4), rax=entier(0),
                 traces=empreintes(run), commande=lecture(q, 0xe0038004, 4) & 65535)
        if MESURE_MSI and nom in ("appel", "retour"):
            # Deux arrêts déjà pris pour l'opération 4. Le retour est la
            # première lecture après scellement, jamais le point atomique lui-même.
            elf = BASE / "OS-build/vtd-remise-materielle/cargo/x86_64-unknown-none/release/novaos"
            brut = bytes.fromhex(d.command(f"m{adresse_irq(elf):x},8"))
            exiger(len(brut) == 8, "Observation du vecteur à la fermeture")
            e["irq_portal"] = int.from_bytes(brut, "little")
        if entree:
            e.update(operation=int(d.command(f"m{entier(32):x},1"), 16), taille=entier(24))
        elif nom == "retour":
            e["taille"] = entier(24)
        if nom == "appel":
            # La marche multi fournit les cadres en ordre IOVA, contrôlé séparément.
            tab = tables(q, run, mode, 3)
            exiger(tab == journal["jalons"][-1]["tables"], "Domaine avant fermeture")
            cadres = tab["domaines"]["56"]["cadres"]
            e["anneaux"] = anneaux(q, run, dict(
                iova={str(i+1): p for i, p in enumerate(cadres)}, cadres_ethernet=sorted(cadres)))
        else:
            e["tables"] = tables(q, run, mode, 5)
        journal["ordre"].append(e)
        # Chaque point est à usage unique pour cette admission. La prochaine
        # reprise exécute normalement l'instruction, y compris les deux appels.
        d.remove(pc)
