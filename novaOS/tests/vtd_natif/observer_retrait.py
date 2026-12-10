# SPDX-License-Identifier: MIT
"""Points de lecture du seul pilote Q35 identifié. Aucun registre invité écrit."""
from functools import cache
import os
import struct
import subprocess

from mesure_foundation import anneaux, empreinte, exiger

# Sélection avant lecture, jamais de repli selon les octets rencontrés.
PROFILS = {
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
# Deux instructions syscall et leurs retours dans natif::fermer, ELF EXEC fixe.
POINTS = {0x100156c: "appel", 0x100156e: "retour",
          0x100159a: "rappel", 0x100159c: "refus"}
NOMINAUX = ("multi-msi", "multi-msix")
CAS = (*NOMINAUX, "multi-faute", "multi-piloteperdu", "irqinattendue")
TRACES = ("serie.log", "qemu.log", "ethernet.pcap")


def verifier_implantation(profil, image, noyau):
    exiger(profil in PROFILS and empreinte(image) == PROFILS[profil] and noyau.count(image) == 1,
           "Pilote ou implantation différente, revoir les points avant campagne")
    # Les ELF admis ont été désassemblés séparément. Vérifier la plage
    # exécutable commune depuis la préparation du message jusqu'au second verdict.
    exiger(image[:6] == b"\x7fELF\x02\x01" and struct.unpack_from("<HH", image, 16) == (2, 62),
           "ELF EXEC x86_64")
    debut, fin = 0x1001555, 0x10015ad
    table, = struct.unpack_from("<Q", image, 32)
    taille, nombre = struct.unpack_from("<HH", image, 54)
    exiger(taille == 56, "En-tête de segment")
    plages = []
    for i in range(nombre):
        genre, droits, position, base, _, longueur = struct.unpack_from("<IIQQQQ", image, table+i*taille)
        if genre == 1 and droits & 1 and base <= debut and fin <= base + longueur:
            plages.append(image[position+debut-base:position+fin-base])
    exiger(len(plages) == 1 and empreinte(plages[0]) ==
           "70d60d2613a152ddc619527bd92f3bfa88882fe162687dcf706ee55f659f9c5b",
           "Séquence de fermeture différente")
    for pc in (0x100156c, 0x100159a):
        exiger(plages[0][pc-debut:pc-debut+2] == b"\x0f\x05" and pc in POINTS and pc+2 in POINTS,
               "Appel ou retour non identifié")


def pilote(elf):
    fichier, = (elf.parent / "build").glob("novaos-*/out/82574-natif.elf")
    verifier_implantation(PROFIL, fichier.read_bytes(), elf.read_bytes())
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
        for adresse in POINTS:
            d.watch(adresse)


def reprendre(d, q, run, journal, mode):
    from multidomaines import tables
    from observateur import lecture

    while True:
        d.resume()
        pc = d.pc()
        if pc not in POINTS:
            return
        exiger(mode in NOMINAUX, "Arrêt Ring 3 inattendu")
        # Paquet x86-64 du débogueur existant. Ne journaliser ni la clé ni le tampon.
        regs = bytes.fromhex(d.command("g"))

        def entier(i, n=8):
            exiger(len(regs) >= i+n, "Registres incomplets")
            return int.from_bytes(regs[i:i+n], "little")

        exiger(entier(128) == pc and entier(140, 4) & 3 == 3, "RIP ou privilège")
        nom = POINTS[pc]
        entree = nom in ("appel", "rappel")
        instruction = pc if entree else pc-2
        exiger(d.command(f"m{instruction:x},2") == "0f05", "Instruction PORTAL")
        e = dict(etape=nom, pc=pc, cs=entier(140, 4), rax=entier(0),
                 traces=empreintes(run), commande=lecture(q, 0xe0038004, 4) & 65535)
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
