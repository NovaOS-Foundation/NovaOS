# SPDX-License-Identifier: MIT
"""Relire la réception Darwin du domaine vide, sans importer le modèle."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys


def exiger(condition, message):
    if not condition:
        raise ValueError(message)


def valider(log):
    cas = "Accord Perte PerteAuTitre CarteAmont PeriodeEtrangere SansLiaison Demarrage Generation Carte Agent Fonction CleEfi Titulaire Incarnation Canal Noeud Endpoint Jeton DemarrageCourt Profil Did Reserve Dette"
    incidents = "Aucun SansSend Sortie SortieAvantDecision RevocationRetour NoeudRetour Concurrent DernierePage SansGel EpoqueRetour RuptureDecision RuptureRetour UniteEtrangere EtatUnite"
    incidents = incidents.split() + [f"SansProtection({i})" for i in range(5)]
    # La première ligne de chaque test suit le nom écrit par libtest.
    lignes = [s.rsplit(" ... ", 1)[-1] for s in log.splitlines()]
    historiques = [s for s in lignes if s.startswith("Continuité ")]
    exiger(len(historiques) == 76 and all("depots=0 rendus=0 voisin=intact " in s
                                         for s in historiques), "témoin réservé")
    mesures = []
    for famille, alx, reserve in (("TGP", "false", 273), ("ALX", "true", 274)):
        noms = []
        bornes = []
        for s in lignes:
            if s.startswith("froid famille=" + famille + " "):
                m = re.fullmatch(r"froid famille=\w+ cas=(\w+) issue=(.+) reprise=refusee cadres=(\d+) rendus=0", s)
                exiger(m, s)
                nom, verdict, cadres = m.groups()
                exiger(int(cadres) == (reserve if nom == "Reserve" else 10), s)
                noms.append(nom)
            elif s.startswith("FROID alx=" + alx + " "):
                m = re.fullmatch(r"FROID alx=\w+ incident=(\S+) verdict=(.+)", s)
                exiger(m, s)
                nom, verdict = m.groups()
                bornes.append(nom)
            else:
                continue
            if nom in ("Accord", "Aucun"):
                exiger(verdict == "Ok(())", s)
            else:
                exiger(re.fullmatch(r'Err\("[^"]+"\)', verdict), s)
            mesures.append(s)
        exiger(Counter(noms) == Counter(cas.split()), famille)
        exiger(Counter(bornes) == Counter(incidents), famille)
    exiger(sum(s.startswith(("FROID ", "froid ")) for s in lignes) == len(mesures), "famille inconnue")
    exiger(log.count("test result: ok. 12 passed; 0 failed; 0 ignored") == 1, "suite incomplète")
    return sorted(mesures)


def contre_epreuves(bloc):
    for initial, nouveau in [
        ("cas=Reserve", "cas=Dette"),
        ("incident=Sortie ", "incident=RevocationRetour "),
        ("reprise=refusee", "reprise=OK"),
        ("cadres=273", "cadres=10"),
        ("depots=0 rendus=0", "depots=0 rendus=1"),
        ("cadres=10 rendus=0", "cadres=10 rendus=1"),
        ("cas=Accord issue=Ok(())", 'cas=Accord issue=Err("non")'),
        ('incident=Sortie verdict=Err("Child ou SEND indisponible")', "incident=Sortie verdict=Ok(())"),
        ("12 passed", "11 passed"),
    ]:
        exiger(initial in bloc, initial)
        try:
            valider(bloc.replace(initial, nouveau, 1))
        except ValueError:
            continue
        raise ValueError(f"mutation admise {initial}")


def lire(a):
    texte = (a / "froid.log").read_text()
    parties = re.split(r"(?m)^(aarch64|x86_64) doubler E0382$", texte)
    exiger(len(parties) == 5 and parties[1::2] == ["aarch64", "x86_64"], "séparation ISA")
    temoins = re.findall(r"Continuité .*", (a / "continuite.log").read_text())
    exiger(re.findall(r"Continuité .*", texte) == temoins, "témoins historiques divergents")
    rapports = []
    for cpu, suffixe in zip(parties[1::2], parties[2::2]):
        for cle, code in (("fabriquer", "E0451"), ("piece_froide", "E0451"),
                          ("prise_double", "E0382"), ("lien_double", "E0382"),
                          ("confrontation_double", "E0382"), ("titre_lu", "E0308")):
            exiger(suffixe.splitlines().count(f"{cpu} {cle} {code}") == 1, cle)
        rapports.append(valider(suffixe))
        contre_epreuves(suffixe)
        print(cpu, len(rapports[-1]), hashlib.sha256("\n".join(rapports[-1]).encode()).hexdigest())
    exiger(rapports[0] == rapports[1], "écart entre ISA")
    x = (a / "plateformes-arm64.log").read_bytes()
    exiger(x == (a / "plateformes-x86_64.log").read_bytes(), "rapports différents")
    pc = json.loads(x)["plateformes"]
    for famille, nombre in (("TGP", 40), ("ALX", 30)):
        p = pc[famille]
        exiger(p["admission"] is False and p["refus_alias"] == nombre, famille)
        exiger(p["veto_gm107"] is (famille == "ALX"), famille)
    exiger("48 sélecteurs" in (a / "abi").read_text(), "ABI")
    print("Deux familles, décisions concordantes, 9 mutations refusées par ISA, 40 + 30 refus, GM107, 48 sélecteurs")


if __name__ == "__main__":
    lire(Path(sys.argv[1]))
