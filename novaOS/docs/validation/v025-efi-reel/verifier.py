# SPDX-License-Identifier: MIT
"""Comparer les archives originales et les deux passages invités sans extrapolation physique."""
from pathlib import Path
import hashlib
import json
import re
import sys

def require(ok, label):
    if not ok:
        raise ValueError(label)


def pairs(items):
    require(len(dict(items)) == len(items), "clé JSON répétée")
    return dict(items)


def read(old, new):
    def load(root, key):
        return json.loads((root / (key + ".json")).read_text(), object_pairs_hook=pairs)

    def log(key):
        return (new / key).read_text()

    def digest(data):
        return hashlib.sha256(data).hexdigest()

    rev = "97c4006fab37ed66eff582da926129fb88190e3d"
    tech = load(new, "tech")
    require(tech["novaOS"] == rev and
            tech["novaDrivers"]["commit"] == "37907fdeb4781d5cc3971580b7fd35d9f7acc920" and
            tech["novaKernel"]["commit"] == "ccd2d20b7d363c9298a47f24ea80fe9200d0226b", "composition")
    builds = [json.loads(s) for s in log("tech-build").splitlines() if s.startswith('{"acteur.elf":')]
    require(len(builds) == 2, "constructions")
    q, retire = load(new, "q35/controle"), load(new, "q35/retrait")
    x, arm = load(new, "q35/entrees"), load(new, "arm/controle")
    require(x["revision"] == arm["revision"] == rev, "révision invitée")
    require(all(x[k] == v for k, v in builds[0].items()), "Q35")
    require(builds[1] == {"acteur.elf": arm["acteur"], "novaos": arm["kernel"],
                          ".novacoreutils.json": arm["recu"]}, "Arm")
    require(all(d[".novacoreutils.json"] == digest((new / "tech.json").read_bytes())
                for d in builds), "reçu")
    require(q["verrou_libere"] and retire["copie_supprimee"] and retire["verrou_libere"]
            and arm["retrait"] and arm["verrou"]["liberation"] and arm["avant"] == arm["apres"],
            "retrait")
    for store, more in [(q["ovmf"], {"SecureBootEnable", "CustomMode"}), (arm["controle"], set())]:
        keys = store["avant"]["bases"]
        require(set(keys) == {"PK", "KEK", "db", "dbx"} | more and
                keys == store["apres"]["bases"], "bases")
    rows = {}
    for isa, result in (("q35", q["ovmf"]["resultat"]), ("arm", arm["resultat"])):
        require(result == dict(cycles=9, processus=18, restitues=2, retenus=7), isa)
        require(log(isa + "/negatifs").strip() == str(result) + " 30 altérations refusées", isa)
        def lines(root):
            return [s for s in (root / isa / "serie.log").read_bytes().splitlines(keepends=True)
                    if s.startswith(b"BAIL ")]
        current = lines(new)
        require(current == lines(old) and len(current) == 1771, "écart BAIL")
        for marker, count in [(b"op=8 phase=Arret resultat=Ok(128)", 4),
                              (b"op=8 phase=ArretIncomplet resultat=Ok(128)", 1),
                              (b"op=3 phase=Ferme resultat=Ok(128)", 2),
                              (b"op=3 phase=Incertain resultat=Err(12)", 3)]:
            require(sum(marker in s for s in current) == count, str(marker))
        rows[isa] = dict(result, alterations_refusees=30,
                         bail_sha256=digest(b"".join(current)),
                         serie_sha256=digest((new / isa / "serie.log").read_bytes()))
    for key, counts in [("host", [(44, 2)] * 2 + [(8, 0)] * 2),
                        ("extra", [(5, 0)] * 2), ("dmar", [(1, 0)] * 2)]:
        got = re.findall(r"test result: ok\. (\d+) passed; 0 failed; (\d+) ignored;", log(key))
        require([(int(a), int(b)) for a, b in got] == counts, key)
    for key, counts in [("chaine", [2]), ("communs", [9]), ("abi", [9, 5])]:
        require([int(i) for i in re.findall(r"Ran (\d+) tests in .*?s\s+OK\b", log(key))] == counts, key)
    require("257 fonctions, 17 domaines, 48 sélecteurs" in log("abi"), "registre")
    require((new / "trajets.json").read_bytes() == (old / "trajets.json").read_bytes(), "trajets")
    model = {}
    for arch in ("aarch64", "x86_64"):
        focus = log("focus-" + arch)
        require("4 passed; 0 failed" in focus and "refus_avant_cession ... ok" in focus, arch)
        expected = []
        for profile, pages in (("I219Tgp", 258), ("AlxB0", 259)):
            for size in (384, 384, 4096, 16384, 32768, 65536, 131072):
                expected.append(f"{profile} {size} MiB Aucune paires=257 pages={pages} retenues=0")
            for fault in ("Feuille", "Irte", "Exclusion", "Pret"):
                expected.append(f"{profile} 384 MiB {fault} paires=257 pages={pages} retenues={pages}")
        require([x for x in focus.splitlines() if "paires=" in x] == expected, arch)
        retries = re.findall(r"flux=4 reprises=(\d+) voisin=preserve", focus)
        require(retries == (["0"] + ["2"] * 6) * 2, "sorties EFI")
        model[arch] = {"parcours": expected, "reprises": list(map(int, retries))}
    require(retire["bases"] == q["ovmf"]["avant"]["bases"], "bases Q35")
    require(digest((new / "archives.json").read_bytes()) ==
            "5d671095779f9f46c183dfa765e615b189de054e72484fcd75f28127e8e973e2",
            "relevé passif versionné à 757e56b1")
    for arch in model:
        require("51 passed; 0 failed; 0 ignored" in log("unite-" + arch), "VT-d " + arch)
    before, after = q["ovmf"]["avant"], q["ovmf"]["apres"]
    changes = {"certdb": "04000000", "VendorKeysNv": "01"}
    require(before["exceptions"] == {} and after["exceptions"] == changes and
            retire["original"] == before["fichier"] and retire["controles"] == [
                dict(essai="isolation", avant=before["fichier"], apres=after["fichier"],
                     bases_verifiees=True, initialisations=changes)], "cycle Q35")
    require(load(old, "tech")["novaOS"] == "32afda90648d404a49f391f907aedb5053078fe0",
            "témoin des traces")
    require("Ran 1 test" in log("test-lecteur") and log("test-lecteur").strip().endswith("OK"), "homonyme")
    require(log("host").count("echo_prive_avant_acquittement ... ok") == 2, "régression pair")
    import subprocess
    lecteur = Path(__file__).resolve().parents[3]/"tests/efi_cooperation/relire.py"
    efi = json.loads(subprocess.check_output([sys.executable, "-B", lecteur,
                     new/"efi", new/"images.json"]), object_pairs_hook=pairs)
    return dict(efi=efi, images=load(new,"images"), ovmf=load(new,"efi/controle")["code"], revision=rev, modeles=model, constructions=dict(zip(("q35", "arm"), builds)), invites=rows,
                verrous={k: tech[k]["lock_sha256"] for k in ("novaDrivers", "novaKernel")},
                outils={Path(line.split(maxsplit=1)[1]).name: line.split()[0]
                        for line in log("outils").splitlines()})


if __name__ == "__main__":
    print(json.dumps(read(*map(Path, sys.argv[1:])), indent=2, sort_keys=True))
