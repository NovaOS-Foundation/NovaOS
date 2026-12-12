# SPDX-License-Identifier: MIT
"""Garde structurelle de la variante privée ethernet-oem-observe-ram.

Sur l'assemblage vérifié, contrôler les dépendances directes des fonctions
identifiées. Cette garde lexicale ne remplace ni rustc ni les contre-épreuves
exécutées sur les vraies décisions. Seuls les retraits de code historique
explicitement annotés pour ce profil sont admis par le lecteur.
"""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys


NATIF = "novaOS/kernel/src/hardware/physical_dma/natif.rs"
REGIE = "novaOS/tests/vtd_natif/invite_oem.rs"
FIN = "novaOS/tests/vtd_natif/fin_activite.rs"
HISTORIQUE = re.compile(
    r"#\s*\[\s*cfg\s*\(\s*not\s*\(\s*(?:oem_observe_ram|feature\s*=\s*OBSERVE)"
    r"\s*\)\s*\)\s*\]\s*")
INTERDIT = re.compile(
    r"\b(?:mode|scenario|cas|stimulus|defaut|injection|pair|pair_novanet|"
    r"station_oem|offres|autonomes|fin_tx|soldes_attendus|stimuler_retrait)\b|"
    r"\.\s*(?:decaler_identite|perdre_origine_tx|decaler_pose)\b|"
    r"\b(?:21|22|26|27|31|257|258|513|514)(?:u(?:8|16|32|64|size))?\b",
    re.IGNORECASE)


def exiger(ok, objet):
    if not ok:
        raise ValueError(objet)


def source(texte):
    texte = texte.replace('"ethernet-oem-observe-ram"', "OBSERVE")
    # Les accolades des chaînes de trace ne délimitent pas les blocs Rust.
    return re.sub(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\])*"', " ", texte, flags=re.S)


def fin_bloc(texte, debut):
    profondeur = 1
    for m in re.finditer(r"[{}]", texte[debut+1:]):
        profondeur += 1 if m[0] == "{" else -1
        if profondeur == 0:
            return debut + 1 + m.end()
    raise ValueError("Bloc incomplet")


def actif(corps):
    # Dans les fonctions communes, seules les instructions et les blocs
    # marqués not(oem_observe_ram) ou not(feature=...) sont écartés.
    while m := HISTORIQUE.search(corps):
        # Le contrôle historique du suffixe est un bras distinct du match
        # de surveiller. Sa forme est bornée avant le dernier cas par défaut.
        bras = re.match(r"Geste::Observer\s*\|\s*Geste::Solder\b[^{};]*?\),\s*(?=_\s*=>)",
                        corps[m.end():])
        if bras:
            corps = corps[:m.start()] + corps[m.end()+bras.end():]
            continue
        delim = re.search(r"[;{]", corps[m.end():])
        exiger(delim, "Borne du code historique")
        i = m.end() + delim.start()
        fin = i+1 if delim[0] == ";" else fin_bloc(corps, i)
        corps = corps[:m.start()] + corps[fin:]
    return corps


def fonction(texte, nom):
    candidats = []
    for m in re.finditer(rf"\bfn\s+{nom}\b", texte):
        if any(a.end() == m.start() for a in HISTORIQUE.finditer(texte[:m.start()])):
            continue
        i = texte.index("{", m.end())
        if nom == "observer" and "Domaine" not in texte[m.end():i]:
            continue  # La lecture de registre du titre relève d'un autre type.
        candidats.append(actif(texte[m.start():fin_bloc(texte, i)]))
    exiger(len(candidats) == 1, (nom, "corps actif non unique", len(candidats)))
    return candidats[0]


def verifier_champs(texte):
    forme = re.sub(r"\s+", "", texte)
    exiger("structLectureCarte{pubcible:acquits::Cible,pubcauses:u32,"
           "pubconsommateur_tx_alx:Option<u16>,}" in forme and
           "#[cfg(feature=OBSERVE)]pub(crate)useLectureCarteasEtatCarte;" in forme,
           "LectureCarte doit rester bornée à la cible, aux causes et au consommateur ALX")


def independant(nom, corps, regie=False):
    m = INTERDIT.search(corps)
    exiger(not m, (nom, "dépendance au scénario", m and m[0]))
    if regie:
        # File::fins est propre au suivi des événements. Seuls les champs de
        # Regie désignent les totaux produits directement par le modèle.
        # La boucle de trace écrit un miroir pour la console. Elle ne
        # doit jamais en lire les valeurs pour prendre une décision.
        corps = re.sub(r"for\s*\(a,\s*x\)\s*in\s*o\.comptes\.iter\(\)\.zip\(\[[\w.,\s]+\]\)"
                       r"\s*\{\s*a\.store\(x,\s*SeqCst\);\s*\}", "", corps)
        exiger(not re.search(r"\bself\s*\.\s*(?:fins|longueurs)\b|\.\s*comptes\b", corps),
               (nom, "rangs du modèle ou relecture des totaux de diagnostic"))


def verifier_sources(natif, regie, retrait):
    n, r, f = map(source, (natif, regie, retrait))
    verifier_champs(n)
    controles = {}
    for nom in ("fin", "mesurer", "observer", "verifier_cases", "operation_active",
                "clore_port", "rendre_apres_controle"):
        controles[nom] = fonction(n, nom)
        independant(nom, controles[nom])
    for nom in ("concordent", "complet", "verifier_activite", "carte", "surveiller", "verifier_suffixe",
                "noter_recolte", "verifier_sans_tx", "immobiliser", "repos_actif", "drainer",
                "purger_irq", "files", "corroborer", "fermer_sources", "solder_prets",
                "confirme_scellement"):
        controles[nom] = fonction(r, nom)
        independant(nom, controles[nom], regie=True)
    avant_tests, tests = re.split(r"#\[cfg\(test\)\]\s*mod\s+tests\s*\{", f)
    exiger(tests, "Module des tests de retrait")
    independant("fin_activite", avant_tests)
    pont = avant_tests.partition("impl Regie")[2]
    exiger(pont, "Liaison de la régie au contrôle de fin")
    independant("Regie active", pont, regie=True)
    # Rejeter aussi la disparition d'un appel essentiel, même si les noms
    # des anciennes variables du scénario restent absents.
    liaisons = {
        "mesurer": ("self.journal.comptes()", "case.fin(", "echantillon()?==avant"),
        "operation_active": ("f.mesurer(", "Action::Solder", "f.journal.noter(",
                             ".journal.rapprocher(", ".verifier_sans_tx(", ".noter_recolte("),
        "clore_port": ("retrait::terminer(", ".scelle_avec(avis)", "Phase::Retrait(Rendre)"),
        "rendre_apres_controle": ("liberer_pages(",),
        "concordent": (".concordance_active(",),
        "verifier_activite": (".borne_active(",),
        "verifier_sans_tx": (".sans_tx_actif(",),
        "noter_recolte": (".recolte_active(",),
        "drainer": (".constat_actif(",),
        "solder_prets": (".constat_actif(",),
    }
    for nom, appels in liaisons.items():
        code = re.sub(r"\s+", "", controles[nom])
        for appel in appels:
            exiger(appel in code, (nom, "appel attendu", appel))
    return sorted(controles)


def controler(chemins):
    sources = [p.read_text() for p in chemins]
    fonctions = verifier_sources(*sources)
    # Injections hors ligne en mémoire sur les corps originaux des trois
    # fournisseurs. Aucun fichier, même temporaire, n'est réécrit.
    mutations = (
        (0, "pub causes: u32,", "pub causes: u32, pub fins: [u64; 2],", "LectureCarte"),
        (0, "let avant = echantillon()?;", "let avant = echantillon()?; let _ = scenario;", "mesurer"),
        (0, "Action::Solder", "if q.rang == 513 { return refus; } Action::Solder", "operation_active"),
        (1, "self.concordance_active(b)", "self.pair.bilan(); self.concordance_active(b)", "concordent"),
        (1, "self.sans_tx_actif()", "self.fins[0]; self.sans_tx_actif()", "verifier_sans_tx"),
        (1, "self.borne_active(etape, b)?;", "self.borne_active(etape, b)?; self.mode;", "verifier_activite"),
        (1, "self.constat_actif()?;", "self.etat.observations.comptes(); self.constat_actif()?;", "drainer"),
        (1, "self.avant[i].prendre", "self.fins[i]; self.avant[i].prendre", "surveiller"),
        (2, "self.files[0] == File::default()", "self.defaut.is_none()", "fin_activite"),
    )
    for k, avant, apres, nom in mutations:
        copie = sources.copy()
        exiger(avant in copie[k], ("Ancre de mutation", nom))
        copie[k] = copie[k].replace(avant, apres)
        try:
            verifier_sources(*copie)
        except ValueError as e:
            exiger(nom in str(e), ("Autre refus", nom, e))
        else:
            raise AssertionError(("Altération indue acceptée", nom))
    return dict(fonctions=fonctions, mutations=len(mutations),
                sha256={p.name: sha256(p.read_bytes()).hexdigest() for p in chemins})


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("test_separation_oem.py <racine-assemblage-verifie>")
    print(json.dumps(controler([Path(sys.argv[1]) / f for f in (NATIF, REGIE, FIN)]),
                     indent=2, ensure_ascii=False))
