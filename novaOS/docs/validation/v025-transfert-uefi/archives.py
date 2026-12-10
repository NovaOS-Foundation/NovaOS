# SPDX-License-Identifier: MIT
"""Relecture privée ciblée. Ne produit ni titre, ni identifiant de personne ou de machine."""
import collections
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "boot/collecte-pci"))
import relire

GROUPS = ("collecte-groupee/collectes", "attribution-pi/collectes",
          "confinement/collectes", "remise-ethernet/physique", "courtier-passif/physique/rapports")
PROFILES = {
    "D": ("0000:00:1f.6", 0x15fc8086, 0x84400000, 0x20000, 0x100006),
    "M": ("0000:03:00.0", 0xe0a11969, 0xdf100000, 0x40000, 0x100007),
}


def require(ok, label):
    if not ok:
        raise ValueError(label)


def one(items):
    item, = items
    return item


def pairs(items):
    require(len(dict(items)) == len(items), "clé JSON répétée")
    return dict(items)


def archived(file, manifest):
    # Ne lire que les deux pièces ciblées. Les autres lignes peuvent viser
    # des images et des pièces privées sans rapport avec cette question.
    name = file.relative_to(manifest.parent)
    expected = one(digest for line in manifest.read_text().splitlines() if line.strip()
                   for digest, path in [line.split(maxsplit=1)] if Path(path) == name)
    require(hashlib.sha256(file.read_bytes()).hexdigest() == expected, "empreinte historique")


def check(file):
    raw = file.with_suffix(".bin").read_bytes()
    doc = relire.decoder(raw)
    require(doc == json.loads(file.read_text(), object_pairs_hook=pairs), "décodage différent")
    digest = hashlib.sha256(raw).hexdigest()
    require(doc["sha256"] == digest and not doc["budget_epuise"], "rapport")
    pc, nic = one((k, row) for row in doc["topologie"] for k, spec in PROFILES.items()
                  if row["bdf"] == spec[0] and row["registres"]["00"] == spec[1])
    bdf, _, bar, size, cmd = PROFILES[pc]
    require(nic["racine"] == 0 and nic["registres"]["04"] == cmd, "contexte EFI")
    entries = doc["enregistrements"]
    desc = one(e["champs"] for e in entries if e["type"] == "descripteur"
               and e["contexte"].get("bdf") == bdf and e["contexte"].get("index_bar") == 0)
    require((desc["minimum"], desc["longueur"], desc["translation_brute"]) == (bar, size, 0),
            "descripteur enfant")
    native = one(e for e in entries if e["type"] == "fonction_native" and e["bdf"] == bdf)
    require(native["resultat"] == "observation_locale", "lecture native")
    word = one(int(x["brut"], 16) for x in native["mots"] if x["offset"] == 4)
    require(word == cmd, "commande native")
    extra = [e for e in entries if e["type"] == "remise_ethernet"]
    outcome = "sans_diagnostic_MAC"
    if extra:
        e = one(extra)
        require(e["bdf"] == bdf and e["activation_autorisee"] is False, "admission")
        if pc == "D":
            line = one(s for s in e["diagnostic"] if s.startswith("PI 6a000000+1a420000 type 3 titulaire "))
            code = line.split()[5]
            require(code in ("1", "4097"), "classement PI")
            outcome = "parent_PI_" + code
        else:
            require(any("GM107" in s for s in e["diagnostic"]), "veto")
            outcome = "veto_GM107"
    return pc, digest, outcome, len(entries)


def review(root):
    result = {}
    seen = collections.defaultdict(set)
    counts = collections.Counter()
    for group in GROUPS:
        files = sorted((root / ("v025-" + group)).rglob("*.json"))
        require(len(files) == (2 if group in GROUPS[:2] else 4), "périmètre modifié")
        rows = collections.Counter()
        for file in files:
            manifest = file.parent / "SHA256SUMS"
            if group.startswith("confinement/"):
                manifest = root / "v025-confinement/INTEGRITE.sha256"
            elif group.startswith("courtier-passif/"):
                manifest = file.parent.parent / "SHA256SUMS"
            archived(file, manifest)
            archived(file.with_suffix(".bin"), manifest)
            pc, digest, outcome, length = check(file)
            seen[pc].add(digest)
            rows[pc + "/" + outcome] += 1
            counts[pc] += length
        result[group] = dict(rows)
    return dict(campagnes=result, contenus_binaires_distincts={k: len(v) for k, v in seen.items()},
                enregistrements_avec_repetitions=dict(counts))


if __name__ == "__main__":
    print(json.dumps(review(Path(sys.argv[1])), indent=2, sort_keys=True))
