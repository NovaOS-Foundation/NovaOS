#!/usr/bin/env python3
"""v0.25.2 — chaîne Secure Boot : shim de Debian (signé Microsoft) → Limine
signé par le certificat NovaOS (inscrit dans MokList) → noyau vérifié par
l'empreinte BLAKE2B de limine.conf (sceller_demarrage.py, appelé avant).

Entrées (environnement) :
  NOVA_SB_CERT, NOVA_SB_CLE  certificat et clé privée NovaOS (PEM). La clé ne
                             quitte jamais la machine qui signe.
  NOVA_SB_SHIM               dossier contenant shimx64.efi.signed,
                             mmx64.efi.signed (et/ou leurs équivalents aa64),
                             extraits des paquets Debian shim-signed et
                             shim-helpers-<arch>-signed.
Outils : osslsigncode, llvm-objcopy (composant llvm-tools de la chaîne
épinglée), mtools.

Usage : secure_boot.py RACINE_ESP ARCH
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

# shim (≥ 15.3) refuse une seconde étape sans section .sbat sous Secure Boot.
SBAT = (
    "sbat,1,SBAT Version,sbat,1,https://github.com/rhboot/shim/blob/main/SBAT.md\n"
    "limine,1,Limine,limine,10.8.5,https://github.com/limine-bootloader/limine\n"
)


def outil_llvm(nom):
    # rustc de la chaîne épinglée (celui du PATH peut être un autre compilateur).
    rustc = ["rustup", "run", "nightly-2026-12-18", "rustc"]
    sysroot = subprocess.check_output([*rustc, "--print", "sysroot"], text=True).strip()
    hote = subprocess.check_output([*rustc, "-vV"], text=True)
    hote = next(l.split()[1] for l in hote.splitlines() if l.startswith("host:"))
    chemin = Path(sysroot) / "lib/rustlib" / hote / "bin" / nom
    assert chemin.exists(), f"{nom} absent : rustup component add llvm-tools"
    return str(chemin)


def signer(source, cible, sbat=True):
    with tempfile.TemporaryDirectory() as t:
        intermediaire = Path(t) / "image.efi"
        if sbat:
            (Path(t) / "sbat.csv").write_text(SBAT)
            subprocess.run([outil_llvm("llvm-objcopy"), "--add-section", f".sbat={t}/sbat.csv",
                            "--set-section-flags", ".sbat=data,readonly", source, intermediaire], check=True)
        else:
            shutil.copy(source, intermediaire)
        sortie = Path(t) / "signe.efi"
        subprocess.run(["osslsigncode", "sign", "-h", "sha256", "-certs", os.environ["NOVA_SB_CERT"],
                        "-key", os.environ["NOVA_SB_CLE"], "-in", intermediaire, "-out", sortie],
                       check=True, stdout=subprocess.DEVNULL)
        shutil.copy(sortie, cible)


def image_fat(esp, cible):
    """Image FAT El Torito (limine-uefi-cd.bin) reconstruite avec la chaîne signée."""
    fichiers = sorted(p for p in esp.iterdir() if p.is_file())
    taille = sum(p.stat().st_size for p in fichiers) + (1 << 20)
    secteurs = (taille // 512 + 2047) // 2048 * 2048
    cible.unlink(missing_ok=True)
    subprocess.run(["mformat", "-i", cible, "-C", "-T", str(secteurs), "-h", "2", "-s", "32", "::"], check=True)
    subprocess.run(["mmd", "-i", cible, "::/EFI", "::/EFI/BOOT"], check=True)
    for p in fichiers:
        subprocess.run(["mcopy", "-i", cible, p, f"::/EFI/BOOT/{p.name}"], check=True)


def main():
    racine, arch = Path(sys.argv[1]), sys.argv[2]
    esp = racine / "EFI/BOOT"
    shim = Path(os.environ["NOVA_SB_SHIM"])
    suffixe = {"x86_64": "x64", "aarch64": "aa64"}[arch]
    premier = esp / f"BOOT{suffixe.upper()}.EFI"
    # Seconde étape chargée par shim : Limine (x86) ou le relais bootid (ArmVirt),
    # qui charge à son tour LIMINE.EFI.
    signer(premier, esp / f"grub{suffixe}.efi")
    if (esp / "LIMINE.EFI").exists():
        signer(esp / "LIMINE.EFI", esp / "LIMINE.EFI")
    shutil.copy(shim / f"shim{suffixe}.efi.signed", premier)
    shutil.copy(shim / f"mm{suffixe}.efi.signed", esp / f"mm{suffixe}.efi")
    image_fat(esp, racine / "boot/limine-uefi-cd.bin")
    print(f"Secure Boot : shim Debian → grub{suffixe}.efi signé "
          f"({subprocess.check_output(['openssl', 'x509', '-noout', '-subject', '-in', os.environ['NOVA_SB_CERT']], text=True).strip()})")


if __name__ == "__main__":
    main()
