"""Construit un seul premier PE USB et lie sa configuration à l'ELF complet."""

import argparse
import hashlib
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
NOVA = HERE.parents[1]
sys.path[:0] = [str(NOVA / "tests/ethernet_pci"), str(NOVA / "scripts")]
from construire import compile as construire_paquets
import protections_x86 as protections


def run(argv, env):
    subprocess.run(argv, env=env, cwd=NOVA, check=True)


def assembler(out, source, temoin=None, collecte=False, choix_collecte=False, novalogs=False, usb_natif=False, sondes_ibt=(), garde_i219=False, prise_i219=False, irq_i219=False, lien_i219=False, trame_i219=False, refus_i219=False, reception_i219=False, ecriture_i219=False, journal_usb=False):
    out = out.resolve()
    root = protections.racine_build()
    if root not in out.parents or shutil.disk_usage(root).free < 32 << 30:
        raise ValueError("OS-build et réserve disque requis")
    out.mkdir(mode=0o700, exist_ok=False)
    construire_paquets(
        out / "paquets", 68 << 20, identification=True, paquets_seuls=True
    )
    return compiler_systeme(out, source, temoin, collecte, choix_collecte, novalogs, usb_natif, sondes_ibt, garde_i219, prise_i219, irq_i219, lien_i219, trame_i219, refus_i219, reception_i219, ecriture_i219, journal_usb)


def compiler_systeme(out, source, temoin=None, collecte=False, choix_collecte=False, novalogs=False, usb_natif=False, sondes_ibt=(), garde_i219=False, prise_i219=False, irq_i219=False, lien_i219=False, trame_i219=False, refus_i219=False, reception_i219=False, ecriture_i219=False, journal_usb=False):
    canal = protections.canal()
    cfg = {
        **os.environ,
        "PATH": "/opt/homebrew/opt/llvm/bin:" + os.environ["PATH"],
        "CARGO_TARGET_DIR": str(out / "cargo"),
        "TMPDIR": str(out),
        "PYTHONDONTWRITEBYTECODE": "1",
        "NOVA_PAQUETS_ETHERNET": str(out / "paquets"),
        "RUSTC": subprocess.check_output(
            ["rustup", "which", "--toolchain", canal, "rustc"], text=True
        ).strip(),
    }
    opts = [
        "--remap-path-prefix",
        f"{NOVA.parent}=/nova",
        "--remap-path-prefix",
        f"{out}=/build",
        "--remap-path-prefix",
        f"{Path.home()}/.cargo=/cargo",
        "--remap-path-prefix",
        f"{Path.home()}/.rustup=/rustup",
    ]
    cargo = [
        "rustup",
        "run",
        canal,
        "cargo",
        "build",
        "--offline",
        "--locked",
        "--release",
        "--target",
        "x86_64-unknown-none",
    ]
    cfg["CARGO_ENCODED_RUSTFLAGS"] = "\x1f".join(
        opts
        + protections.PROGRAMME
        + [
            "-C",
            f"link-arg=-T{NOVA}/user/gestionnaire-4d/acteur.ld",
        ]
    )
    run(
        [
            *cargo,
            "--manifest-path",
            NOVA / "user/gestionnaire-4d/Cargo.toml",
            "--bin",
            "inventaire",
            "--features",
            "inventaire-passif",
        ],
        cfg,
    )
    release = out / "cargo/x86_64-unknown-none/release"
    cfg["NOVA_A8_GESTIONNAIRE"] = str(release / "inventaire")
    # Cette variable remplace les options de .cargo/config.toml : les reprendre toutes.
    cfg["CARGO_ENCODED_RUSTFLAGS"] = "\x1f".join(opts + protections.options_noyau())
    feature = "collecte-pci" if collecte or choix_collecte else "live-admission-a8"
    if novalogs:
        cfg["CARGO_ENCODED_RUSTFLAGS"] += '\x1f--cfg\x1fcurve25519_dalek_backend="serial"'
        feature = "novalogs-diagnostic-q35"
    if usb_natif:
        feature = "photo-decodeurs" if choix_collecte else "novalogs-usb-natif"
    if journal_usb:
        if feature != "photo-decodeurs" or garde_i219:
            raise ValueError("Le journal sur la clé complète le profil photo, sans essai I219")
        feature = "novalogs-usb-ecriture"
    if (collecte or choix_collecte or novalogs or usb_natif) and temoin is not None:
        raise ValueError("Collecte et témoin de laboratoire incompatibles")
    if temoin is not None:
        if out.name != "temoin" or temoin.resolve(strict=True) != out.parent / "aperture-q35.bin":
            raise ValueError("Le témoin est réservé au binaire de laboratoire distinct")
        cfg["NOVA_Q35_MMIO_RESOURCE"] = str(temoin.resolve())
        feature = "mmio-temoin-q35"
    if garde_i219 or journal_usb:
        # Sans la garde du chargeur, l'essai I219 refuserait de démarrer, et la
        # clé de journal laisserait les cartes libres jusqu'au noyau.
        pe = (source / "bin/BOOTX64.EFI").read_bytes()
        if any(struct.pack("<Q", x) not in pe for x in (0x7D1F0C5A9BE34E62, 0xD3A86B1475F2C09E)):
            raise ValueError("Le chargeur ne porte pas la garde DMA")
    if irq_i219 and not prise_i219:
        raise ValueError("Interruption de l'I219 sans prise")
    if lien_i219 and (irq_i219 or not prise_i219):
        raise ValueError("Lecture du lien de l'I219 : prise seule, sans interruption")
    if refus_i219 and not trame_i219:
        raise ValueError("Essai du refus sans envoi de trame")
    if (reception_i219 or ecriture_i219) and (refus_i219 or not trame_i219 or reception_i219 and ecriture_i219):
        raise ValueError("Réception par l'I219 : --trame-i219, et un seul essai par clé")
    if trame_i219 and not lien_i219:
        raise ValueError("Envoi d'une trame par l'I219 sans lecture du lien")
    if prise_i219 and not garde_i219:
        raise ValueError("Prise de l'I219 sans garde DMA")
    if garde_i219:
        if feature != "photo-decodeurs":
            raise ValueError("Essai DMA I219 réservé au profil photo")
        feature += ",ecriture-i219" if ecriture_i219 else ",reception-i219" if reception_i219 else ",refus-i219" if refus_i219 else ",trame-i219" if trame_i219 else ",lien-i219" if lien_i219 else ",interruption-i219" if irq_i219 else ",prise-i219" if prise_i219 else ",releve-i219"
    run([*cargo, "-p", "novaos", "--features", feature], cfg)
    os.environ["PATH"] = cfg["PATH"]
    for programme in (release / "inventaire", out / "paquets/alx.elf", out / "paquets/e1000e.elf"):
        protections.verifier_programme(programme)
    print("Protections du noyau :", protections.verifier_noyau(release / "novaos", sondes_ibt))
    stage = out / "stage"
    stage.mkdir()
    run(
        [
            "llvm-objcopy",
            "--strip-all",
            "--keep-symbol=nova_start",
            "--keep-symbol=nova_a8_terminal",
            "--keep-symbol=nova_a8_identifier_pilote",
            release / "novaos",
            stage / "NOVAOS.ELF",
        ],
        cfg,
    )
    kernel = (stage / "NOVAOS.ELF").read_bytes()
    for path in (
        release / "inventaire",
        out / "paquets/alx.elf",
        out / "paquets/e1000e.elf",
    ):
        if path.read_bytes() not in kernel:
            raise ValueError(f"Image utilisateur absente : {path.name}")
    duree = 8 if choix_collecte else 0
    chemin = "    protocol: limine\n    path: boot():/NOVAOS.ELF#" + hashlib.blake2b(kernel).hexdigest()
    cmdline = "smp-test sans-qr" if choix_collecte and not journal_usb else "smp-test"
    titre = "essai DMA et releve I219" if garde_i219 else "diagnostic passif"
    if journal_usb:
        # Le noyau pose la garde DMA : l'intitulé doit le dire avant le choix.
        titre = "essai protection DMA permanente + journal sur la cle USB"
        duree = 15
    if garde_i219:
        # Armer avant ExitBootServices fige le firmware du Dynabook.
        titre = "essai v10 ACTIF : une ecriture interdite, refus attendu" if ecriture_i219 else "essai v9 ACTIF : une seule trame recue du Mac" if reception_i219 else "essai v8 ACTIF : un acces interdit, refus attendu" if refus_i219 else "essai v7 ACTIF : une seule trame envoyee au Mac" if trame_i219 else "essai v6 ACTIF : etat du cable reseau, sans envoi" if lien_i219 else "essai v5 ACTIF : prise de la carte reseau, une interruption" if irq_i219 else "essai ACTIF : prise de la carte reseau" if prise_i219 else "essai DMA : lecture seule"
        duree = 15
        cmdline += " garde-cartes-coupees"
    menu = (f"timeout: {duree}\neditor_enabled: no\nremember_last_entry: no\nserial: yes\nhash_mismatch_panic: yes\n"
            f"\n/NovaOS {titre}\n{chemin}\n    kaslr: yes\n    cmdline: {cmdline}\n")
    # Une planche QR cacherait l'écran de l'essai : une seule entrée.
    if choix_collecte and not garde_i219 and not journal_usb:
        menu += f"\n/NovaOS diagnostic passif + collecte QR\n{chemin}\n    kaslr: yes\n    cmdline: smp-test\n"
        menu += f"\n/NovaOS diagnostic passif + QR brut sans compression\n{chemin}\n    kaslr: yes\n    cmdline: smp-test qr-brut\n"
    conf = menu.encode("ascii")
    protections.verifier_image(kernel, conf)
    (stage / "limine.conf").write_bytes(conf)
    shutil.copyfile(source / "bin/BOOTX64.EFI", stage / "BOOTX64.EFI")
    run(
        [
            source / "bin/limine",
            "enroll-config",
            stage / "BOOTX64.EFI",
            hashlib.blake2b(conf).hexdigest(),
        ],
        cfg,
    )
    notices(stage / "TIERS.TXT", source, cfg)
    return stage


def notices(legal, source, cfg):
    run(
        [
            sys.executable,
            NOVA / "scripts/licences_service.py",
            "x86_64-unknown-none",
            legal,
        ],
        cfg,
    )
    with legal.open("ab") as f:
        for p in (
            NOVA / "LICENSE",
            *sorted((NOVA / "licenses").glob("*.txt")),
            *(
                source / x
                for x in (
                    "COPYING",
                    "3RDPARTY.md",
                    "flanterm/LICENSE",
                    "freestnd-c-hdrs/LICENSE",
                    "limine-protocol/LICENSE",
                    "libfdt/BSD-2-Clause",
                    "picoefi/COPYING",
                    "picoefi/LICENSES/LicenseRef-scancode-bsd-no-disclaimer-unmodified.txt",
                )
            ),
        ):
            f.write(b"\n" + p.name.encode() + b"\n" + p.read_bytes())
        stb = (source / "common/lib/stb_image.h").read_bytes()
        f.write(stb[stb.index(b"ALTERNATIVE A - MIT License") :])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("sortie", type=Path)
    p.add_argument("source_limine", type=Path)
    p.add_argument("--temoin-q35", type=Path)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--collecte-pci", action="store_true")
    mode.add_argument("--choix-collecte", action="store_true", help="Diagnostic par défaut, collecte optique sur sélection")
    mode.add_argument("--novalogs-q35", action="store_true", help="Export post-EBS si bail Q35, sinon collecte QR")
    mode.add_argument("--novalogs-usb", action="store_true", help="Observer la provenance USB sans signataire du banc")
    mode.add_argument("--photo-decodeurs", action="store_true", help="Photo par défaut, secours QR facultatif")
    mode.add_argument("--journal-usb", action="store_true",
                      help="Photo par défaut, puis journal écrit sur la clé par le pilote USB natif, sous la garde DMA permanente")
    p.add_argument("--garde-i219", action="store_true",
                   help="Avec --photo-decodeurs : garde DMA active et relevé de l'I219 en lecture seule")
    p.add_argument("--prise-i219", action="store_true",
                   help="Avec --garde-i219 : prise et restitution de l'I219, sans interruption ni DMA")
    p.add_argument("--interruption-i219", action="store_true",
                   help="Avec --prise-i219 : ajoute une seule interruption par message")
    p.add_argument("--reception-i219", action="store_true",
                   help="avec --trame-i219 : une trame reçue au lieu d'être envoyée")
    p.add_argument("--ecriture-i219", action="store_true",
                   help="avec --trame-i219 : réception vers une adresse interdite, refus attendu")
    p.add_argument("--refus-i219", action="store_true",
                   help="Avec --trame-i219 : trame placée à une adresse interdite, refus attendu")
    p.add_argument("--trame-i219", action="store_true",
                   help="Avec --lien-i219 : envoie une seule trame, réception arrêtée")
    p.add_argument("--lien-i219", action="store_true",
                   help="Avec --prise-i219 : lit l'état du lien, sans interruption ni trame")
    p.add_argument("--sonde-ibt", action="append", default=[], metavar="SYMBOLE",
                   help="Noyau d'essai : cible volontairement sans ENDBR64")
    a = p.parse_args()
    assembler(a.sortie, a.source_limine.resolve(strict=True), a.temoin_q35, a.collecte_pci, a.choix_collecte or a.photo_decodeurs or a.journal_usb, a.novalogs_q35, a.novalogs_usb or a.photo_decodeurs or a.journal_usb, a.sonde_ibt, a.garde_i219, a.prise_i219, a.interruption_i219, a.lien_i219, a.trame_i219, a.refus_i219, a.reception_i219, a.ecriture_i219, a.journal_usb)
