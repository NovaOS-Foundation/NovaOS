# SPDX-License-Identifier: MIT
"""Q35 seul, assemblage contrôlé et images locales éphémères en lecture seule."""
import hashlib
import json
import mmap
import os
from pathlib import Path
import runpy
import shutil
import subprocess as sp
import sys

HERE = Path(__file__).resolve().parent
NOVA = HERE.parents[1]
OUT = NOVA.parents[1] / "OS-build"
CAS = range(15)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def support(path, pe, kernel, limine, conf, legal, *, amont=None):
    import support_a8 as fat
    size = 68 << 20
    parts = fat.gpt(fat.secteurs(size))
    files = [(b"NOVAOS  ELF", None, kernel), (b"LIMINE  EFI", None, limine),
             (b"LIMINE~1CON", "limine.conf", conf), (b"TIERS   TXT", None, legal)]
    if amont is not None:
        require(len(amont) == 32, "Repère de lancement du relais réseau")
        files.append((b"AMONT   BIN", None, amont))
    parts.update(fat.volume(fat.ESP, "NOVAOS", pe, fichiers_racine=files)[0])
    parts.update(fat.volume(fat.LOG, "NOVALOGS")[0])
    with path.open("xb") as f:
        f.truncate(size)
        for lba, data in sorted(parts.items()):
            f.seek(lba * fat.S)
            f.write(data)
    with path.open("rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as data:
        zones = fat.geometry(data)
        expected = {"NOVAOS.ELF": kernel, "LIMINE.EFI": limine, "limine.conf": conf,
                    "TIERS.TXT": legal, "LICENCES.TXT": fat.notices(), "EFI/BOOT/BOOTX64.EFI": pe}
        if amont is not None:
            expected["AMONT.BIN"] = amont
        require(fat.fat_files(data, zones["NOVAOS"], "NOVAOS") == expected, "ESP")
        logs = fat.fat_files(data, zones["NOVALOGS"], "NOVALOGS")
        require(len(logs) == 24 and not any(any(v) for v in logs.values()), "Témoins")
        return sha(data)


def construire(garde=None, voisin=None, *, suite=False, acteur=None):
    sys.path.insert(0, str(NOVA.parent / "components"))
    import novacoreutils
    novacoreutils.verify(NOVA.parent / "components")
    require(OUT.parents[2].name == "OS-build" and shutil.disk_usage(OUT).free >= 42 << 30,
            "Emplacement ou réserve")
    legal = runpy.run_path(str(HERE / "construire.py"))["licences"]()
    sys.path.insert(0, str(NOVA / "boot/preparation-a8"))
    import candidat
    work = OUT / ("construction-garde" if garde else "retrait")
    profil = "garde-efi-vtd" if garde else "retrait-efi-ram"
    prefixe = "garde"
    if voisin is not None:
        require(garde and voisin in ("nvme","ahci"), "Profil de stockage")
        profil = "voisin-"+voisin
        prefixe = ("suite_" if suite else "") + voisin
        if suite:
            profil += ",suite-pcie"
        if acteur is not None:
            require(suite and acteur.is_file() and sha(acteur.read_bytes()) ==
                    "61d9b51555fac122e7e10fb2aa28a8b1b19d7fad855b652d09da347f19929497", "Acteur OEM identifié")
            profil += ",voisin-oem-q35"
            prefixe = "hybride_"+voisin
        work = OUT/("construction-"+prefixe)
    work.mkdir(mode=0o700)
    chargeur = OUT / "vtd-remise-materielle/limine"
    env = dict(os.environ, CARGO_TARGET_DIR=str(work / "cargo"), CARGO_INCREMENTAL="0")
    require(not any(k in env for k in ("CARGO_ENCODED_RUSTFLAGS", "RUSTFLAGS")), "Options")
    if acteur is not None:
        env["NOVA_THREAD_PROBE_ELF"] = str(acteur.resolve(strict=True))
    triple = "x86_64-unknown-none"
    sp.run(["cargo", "build", "--release", "--offline", "--locked", "--target", triple,
            "-p", "novaos", "--features", profil], cwd=NOVA, env=env, check=True)
    sp.run(["llvm-objcopy", "--strip-all", work/"cargo"/triple/"release/novaos", work/"kernel"],
           check=True)
    kernel = (work/"kernel").read_bytes()
    conf = ("timeout: 0\neditor_enabled: no\nremember_last_entry: no\nserial: yes\n"
            "hash_mismatch_panic: yes\n/Retrait EFI RAM\n    protocol: limine\n"
            "    path: boot():/NOVAOS.ELF#" + hashlib.blake2b(kernel).hexdigest()
            + "\n    cmdline: "+("garde-efi-vtd" if voisin else profil)+"\n").encode()
    boot = work/"LIMINE.EFI"
    shutil.copyfile(chargeur/"bin/BOOTX64.EFI", boot)
    sp.run([chargeur/"bin/limine", "enroll-config", boot, hashlib.blake2b(conf).hexdigest()], check=True)
    candidat.notices(work/"tiers", chargeur, env)
    legal += (work/"tiers").read_bytes()
    env["RUSTFLAGS"] = "-C link-arg=/timestamp:0 -C link-arg=/debug:none"
    triple = "x86_64-unknown-uefi"

    def compiler(nom, *flags):
        sp.run(["cargo", "rustc", "--release", "--offline", "--locked", "--target", triple,
                "--bin", nom, *flags], cwd=HERE, env=env, check=True)
        return (work/"cargo"/triple/"release"/(nom+".efi")).read_bytes()

    double = compiler("double", "--", "-C", "link-arg=/subsystem:efi_boot_service_driver")
    (work/"double.efi").write_bytes(double)
    env["DOUBLE"] = str(work/"double.efi")
    receipt = (NOVA.parent/"components/.novacoreutils.json").read_bytes()
    result = dict(revision=json.loads(receipt)["novaOS"], receipt=sha(receipt), double=sha(double),
                  kernel=sha(kernel), limine=sha(boot.read_bytes()), conf=sha(conf), images={})
    if garde:
        cas, compacter = garde
        disque = work/"source.raw"
        result["disque"] = support(disque, double, kernel, boot.read_bytes(), conf, legal)
        blocs = work/"blocs"
        compacter(disque, blocs)
        env["BLOCS"] = str(blocs)
        for i in cas:
            env["CAS"] = str(i)
            pe = compiler("retrait", "--features", voisin or "garde")
            require(pe.count(double) >= 1, "Pilote embarqué")
            (OUT/f"{prefixe}-{i}.efi").write_bytes(pe)
            result["images"][str(i)] = dict(pe=sha(pe))
        (OUT/(prefixe+".json")).write_text(json.dumps(result, indent=2)+"\n")
        return
    for i in CAS:
        env["CAS"] = str(i)
        pe = compiler("retrait")
        require(pe.count(double) == 1, "Pilote embarqué")
        result["images"][str(i)] = dict(pe=sha(pe), image=support(
            OUT/f"double-{i}.raw", pe, kernel, boot.read_bytes(), conf, legal))
    (OUT/"double.json").write_text(json.dumps(result, indent=2)+"\n")


def executer():
    import laboratoire
    result = json.loads((OUT/"double.json").read_text())
    laboratoire.campagne(OUT/"double", [(OUT/f"double-{i}.raw", result["images"][str(i)]["image"])
                                      for i in CAS])


if __name__ == "__main__":
    require(sys.argv[1:] in (["construire"], ["executer"]), "Choisir construire ou executer")
    (construire if sys.argv[1] == "construire" else executer)()
