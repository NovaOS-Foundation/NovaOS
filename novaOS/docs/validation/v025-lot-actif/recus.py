# SPDX-License-Identifier: MIT
"""Relier les deux exécutions, leurs produits, l'assemblage et les verdicts hors ligne."""
from hashlib import sha256
import json
from pathlib import Path
import sys


def exige(ok, message):
    if not ok:
        raise ValueError(message)


def empreinte(p):
    return sha256(p.read_bytes()).hexdigest()


def lire(p):
    return json.loads(p.read_bytes())


def magasins(q, arm):
    bases = {"PK", "KEK", "db", "dbx"}
    exige(q["copie_supprimee"] and q["verrou_libere"] and not q["avant_ouverture"], "fin Q35")
    exige(set(q["bases"]) == bases | {"SecureBootEnable", "CustomMode"}, "bases Q35")
    contrôle, = q["controles"]
    exige(contrôle["bases_verifiees"] and contrôle["avant"] == q["original"], "contrôle Q35")
    exige(contrôle["initialisations"] == {"certdb": "04000000", "VendorKeysNv": "01"}, "OVMF")
    exige(arm["retrait"] and arm["avant"] == arm["apres"] and "liberation" in arm["verrou"],
          "fin ArmVirt")
    for borne in ("avant", "apres"):
        exige(arm["controle"][borne]["bases"] == dict.fromkeys(bases, "absente"), "bases ArmVirt")


def reçus(a, sortie):
    racine = a / "net4"
    référence = (a / "mesure").read_text().strip()
    q = lire(racine / "q35/entrees.json")
    arm = lire(racine / "arm/controle.json")
    magasins(lire(racine / "q35/retrait.json"), arm)
    exige(q["revision"] == arm["revision"] == référence, "révision")
    exige(q[".novacoreutils.json"] == arm["recu"] == empreinte(racine / "tech.json"), "assemblage")
    mesures = dict(NovaOS=référence, assemblage=arm["recu"])
    for nom, isa, cible, produits in (
        ("q35", "Ring3", "x86_64-unknown-none",
         {"novaos": q["novaos"], "novaos.stripped": q["NOVAOS.ELF"], "acteur.elf": q["acteur.elf"]}),
        ("arm", "EL0", "aarch64-unknown-none-softfloat",
         {"novaos": arm["kernel"], "acteur.elf": arm["acteur"]}),
    ):
        dossier = a / "produits" / cible
        for fichier, h in produits.items():
            exige(empreinte(dossier / fichier) == h, fichier)
            if fichier != "acteur.elf":
                exige((dossier / fichier).read_bytes().count((dossier / "acteur.elf").read_bytes()) == 1,
                      "acteur incorporé")
        s = racine / nom / "serie.log"
        fin = s.read_bytes().splitlines()[-1]
        exige(fin.startswith(b"SMP arret motif=normal ") and fin.endswith(b"absents=0x0 muets=0x0"), "arrêt")
        p = sortie / nom
        b = lire(p / "bilan.json")
        pages = lire(p / "pages-valides")
        avis = lire(p / "notifications")
        exige(empreinte(s) == pages["sha256"] == avis["sha256"] == b["sha256"], "série")
        exige(pages["niveau"] == b["niveau"] == isa and pages["profil"] == "net4", "profil")
        exige(all(avis[k] == v for k, v in b["avis"].items()), "notifications")
        exige((p / "contre-valides").read_text().strip() == "793 altérations refusées", "NET4")
        exige((p / "negatifs-valides").read_text().rstrip().endswith(" 30 altérations refusées"), "isolation")
        exige(pages["refus_hors_ligne"] == 54 and avis["refus_hors_ligne"] == 20, "contre-épreuves")
        comptes = {}
        for famille in ("TGP", "ALX"):
            actifs = [x for x in b["lots"] if 10 <= x["g"] < 20 and x["famille"] == famille]
            comptes[famille] = dict(soldés=[sum(x[k] for x in actifs) for k in ("tx", "rx")],
                                    dettes_par_sens=sum(x["dette_par_sens"] for x in actifs),
                                    rendus=[x["g"] for x in actifs if x["rendu"]],
                                    conservés=[x["g"] for x in actifs if not x["rendu"]])
        mesures[nom] = dict(produits=produits, série=b["sha256"], bilan=empreinte(p / "bilan.json"),
                            totaux=b["totaux"], actifs=comptes, avis=b["avis"],
                            refus_lot=b["altérations_refusées"])
    for k in ("totaux", "actifs", "avis", "refus_lot"):
        exige(mesures["q35"][k] == mesures["arm"][k], k)
    return mesures


if __name__ == "__main__":
    print(json.dumps(reçus(*map(Path, sys.argv[1:])), indent=2, ensure_ascii=False))
