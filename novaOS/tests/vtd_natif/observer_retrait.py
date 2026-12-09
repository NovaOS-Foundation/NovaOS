# SPDX-License-Identifier: MIT
"""Points de lecture du seul pilote Q35 identifié. Aucun registre invité écrit."""
from functools import cache
import subprocess

from mesure_foundation import anneaux, empreinte, exiger

PILOTE = "723a2278c96101677c24e0d1f7c4bb7fbb79e21bd10c6ed19700b326bb3b3c51"
# Deux instructions syscall et leurs retours dans natif::fermer, ELF EXEC fixe.
POINTS = {0x100156c: "appel", 0x100156e: "retour",
          0x100159a: "rappel", 0x100159c: "refus"}
NOMINAUX = ("multi-msi", "multi-msix")
CAS = (*NOMINAUX, "multi-faute", "multi-piloteperdu", "irqinattendue")
TRACES = ("serie.log", "qemu.log", "ethernet.pcap")


def pilote(elf):
    fichier, = (elf.parent / "build").glob("novaos-*/out/82574-natif.elf")
    image = fichier.read_bytes()
    exiger(empreinte(image) == PILOTE and elf.read_bytes().count(image) == 1,
           "Pilote ou implantation différente, revoir les points avant campagne")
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
