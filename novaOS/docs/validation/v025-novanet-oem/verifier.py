# SPDX-License-Identifier: MIT
"""Relire les séries archivées sans créer de VM ni importer de code de l'archive."""
import hashlib
import json
from pathlib import Path
import sys

RACINE = Path(__file__).resolve().parents[4]
OUTILS = RACINE / "novaOS/tests/vtd_natif"
sys.path.insert(0, str(OUTILS))
import isolation_q35
import oem_avis_q35
from test_novanet_oem import campagne as contre_epreuves

INITIAL = "230acd56b245a1e0aad9da6a26b41b2f8dabab18"
MESURE = "abe19e27367dc6db1b13cd9d0e1224dd4478ff94"
FOURNISSEURS = {
    "novaKernel": "e102bfa0831d94ccbe1266e60394ac49b32ebff0",
    "novaDrivers": "284fee3846a2845de65911256a4d9ba4e844a11f",
    "novaNet": "89478d0fb7b2bf7552d6a9f129e5cadb15dc3167",
}
FAMILLES = ("tgp", "alx")
CLES = {"PK", "KEK", "db", "dbx"}


def exiger(ok, objet):
    if not ok:
        raise ValueError(objet)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def lire(p):
    return json.loads(p.read_bytes())


def paires(p):
    return [l.split("  ", 1) for l in p.read_text().splitlines()]


def produits(a, numero, arm=False):
    d = a / (f"elf-{numero}" + ("-arm" if arm else ""))
    noms = ("novaos", "acteur.elf")
    h = {k: sha(d / k) for k in noms}
    exiger(h == {n: s for s, n in paires(d / "empreintes")}, d)
    noyau, acteur = [(d / n).read_bytes() for n in noms]
    for b in (noyau, acteur):
        exiger(b[:6] == b"\x7fELF\x02\x01" and int.from_bytes(b[18:20], "little")
               == (183 if arm else 62), d)
    exiger(noyau.count(acteur) == 1, d)
    exiger((b"NOVA descripteur" in noyau) == (numero in (1, 2)), d)
    return h


def controle_q35(d, noms):
    r = lire(d / "retrait.json")
    exiger(r["copie_supprimee"] and r["verrou_libere"] and not r["avant_ouverture"], d)
    exiger([c["essai"] for c in r["controles"]] == noms, d)
    precedent = r["original"]
    for c in r["controles"]:
        p = d if noms == ["isolation"] else d / c["essai"]
        v = lire(p / "controle.json")
        exiger(c["bases_verifiees"] and v["verrou_libere"] and c["avant"] == precedent, p)
        exiger(c["initialisations"] == {"certdb": "04000000", "VendorKeysNv": "01"}, p)
        for k in ("avant", "apres"):
            m = v["ovmf"][k]
            exiger(m["fichier"] == c[k] and CLES <= m["bases"].keys()
                   and m["bases"] == r["bases"], p)
        precedent = c["apres"]


def gel(d, pieces):
    fige = paires(d / "fige")
    attendu = [nom + ": OK" for _, nom in fige]
    for p in pieces:
        for x in ("avant", "apres"):
            exiger((p / x).read_text().splitlines() == attendu, p)
    for p in d.glob("*.py"):
        exiger(any(Path(n).name == p.name and s == sha(p) for s, n in fige), p)
        exiger(sha(p) == sha(OUTILS / p.name), p)
    return fige


def verifier_vm(c, arm):
    exiger(c[c.index("-nic")+1] == "none" and c[c.index("-m")+1] == "384"
           and c[c.index("-smp")+1] == "1", c)
    machine = c[c.index("-machine")+1]
    if arm:
        exiger(machine == "virt,gic-version=2", c)
    else:
        exiger(machine.startswith("q35,") and any(x.startswith("virtio-blk-pci,") for x in c), c)


def chargeur(modele, conf, attendu):
    marque = b"++CONFIG_B2SUM_SIGNATURE++"
    exiger(modele.count(marque) == 1, "signature Limine")
    i = modele.index(marque) + len(marque)
    exiger(modele[i:i+128] == b"0"*128, "origine Limine")
    h = hashlib.sha256(modele[:i])
    h.update(hashlib.blake2b(conf).hexdigest().encode("ascii"))
    h.update(modele[i+128:])
    exiger(h.hexdigest() == attendu, "chargeur Q35 ou configuration modifiés")


def q35(a, d, p, i, elf, fige):
    e = lire(p / "entrees.json")
    v = lire(p / "controle.json")["ovmf"]
    verifier_vm(v["commande"], False)
    exiger(e["revision"] == (INITIAL if i == 1 else MESURE), p)
    exiger(e[".novacoreutils.json"] == sha(a / f"provenance-{i}.json"), p)
    exiger(e["NOVAOS.ELF"] == sha(d / "NOVAOS.ELF"), p)
    for k, valeur in elf.items():
        exiger(valeur == e[k] and any(Path(n).name == k and s == valeur for s, n in fige), p)
    modele = a / "limine-modele.efi"
    exiger([s for s, n in fige if Path(n).name == "BOOTX64.EFI"] == [sha(modele)], p)
    chargeur(modele.read_bytes(), (p / "limine.conf").read_bytes(), e["BOOTX64.EFI"])
    if i >= 5:
        exiger(sha(p / "BOOTX64.EFI") == e["BOOTX64.EFI"], p)
    return dict(image=e["image"], efi=e["BOOTX64.EFI"], charge=e["NOVAOS.ELF"])


def oem(a, i, nom, cas):
    d = a / f"{nom}-{i}"
    controle_q35(d, cas)
    fige = gel(d, [d])
    elf = produits(a, i)
    exiger({x.parent.name for x in d.glob("*/serie.log")} == set(cas), d)
    cas_lus = {}
    for x in cas:
        p = d / x
        res = q35(a, d, p, i, elf, fige)
        conf = (p / "limine.conf").read_text()
        exiger("cmdline: ethernet-oem-ram-" + x + "\n" in conf and
               hashlib.blake2b((d / "NOVAOS.ELF").read_bytes()).hexdigest() in conf, x)
        serie = p / "serie.log"
        t = serie.read_text(errors="replace")
        res["serie"] = sha(serie)
        if i == 1:
            exiger(res["serie"] == "29641cf67895a905abf9e2acfb6a7fdc03639eb9f8830aceb23e36edd3d2628d"
                   and "op=3 rx=false issue=Conserve(Reprise) comptes=[1, 1, 0, 0, 0, 0]" in t
                   and "SMP arret motif=panique" in t and "rendu=true" not in t, x)
            try:
                oem_avis_q35.relire(t, x, lien_requis=True)
            except ValueError:
                res["echec"] = "Conserve(Reprise)"
            else:
                raise ValueError("panique acceptée")
        else:
            bilan = oem_avis_q35.relire(t, x, lien_requis=True)
            exiger(bilan == lire(p / "controle.json")["ovmf"]["resultat"], x)
            res["bilan"] = bilan
        cas_lus[x] = res
    return dict(elf=elf, cas=cas_lus)


def net4(a, i, nom):
    d = a / f"{nom}-{i}"
    controle_q35(d / "q35", ["isolation"])
    fige = gel(d, [d / "q35", d / "arm"])
    resultats = {}
    for arch in ("q35", "arm"):
        p = d / arch
        arm = arch == "arm"
        elf = produits(a, i, arm)
        v = lire(p / "controle.json")
        if arm:
            exiger(v["revision"] == MESURE and v["recu"] == sha(a / f"provenance-{i}.json"), p)
            exiger(v["avant"] == v["apres"] and v["retrait"] and "liberation" in v["verrou"], p)
            for x in ("avant", "apres"):
                exiger(v["controle"][x]["bases"] == dict.fromkeys(CLES, "absente"), p)
            verifier_vm(v["commande"], True)
            exiger((v["kernel"], v["acteur"]) == (elf["novaos"], elf["acteur.elf"]), p)
            exiger(all(any(Path(n).name == k and s == h for s, n in fige) for k, h in elf.items()), p)
            res = dict(image=v["cd"])
        else:
            res = q35(a, d, p, i, elf, fige)
            v = v["ovmf"]
        s = p / "serie.log"
        b = isolation_q35.relire(s.read_text(errors="replace"), "EL0" if arm else "Ring3")
        exiger(json.loads(json.dumps(b)) == v["resultat"] and b["net4"], p)
        exiger(("renegociation" in b) == (i == 6), p)
        res.update(serie=sha(s), elf=elf, cycles=b["cycles"], processus=b["processus"],
                   net4=len(b["net4"]), prives=b["prives"], vitesses=len(b.get("vitesses", [])),
                   renegociation=len(b.get("renegociation", [])))
        resultats[arch] = res
    return resultats


def hotes(a):
    d = a / "hotes-2"
    abi = (d / "abi").read_text()
    exiger("Ran 9 tests" in abi and "Ran 5 tests" in abi and "48 sélecteurs" in abi
           and abi.count("\nOK\n") == 2, "registre ABI")
    exiger("auto familles=2 modes=3 transitions=6" in (d / "dialogue.log").read_text(), "lien")
    exiger((d / "service.log").read_text().count("ok. 3 passed; 0 failed") == 2, "statut")
    chaine = (a / "chaine-2.log").read_text()
    exiger("Ran 3 tests" in chaine and chaine.rstrip().endswith("OK"), "filiation")
    exclusions = {"arm": "réservé à Q35", "live-admission-a8": "incompatible avec LIVE_ADMISSION_A8",
                  "photo-decodeurs": "incompatible avec COLLECTE_PCI",
                  "vtd-natif-q35": "incompatible avec MATERIEL_LAB",
                  "voisin-oem-q35": "incompatible avec le voisin hybride",
                  "ethernet-net4-ram": "incompatible avec ETHERNET_NET2_RAM"}
    for nom, motif in exclusions.items():
        exiger(motif in (a / "isolement-2" / nom).read_text(), nom)
    tests = {"fixe": 4, "automatique": 6, "renegociation": 10, "oem": 3,
             "auto-oem": 7, "nova-oem": 12, "service": 3, "novanet": 5}
    produits_hotes = {}
    for cpu in ("aarch64", "x86_64"):
        p = d / cpu
        for nom, nombre in tests.items():
            exiger(f"ok. {nombre} passed; 0 failed" in (p / (nom + ".log")).read_text(), nom)
        f = a / "bords" / ("assemble-" + cpu)
        exiger("ok. 2 passed; 0 failed" in f.with_suffix(".log").read_text(), cpu)
        exiger(paires(f.with_suffix(".sha256"))[1][0] == sha(OUTILS / "bords_novanet.rs"), cpu)
        h = {n: sha(p / n) for n in [*tests, "vitesse_service"]}
        exiger(h == {n: s for s, n in paires(p / "empreintes")}, p)
        produits_hotes[cpu] = h
    return dict(binaires=produits_hotes, tests_par_isa=dict(**tests, vitesse_service=3, bords=2),
                exclusions=exclusions, registre=sha(d / "abi"), filiation=sha(a / "chaine-2.log"))


def verifier(a):
    exiger(sys.flags.optimize == 0, "assertions nécessaires aux lecteurs")
    cible = lire(a / "provenance-2.json")
    fournisseurs = {k: v["commit"] for k, v in cible.items() if k != "novaOS"}
    exiger(len(fournisseurs) == 9 and all(fournisseurs[k] == v for k, v in FOURNISSEURS.items()), cible)
    for i in range(1, 7):
        rev = INITIAL if i == 1 else MESURE
        provenance = lire(a / f"provenance-{i}.json")
        exiger((a / f"mesure-{i}").read_text().strip() == rev == provenance["novaOS"], i)
        if i > 1:
            exiger(provenance == cible, i)
            lignes = paires(a / f"locks-{i}")
            exiger(len(lignes) == 9 and {k: h for h, k in lignes} == {
                str(p.relative_to(RACINE)): sha(p) for p in (RACINE / "components").glob("*.lock.json")
            }, i)
    essais = ["nova-" + p + "-" + f for p in ("mille", "cent", "dix", "reprise", "due") for f in FAMILLES]
    echec = oem(a, 1, "novanet", essais[:1])
    nouveau = oem(a, 2, "novanet", essais)
    exiger(echec["elf"]["acteur.elf"] == nouveau["elf"]["acteur.elf"], "acteur du correctif")
    baux = [b for x in nouveau["cas"].values() for b in x["bilan"]["baux"]]
    comptes = [sum(col) for col in zip(*(b["comptes"] for b in baux), strict=True)]
    exiger(len(baux) == 12 and sum(b["rendu"] for b in baux) == 10
           and comptes == [262, 262, 262, 202, 200, 200], comptes)
    fixe = oem(a, 3, "oem", ["trames-" + f for f in FAMILLES])
    auto = oem(a, 4, "oem-auto", ["auto-" + p + "-" + f for p in ("mille", "descente") for f in FAMILLES])
    communes = {p: net4(a, i, p) for i, p in ((5, "net4"), (6, "renegociation"))}
    comparaisons = {}
    for nom, m in lire(a / "comparaisons.json").items():
        x, y = m["avant"], m["apres"]
        exiger(sha(a / nom) == y["sha256"] and x["isa"] == y["isa"], nom)
        comparaisons[nom] = dict(reference=m["reference"], revision=m["revision"],
                                  avant=x["sha256"], apres=y["sha256"],
                                  entree_identique=x["entry"] == y["entry"],
                                  charges_identiques=x["load"] == y["load"])
    exiger(len(comparaisons) == 12, "comparaisons ELF")
    tests = hotes(a)
    mutations = contre_epreuves(a / "novanet-2", essais)
    exiger(mutations == lire(a / "contre-2.json") == lire(a / "pair/mutations-2.json"), "mutations")
    totaux = {k: sum(x[k] for x in mutations.values()) for k in ("champs", "octets", "ordre")}
    return dict(mesure=MESURE, fournisseurs=fournisseurs, revision_initiale=INITIAL,
                echec=echec, novanet=nouveau, comptes=comptes, mutations=totaux,
                fixe=fixe, automatique=auto, communs=communes, hotes=tests, comparaisons=comparaisons)


if __name__ == "__main__":
    print(json.dumps(verifier(Path(sys.argv[1])), indent=2, sort_keys=True, ensure_ascii=False))
