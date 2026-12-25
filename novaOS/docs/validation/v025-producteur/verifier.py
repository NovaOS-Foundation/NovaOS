#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Relire les témoins locaux / Check local evidence. No guest or hardware access."""
import hashlib
import json
from pathlib import Path
import re
import runpy
import sys


def require(ok, label):
    if not ok:
        raise ValueError(label)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def boards(root):
    d = root / "novaOS/docs/validation/v025-remise-ethernet"
    raw = (d / "relecture.json").read_bytes()
    pop = (d / "population.md").read_bytes()
    require(sha(raw) == "7cd153a17147387f176a994b6d3cd1813af1cc5a71733e621368293025a9d184", "records")
    require(sha(pop) == "38516a05a4ab724598826360ba9566d8921a0425360cc4976b3561a710df9502", "population")
    m, t = json.loads(raw)
    require(m["controleur"] == "0000:03:00.0" and m["consommateurs"] == 15
            and m["obstacle"] == dict(acs_cap=15, acs_ctl=0, manque=16, veto_gpu=True)
            and b"8086:a113" in pop and b"10de:139b" in pop, "MSI")
    require(t["controleur"] == "0000:00:1f.6" and t["consommateurs"] == 18
            and t["obstacle"] == dict(rtps=True, tes=False, titulaire=None)
            and b"8086:15fc" in pop, "TGP")
    for row in (m, t):
        require(row["droit_physique"] is False and row["tlv17_simule"] == "refus", "closed")
    return dict(records=sha(raw), population=sha(pop), physical_tests=0)


def products(root, lab):
    # Reuse the ELF reader only. The previous report's expected delta belongs
    # to its own two revisions. Record this pair independently, in full.
    loads = runpy.run_path(str(root / "novaOS/docs/validation/v025-fin-bail/comparer.py"))["loads"]

    def load_digest(data):
        machine, entry, rows = loads(data)
        return sha(json.dumps([machine.hex(), entry, rows], separators=(",", ":")).encode())
    result = {}
    changed = {"products/q35", "OS-build/passif/photo-decodeurs", "OS-build/passif/live-admission-a8"}
    for name in ("products/arm", "products/x86", "products/q35", "products/modele.elf",
                 "OS-build/passif/photo-decodeurs", "OS-build/passif/live-admission-a8"):
        pair = [p / name for p in (lab / "before", lab)]
        a, b = [p.read_bytes() for p in pair]
        same = loads(a) == loads(b)
        require(same == (name not in changed), name)

        row = dict(raw=[sha(a), sha(b)], same_loads=same,
                   load_sha256=[load_digest(a), load_digest(b)])
        if not name.endswith(".elf"):
            stripped = [sha(Path(str(p) + ".stripped").read_bytes()) for p in pair]
            require((stripped[0] == stripped[1]) == same, name + " stripped")
            row["stripped"] = stripped
        result[name] = row
    return result


def cases(path):
    raw = path.read_text()
    require("test result: ok. 8 passed; 0 failed; 1 ignored" in raw, "retirement tests")
    events = re.findall(r"(I219Tgp|AlxB0) (\d+) MiB (\w+) paires=(\d+) pages=(\d+) retenues=(\d+)", raw)
    rows = {}
    for profile, n in (("I219Tgp", 258), ("AlxB0", 259)):
        faults = set("Journal Voisin Commande Ordre Route EnVol Pret Attente Generation Fin Tx".split())
        faults.update("Feuille Racine Irte Exclusion MdioDelai MdioEcho MdioAncien MdioRupture Identite Drain DrainTardif".split())
        if profile == "AlxB0":
            faults.update(("Phy", "SansIrq"))
        expected = {(m, "Aucune") for m in (384, 4096, 16384, 32768, 65536, 131072)}
        expected.update((384, f) for f in faults)
        for p, size, fault, pairs, pages, held in events:
            if p != profile:
                continue
            key = int(size), fault
            require(key in expected, key)
            expected.remove(key)
            count = 0 if fault in ("Commande", "Ordre", "Phy", "SansIrq", "Identite") or fault.startswith("Mdio") else 256 if fault == "Tx" else 257
            require((int(pairs), int(pages), int(held)) == (count, n, 0 if fault == "Aucune" else n), key)
            rows[f"{p}/{size}/{fault}"] = [int(pairs), int(pages), int(held)]
        require(not expected, sorted(expected))
    require(len(events) == len(rows), "extra")
    require(len(rows) == 58, "scope")
    pattern = (r"remise intervalles=(\d+) flux=4 reprises=2 voisin=preserve phases=\["
               r"(\d+), (\d+), (\d+), (\d+)\] tables_retenues=(\d+)\n"
               r"(I219Tgp|AlxB0) (\d+) MiB Aucune ")
    seals = {}
    for *counts, profile, size in re.findall(pattern, raw):
        n, closed, active, stopped_irq, retired, held = map(int, counts)
        key = f"{profile}/{size}/Aucune"
        require(key in rows and key not in seals and min(map(int, counts)) > 0, "seal")
        require(n == closed + active + stopped_irq + retired and closed >= 6, "intervals")
        seals[key] = dict(intervals=n, versions=[closed, active, stopped_irq, retired], detached=held)
    require(len(seals) == raw.count("remise intervalles=") == 12, "missing or extra seal")
    return dict(cases=rows, seals=seals)


def guest(path, elf):
    # Filter only after both full trace readers succeeded. This comparison
    # does not replace either reader or the negative tests on modified traces.
    result = json.loads((path / "relecture-retrait").read_text())
    waits = json.loads((path / "relecture-qi").read_text())
    rev = "ca23a881095005d8e0e943df4cfaea7544b7849e"
    require(waits["revision"] == result["revision"] == rev, "guest revision")
    require(waits["elf"] == result["elf"] == elf["raw"][1], "measured kernel")
    require(result["noyau"] == elf["stripped"][1], "stripped kernel")
    profiles = {"multi-msi", "multi-msix", "multi-faute", "multi-piloteperdu", "irqinattendue"}
    by_name = {r["profil"]: r for r in waits["profils"]}
    require(len(waits["profils"]) == len(result["cas"]) == len(profiles)
            and set(by_name) == {r["profil"] for r in result["cas"]} == profiles, "guest profiles")
    rows = {}
    for case in result["cas"]:
        name = case["profil"]
        q = by_name[name]
        require(q["rapprochement_page"] is (name != "irqinattendue"), "wait scope")
        cycles = [{k: c[k] for k in ("incarnation", "did", "irq_invite", "remappages",
                                     "drainage", "cadres_rendus")} for c in case.get("cycles", [])]
        require([(c["incarnation"], c["did"]) for c in cycles] ==
                [(w["incarnation"], w["did"]) for w in q["retraits"]], "cycle attribution")
        rows[name] = dict(frames=case["trames"], terminal=case["terminal"], cycles=cycles,
                          retained=case.get("retenus"), page_match=q["rapprochement_page"],
                          wait_announcements=q["annonces_wait"])
    # Check the ordered private store records as well as the two full readers.
    meta = json.loads((path / "observations/provenance.json").read_bytes())
    closed = json.loads((path / "observations/retrait.json").read_bytes())
    require(meta["revision"] == rev and meta["pilote"] == result["pilote"]
            and meta["elf"] == elf["raw"][1], "campaign provenance")
    require(closed["copie_supprimee"] and closed["verrou_libere"], "store cleanup")
    require(len(meta["profils"]) == 5 and set(meta["profils"]) == profiles, "boot list")
    last = closed["original"]
    allowed = dict(certdb="04000000", VendorKeysNv="01")
    for i, name in enumerate(meta["profils"]):
        control = json.loads((path / "observations" / name / "controle.json").read_bytes())
        a, b = [control["ovmf"][k] for k in ("avant", "apres")]
        require(control["verrou_libere"] and a["fichier"] == last, "store sequence")
        require(all(a["bases"][k] == b["bases"][k] == closed["bases"][k]
                    for k in ("PK", "KEK", "db", "dbx", "SecureBootEnable")), "protected variables")
        require(b["exceptions"] == allowed and a["exceptions"] == (allowed if i else {}), "exceptions")
        last = b["fichier"]
    return dict(revision=rev, driver=result["pilote"], profiles=rows)


if __name__ == "__main__":
    lab, evidence = map(Path, sys.argv[1:])
    root = Path(__file__).resolve().parents[4]
    for arch in ("aarch64", "x86_64"):
        host = (lab / "products/host" / arch / "validation.txt").read_text()
        require("test result: ok. 38 passed; 0 failed; 1 ignored" in host, "full host suite")
    arm, x86 = [cases(evidence / ("controle-cycles-" + a)) for a in ("aarch64", "x86_64")]
    require(arm == x86, "host mismatch")
    dmar = (evidence / "dmar").read_text()
    require("aarch64 " in dmar and "x86_64 " in dmar, "private host labels")
    for profile, n, units in (("ALX", 16, 2), ("TGP", 21, 4)):
        require(dmar.count(f"DMAR privee conforme {profile} fonctions={n} unites={units}") == 2, profile)
    require(dmar.count("1 passed; 0 failed") == 2, "private replay")
    fixture = (root / "novaOS/tests/ethernet_pci/population_partage.txt").read_bytes()
    require(fixture == (evidence / "population").read_bytes(), "R05 projection")
    require(fixture.count(b"DRHD ") == 6 and b"fed10000" not in fixture
            and b"fedc0000" not in fixture, "MCHBAR is not a DRHD")
    binaries = products(root, lab)
    # The passive packages must be compared separately from the kernels.
    packages = {}
    for driver in ("alx", "e1000e"):
        for suffix in ("elf", "pkg01", "sig", "toml"):
            name = driver + "." + suffix
            a, b = [(p / "OS-build/passif/paquets" / name).read_bytes() for p in (lab / "before", lab)]
            require(a == b, name)
            packages[name] = sha(a)
    print(json.dumps(dict(boards=boards(root), population=sha(fixture), scenarios_per_host=arm,
                          passive_packages=packages, elf=binaries,
                          guest=guest(evidence, binaries["products/q35"])),
                     indent=2, sort_keys=True))
