# SPDX-License-Identifier: MIT
"""Construire les deux acteurs et leur courtier depuis la composition contrôlée."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys

NOVA = Path(__file__).resolve().parents[2]
ROOT = NOVA.parent
BASE = ROOT.parent


def commande(*args, env):
    print("+", *args, flush=True)
    sp.run(args, cwd=NOVA, env=env, check=True)


def main():
    if sys.argv[1:] not in ([], ["--net2"], ["--net3"], ["--net4"], ["--vitesses"], ["--renegociation"], ["--oem"], ["--oem-auto"], ["--oem-novanet"], ["--oem-autonome"], ["--oem-observe"], ["--oem-mixte"], ["--oem-ferme"], ["--oem-amont"], ["--oem-froid"]):
        raise SystemExit("usage: construire_isolation.py [--net2|--net3|--net4|--vitesses|--renegociation|--oem|--oem-auto|--oem-novanet|--oem-autonome|--oem-observe|--oem-mixte|--oem-ferme|--oem-amont|--oem-froid]")
    renegociation = sys.argv[1:] == ["--renegociation"]
    auto = renegociation or sys.argv[1:] == ["--vitesses"]
    net4 = auto or sys.argv[1:] == ["--net4"]
    net3 = net4 or sys.argv[1:] == ["--net3"]
    mixte = sys.argv[1:] == ["--oem-mixte"]
    observe = mixte or sys.argv[1:] == ["--oem-observe"]
    autonome = observe or sys.argv[1:] == ["--oem-autonome"]
    novanet = autonome or sys.argv[1:] == ["--oem-novanet"]
    oem_auto = novanet or sys.argv[1:] == ["--oem-auto"]
    froid = sys.argv[1:] == ["--oem-froid"]
    amont = froid or sys.argv[1:] == ["--oem-amont"]
    ferme = amont or sys.argv[1:] == ["--oem-ferme"]
    oem = ferme or oem_auto or sys.argv[1:] == ["--oem"]
    net2 = bool(sys.argv[1:]) and not oem
    sys.path.insert(0, str(ROOT / "components"))
    import novacoreutils as nc
    nc.verify(ROOT / "components")
    if BASE.parents[1].name != "OS-build" or shutil.disk_usage(BASE).free < 34 << 30:
        raise ValueError("Emplacement ou réserve")
    tmp = BASE / "tmp"
    rust = sp.check_output(["rustup", "which", "--toolchain", "stable", "rustc"],
                           text=True).strip()
    env = dict(nc.ENV, RUSTC=rust, TMPDIR=str(tmp), CARGO_NET_OFFLINE="true",
               RUSTUP_AUTO_INSTALL="0", CARGO_TARGET_DIR=str(BASE / "iso-cargo"))
    env["PATH"] = str(Path(rust).parent) + os.pathsep + env["PATH"]
    commande(rust, "-vV", env=env)
    commande("cargo", "-V", env=env)
    for target in ("x86_64-unknown-none", "aarch64-unknown-none-softfloat"):
        if oem and not target.startswith("x86_64"):
            continue
        out = BASE / ("iso-" + target)
        out.mkdir(mode=0o700)
        flags = [rust, "--edition=2024", "--target", target, "-Cpanic=abort",
                 "-Copt-level=s", "-Coverflow-checks=yes", "-Crelocation-model=static",
                 "--remap-path-prefix", f"{ROOT}=/nova"]
        if oem:
            flags.extend(("--cfg", "oem_ferme_ram" if ferme else "oem_ram"))
            if oem_auto:
                flags.extend(("--cfg", "oem_auto_ram"))
            if novanet:
                flags.extend(("--cfg", "oem_novanet_ram"))
            if autonome:
                flags.extend(("--cfg", "oem_autonome_ram"))
            if observe:
                flags.extend(("--cfg", "oem_observe_ram"))
            if mixte:
                flags.extend(("--cfg", "oem_mixte_ram"))
        if net2:
            flags.extend(("--cfg", "net2_ram"))
        if net3:
            flags.extend(("--cfg", "net3_ram"))
        if net4:
            flags.extend(("--cfg", "net4_ram"))
        if auto:
            flags.extend(("--cfg", "vitesses_ram"))
        if renegociation:
            flags.extend(("--cfg", "renegociation_ram"))
        if target.startswith("x86"):
            flags.append("-Cno-redzone=yes")
        for lib, src in (("ethernet_v1", "tests/ethernet_v1/lib.rs"),
                         ("ethernet_pci", "user/ethernet-pci/lib.rs")):
            dest = out / f"lib{lib}.rlib"
            commande(*flags, "--crate-name", lib, "--crate-type=rlib", src, "-o", dest, env=env)
            flags.extend(("--extern", f"{lib}={dest}"))
        actor = out / "acteur.elf"
        script = Path("user/gestionnaire-4d/acteur.ld")
        if renegociation or novanet:
            # L'Endpoint du service et les temporaires de ses appels viennent
            # s'ajouter à la pile du pilote, dans cet acteur de laboratoire seul.
            original = (ROOT / "novaOS" / script).read_text()
            if original.count(". += 64K;") != 1:
                raise ValueError("Réserve de pile de référence inconnue")
            script = out / "acteur-service.ld"
            script.write_text(original.replace(". += 64K;", ". += 256K;"))
        commande(*flags, "--cfg", "bail_ram", "-Cstrip=symbols", "-Clink-arg=-zmax-page-size=4096",
                 f"-Clink-arg=-T{script}", "-L", out,
                 "tests/vtd_natif/acteur_remise_invitee.rs" if ferme else "user/ethernet-pci/acteur.rs",
                 "-o", actor, env=env)
        commande("cargo", "build", "--release", "--locked", "--offline", "--target", target,
                 "-p", "novaos", "--features", "ethernet-oem-froid-ram" if froid else "ethernet-oem-amont-ram" if amont else "ethernet-oem-ferme-ram" if ferme else "ethernet-oem-mixte-ram" if mixte else "ethernet-oem-observe-ram" if observe else "ethernet-oem-autonome-ram" if autonome else "ethernet-oem-novanet-ram" if novanet else "ethernet-oem-auto-ram" if oem_auto else "ethernet-oem-ram" if oem else "ethernet-renegociation-ram" if renegociation else "ethernet-vitesses-ram" if auto else "ethernet-net4-ram" if net4 else "ethernet-net3-ram" if net3 else "ethernet-net2-ram" if net2 else "ethernet-bail-ram",
                 env=dict(env, NOVA_THREAD_PROBE_ELF=str(actor)))
        kernel = out / "novaos"
        shutil.copyfile(BASE / "iso-cargo" / target / "release/novaos", kernel)
        if kernel.read_bytes().count(actor.read_bytes()) != 1:
            raise ValueError("Acteur absent ou ambigu")
        print(json.dumps({p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                          for p in (actor, kernel, ROOT / "components/.novacoreutils.json")}),
              flush=True)


if __name__ == "__main__":
    main()
