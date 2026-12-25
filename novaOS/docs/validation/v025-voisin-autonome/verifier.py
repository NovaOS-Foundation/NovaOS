# SPDX-License-Identifier: MIT
"""Relire les seules pièces archivées du profil Q35 hybride. Sans QEMU ni firmware."""
import hashlib
import json
import re
import struct
import sys
from pathlib import Path

CANDIDAT = "271bea11de77cfe0744dcfb844dc06766cbdeae2"
ACTEUR = "61d9b51555fac122e7e10fb2aa28a8b1b19d7fad855b652d09da347f19929497"
INIT = {"certdb": "04000000", "VendorKeysNv": "01"}


def exige(v, motif):
    if not v:
        raise ValueError(motif)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def lire(p):
    return json.loads(p.read_bytes())


def bloc(lecture, nv, rang):
    i = rang - 1
    lba = 14 if rang == 3 else 13
    adresse = 0x5000 + 512 * rang
    attendu = bytes((lba * 19 + j * 7) % 256 for j in range(512))
    exige(lecture["lba"] == lba and lecture["iova"] == adresse and
          bytes.fromhex(lecture["octets"]) == attendu, "secteur, adresse ou données")
    if nv:
        sq, cq = (bytes.fromhex(lecture[k]) for k in ("sqe", "cqe"))
        exige(len(sq) == 64 and len(cq) == 16 and sq[0] == 2 and
              int.from_bytes(sq[2:4], "little") == 0x201 + i and
              int.from_bytes(sq[4:8], "little") == 1 and
              int.from_bytes(sq[24:32], "little") == adresse and
              int.from_bytes(sq[40:48], "little") == lba and sq[48:52] == bytes(4)
              and struct.unpack_from("<4H", cq, 8) == (rang, 1, 0x201 + i, 1), "soumission ou CQE NVMe")
    else:
        hdr, table, fis = (bytes.fromhex(lecture[k]) for k in ("entete", "table", "fis"))
        exige(len(hdr) == 32 and len(table) == 144 and len(fis) == 20 and
              struct.unpack_from("<3I", hdr) == (0x10005, 512, 0x3000) and
              table[:8] == bytes((0x27, 0x80, 0x25, 0, lba, 0, 0, 0x40)) and
              table[8:16] == bytes((0, 0, 0, 0, 1, 0, 0, 0)) and
              struct.unpack_from("<Q", table, 128)[0] == adresse and
              struct.unpack_from("<I", table, 140)[0] == 511 and
              fis[0] == 0x34 and not fis[2] & 0x89, "commande, PRDBC ou FIS AHCI")


def mesures(d, nv, cas, pid):
    rangs = range(3 if cas in "ac" else 4)
    exige(sorted(p.name for p in d.glob("mesure-*.json")) ==
          [f"mesure-{i}.json" for i in rangs], "mesures manquantes ou surnuméraires")
    precedente = origine = volumes = None
    dernier = 0
    for i in rangs:
        m = lire(d/f"mesure-{i}.json")
        q = m["requete"]
        exige(len(q) == 30 and m["rang"] == i and m["mode"] == ("nvme" if nv else "ahci")
              and q[2] == pid and q[7:12] == [1, 8, 0, 6, 86] and q[6] != 0xfed90000
              and q[16:19] == [i, int(nv), 17] and q[22:] == [48, 3, 1, 0xfed90000, 3, 227, 0, 0]
              and q[20] == (m["instance"] if i else 0)
              and (q[21] > dernier if i else q[21] == 0), "identités, générations ou rang")
        dernier = q[21]
        ((source, compte), (reserve, autre)) = m["volumes"]
        exige(source["nom"] == "preuve" and reserve["nom"] == "reserve"
              and source["noeud"] != reserve["noeud"] and source["qdev"] != reserve["qdev"]
              and Path(source["chaine"][-1]).name == "temoin.raw"
              and Path(reserve["chaine"][-1]).name == "reserve.raw"
              and compte == [5+i, (5+i)*512, 0, 0, 0] and autre == [0]*5, "E/S QMP")
        pcible, = [v for v in m["pci"] if v[:2] == [6, 0]]
        exige(pcible[2:4] == ([0x1b36, 16] if nv else [0x8086, 0x2922]), "classe du banc")
        barre, = [v[2] for v in pcible[4] if v[0] == (0 if nv else 5)]
        exige(q[19] == barre, "BAR du voisin")
        courant = (m["instance"], m["noeud_reserve"], q[:16], m["pci"])
        if not i:
            origine, volumes = courant, (source, reserve)
            exige(m["lecture"] is None, "lecture avant référence")
        else:
            exige(courant == origine and volumes == (source, reserve), "continuité des nœuds")
            bloc(m["lecture"], nv, i)
        puce = pcible[2] << 16 | pcible[3]
        prefixe = b"v" + struct.pack("<30Q", *q)
        normal = prefixe + struct.pack("<8Q", m["instance"], *compte, barre, puce)
        rep = normal
        if i == 3 and cas == "p":
            rep = precedente
        if i == 3 and cas == "m":
            rep = b"?"
        if i == 3 and cas == "f":
            exige(m["instance"] != m["noeud_reserve"], "nœud étranger")
            rep = prefixe + struct.pack("<8Q", m["noeud_reserve"], *autre, barre, puce)
        exige(bytes.fromhex(m["rendu_uart"]) == rep, "mesure réellement remise")
        precedente = normal
    return origine[0]


def remappages(d, nv, cas):
    # La onzième capture QMP termine le rendez-vous K. Le suffixe contient les
    # accès autonomes du noyau à DID 3, après ceux réalisés sous EFI.
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]/"tests/efi_cooperation"))
    from observation import REG
    lectures = "\n".join(f"vtd_reg_read addr {o:#x} size {n:#x}" for o, n in REG)
    morceaux = (d/"unite.log").read_text().split(lectures)
    exige(len(morceaux) == 12, "borne K du moteur émulé")
    flux = morceaux[-1].splitlines()
    route = "vtd_ir_remap index 3 trigger 0 vector 227 deliver 0 dest 0x0 mode 0"
    nb = flux.count(route)
    exige(nb >= (2 if nv else 0) + (2 if cas == "a" else 3), "route de stockage émulée")
    derniere = "vtd_iotlb_page_hit IOTLB page hit sid 0x30 iova 0x5600 slpte 0x6037002 domain 0x3"
    exige((derniere in flux) == (cas != "a"), "DMA du troisième bloc")
    return nb


def parcours(d, mode, cas):
    nv = mode == "nvme"
    t = (d/"serie.log").read_text()
    def unique(motif):
        lignes = list(re.finditer("^" + motif + "$", t, re.M))
        exige(len(lignes) == 1, motif)
        return lignes[0]
    debut = unique(r"OEM debut famille=" + ("TGP" if nv else "ALX") + r" cas=10 pid=(\d+) canal=(\d+) droits=SEND")
    pid = int(debut[1])
    instance = mesures(d, nv, cas, pid)
    retrait = unique(fr"HYB debut_retrait pid={pid} incarnation=1")
    publication = unique(fr"OEM publication pid={pid} issue=Publie")
    qmp = list(re.finditer(fr"^HYB QMP rang=(\d) instance={instance:x} lectures=(\d) octets=(\d+) ecritures=0 octets_ecrits=0 flush=0 bar=[0-9a-f]+$", t, re.M))
    exige([tuple(map(int, x.groups())) for x in qmp] ==
          [(i, 5+i, 512*(5+i)) for i in range(4 if cas == "n" else 3)], "consommation QMP invitée")
    exige(qmp[1].start() < publication.start() < qmp[2].start() < retrait.start(), "ordre des lectures")
    soumissions = list(re.finditer(r"^SUITE EMET admin=0 i=(\d) lba=(\d+)$", t, re.M))
    exige([tuple(map(int, x.groups())) for x in soumissions] ==
          ([(0,13),(1,13)] if cas == "a" else [(0,13),(1,13),(2,14)]), "soumissions du noyau")
    if cas != "a":
        exige(soumissions[2].start() > retrait.start(), "troisième soumission trop tôt")
        unique("HYB lecture rang=3 resultat=" + ("Contenu" if cas == "c" else "Lu"))
    else:
        exige("HYB lecture rang=3" not in t, "lecture manquante transformée en succès")
    depot = 2 if nv else 0
    unique(f"HYB stockage tentatives={depot+(2 if cas=='a' else 3)} valides={depot+(2 if cas in 'ac' else 3)} parque={int(cas not in 'ac')} rendu=0")
    veto = unique(f"HYB veto terminal observation={int(cas == 'n')} stockage_retenu=1")
    rendu = cas == "n"
    if rendu:
        exige(qmp[3].start() < veto.start(), "mesure tardive")
    decision = "Rendu" if rendu else r"Conserve\(Retrait\(RetourPort\)\)"
    fin = unique(fr"OEM portal pid={pid} op=8 rx=false issue={decision} comptes=\[2, 2, 2, 2, 2, 2\]")
    exige(retrait.start() < veto.start() < fin.start(), "décision avant observation")
    unique(fr"PROC pid={pid} niveau=Ring3 pc=0x[0-9a-f]+ sortie={0 if rendu else 12}")
    unique(fr"OEM collecte pid={pid} resultat=Exit\({0 if rendu else 12}\) comptes=\[2, 2, 2, 2, 2, 2\] prises=1")
    bilan = "pages=0 tables=0 index=None" if rendu else fr"pages={258 if nv else 259} tables=5 index=Some\(\(6, 86\)\)"
    unique(fr"OEM bilan pid={pid} unite=[0-9a-f]+ {bilan} contexte=false route=false seq=5 voisin=true rendu={str(rendu).lower()}")
    if not rendu:
        unique(fr"OEM readmission refusee pid={pid}")
    unique("OEM fin cas=10")
    return dict(cas=cas, instance=f"{instance:x}", lectures_soumises=len(soumissions),
                remappages_stockage_apres_K=remappages(d, nv, cas),
                pages_conservees=0 if rendu else (258 if nv else 259), rendu=rendu)


def campagne(a, mode):
    elf = a/"elf-2"/(mode+".elf")
    image = lire(a/"elf-2"/(mode+".json"))
    acteur = a/"elf-1/acteur.elf"
    exige(image["revision"] == CANDIDAT and sha(elf) == image["kernel"] and sha(acteur) == ACTEUR
          and elf.read_bytes().count(acteur.read_bytes()) == 1 and
          sha(a/"provenance-2.json") == image["receipt"], "produits mesurés")
    racine = a/("final-"+mode)
    c = lire(racine/"controle.json")
    essais = c["passages"]
    exige(c["verrou"]["liberation"] and c["retrait_sous_verrou"] and
          c["original"] == c["original_final"] and [p["suite"] for p in essais] == list("nacmpf"),
          "sélection ou fermeture du banc")
    bases = c["final"]["bases"]
    exige({"PK","KEK","db","dbx"} <= bases.keys(), "bases firmware")
    precedent = c["original"]
    resultats = []
    for i, p in enumerate(essais):
        d = racine/str(i)
        exige(p["sortie"] == 33 and p["image"] == image["images"]["3"]["pe"] and p["trace"] == sha(d/"trace")
              and p["avant"]["fichier"] == precedent and p["avant"]["bases"] == bases == p["apres"]["bases"]
              and p["avant"]["exceptions"] == (INIT if i else {})
              and p["apres"]["exceptions"] == INIT and p["profil"] == str(i), "chaîne firmware ou exécutable")
        args = p["commande"]
        exige(args[args.index("-m")+1] == "384" and args[args.index("-smp")+1] == "1"
              and args[args.index("-nic")+1] == "none" and "q35,accel=tcg,smm=on,sata=off" in args
              and any(v.startswith("nvme,id=controleur" if mode=="nvme" else "ich9-ahci,") for v in args)
              and not any("virtio-blk" in v for v in args), "périphériques exécutés")
        resultats.append(parcours(d, mode, p["suite"]))
        precedent = p["apres"]["fichier"]
    exige(precedent == c["final"]["fichier"], "magasin final")
    bon, mauvais = ((racine/str(i)/"lba14-source.bin").read_bytes() for i in (0, 2))
    exige(len(bon) == len(mauvais) == 512 and
          [(i, x^y) for i, (x, y) in enumerate(zip(bon, mauvais)) if x != y] == [(511, 1)],
          "dernier octet du secteur synthétique incorrect")
    return dict(elf=image["kernel"], pe=image["images"]["3"]["pe"], essais=resultats)


if __name__ == "__main__":
    a = Path(sys.argv[1]).resolve(strict=True)
    bilan = {mode: campagne(a, mode) for mode in ("nvme", "ahci")}
    generations = [e["instance"] for c in bilan.values() for e in c["essais"]]
    exige(len(set(generations)) == 12, "instances de VM confondues")
    print(json.dumps(bilan, indent=2))
