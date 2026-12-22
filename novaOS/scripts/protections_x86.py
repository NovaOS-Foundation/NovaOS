"""Protections obligatoires des images PC : options de construction et contrôle du résultat.

Les options du noyau viennent de .cargo/config.toml et le compilateur de
rust-toolchain.toml, pour qu'aucun constructeur ne puisse s'en écarter.
"""

from pathlib import Path
import re
import subprocess
import tomllib

NOVA = Path(__file__).resolve().parents[1]
CIBLE = "x86_64-unknown-none"
EXIGEES = ("relocation-model=pie", "stack-protector=strong", "cf-protection=branch", "jump-tables=no")
# Programmes Ring 3 : statiques relogeables, sans relocation dans le texte.
PROGRAMME = [
    "-Crelocation-model=pie",
    "-Cno-redzone=yes",
    "-Coverflow-checks=on",
    "-Clink-arg=-pie",
    "-Clink-arg=--no-dynamic-linker",
    "-Clink-arg=-ztext",
    "-Clink-arg=-zmax-page-size=4096",
]


def exiger(condition, message):
    if not condition:
        raise ValueError("Protection manquante : " + message)


def canal():
    nom = tomllib.loads((NOVA / "rust-toolchain.toml").read_text())["toolchain"]["channel"]
    exiger(re.fullmatch(r"nightly-\d{4}-\d{2}-\d{2}", nom), "compilateur daté")
    return nom


def options_noyau():
    options = tomllib.loads((NOVA / ".cargo/config.toml").read_text())["target"][CIBLE]["rustflags"]
    for option in EXIGEES:
        exiger(option in options, option)
    return options


def racine_build():
    """OS-build qui contient les sources assemblées, ou voisin d'un de leurs parents."""
    for parent in NOVA.parents:
        if parent.name == "OS-build":
            return parent
        if (parent / "OS-build").is_dir():
            return (parent / "OS-build").resolve()
    raise ValueError("OS-build introuvable")


def _outil(*args):
    return subprocess.check_output([str(a) for a in args], text=True)


def _segments(elf):
    entete = _outil("llvm-readelf", "-hlSW", elf)
    exiger(re.search(r"Type:\s+DYN\b", entete), f"{elf.name} relogeable")
    exiger("INTERP" not in entete, f"{elf.name} sans éditeur de liens dynamique")
    droits = re.findall(r"^\s+LOAD\s+(?:0x\w+\s+){5}([RWE ]{3})", entete, re.M)
    exiger(droits, f"{elf.name} : segments lisibles")
    exiger(not any("W" in d and "E" in d for d in droits), f"{elf.name} W^X")
    relocations = _outil("llvm-readelf", "-rW", elf)
    types = set(re.findall(r"\b(R_X86_64_\w+)", relocations))
    exiger(types <= {"R_X86_64_RELATIVE"}, f"{elf.name} : relocations {sorted(types)}")
    return entete, relocations


def verifier_programme(elf):
    _segments(Path(elf))


def verifier_noyau(elf, sondes=()):
    """Contrôle l'ELF avant retrait des symboles. `sondes` nomme les cibles sans
    ENDBR64 qu'un noyau d'essai contient exprès pour exercer l'IBT."""
    elf = Path(elf)
    entete, relocations = _segments(elf)
    exiger(relocations.count("R_X86_64_RELATIVE") > 0, "KASLR (aucune relocation)")
    brut = elf.read_bytes()
    exiger(b"attempt to add with overflow" in brut, "débordements d'entiers contrôlés")
    sections = [
        (m[1], int(m[2], 16), int(m[3], 16), int(m[4], 16))
        for m in re.finditer(r"\]\s+(\.\S+)\s+\S+\s+(\w{16})\s+(\w+)\s+(\w+)", entete)
    ]
    texte = [s for s in sections if s[0].startswith(".text")]
    cibles = set()

    def noter(adresse):
        if any(va <= adresse < va + taille for _, va, _, taille in texte):
            cibles.add(adresse)

    for m in re.finditer(r"R_X86_64_RELATIVE\s+([0-9a-f]+)$", relocations, re.M):
        noter(int(m[1], 16))
    lignes = _outil("llvm-objdump", "-d", "--no-show-raw-insn", "--print-imm-hex", elf).splitlines()
    symboles, lectures, fonction = {}, {}, ""
    for i, ligne in enumerate(lignes):
        if m := re.match(r"^([0-9a-f]{16}) <(.*)>:$", ligne):
            fonction = m[2]
            symboles[int(m[1], 16)] = fonction
        elif re.search(r"\b(?:jmp|call)q?\s+\*", ligne):
            exiger("notrack" not in ligne, f"saut NOTRACK dans {fonction}")
            table = "jmp" in ligne and "%" in ligne and any("movslq" in x for x in lignes[max(0, i - 6) : i])
            exiger(not table, f"table de sauts dans {fonction}")
        elif m := re.search(r"\blea\w?\s.*# 0x([0-9a-f]+)", ligne):
            noter(int(m[1], 16))
        # Lecture au prologue puis relecture au retour ; l'échec passe par la GOT.
        if "<__stack_chk_guard>" in ligne and "mov" in ligne:
            lectures[fonction] = lectures.get(fonction, 0) + 1
    canaris = [f for f, n in lectures.items() if n >= 2]
    exiger(len(canaris) >= 20, f"canaris de pile ({len(canaris)} fonctions)")
    for adresse in sorted(cibles):
        _, va, debut, _ = next(s for s in texte if s[1] <= adresse < s[1] + s[3])
        nom = symboles.get(adresse, hex(adresse))
        balise = brut[debut + adresse - va :][:4] == b"\xf3\x0f\x1e\xfa"
        exiger(balise or any(s in nom for s in sondes), f"ENDBR64 absent de {nom}")
    return dict(cibles=len(cibles), canaris=len(canaris), relocations=relocations.count("R_X86_64_RELATIVE"))


def verifier_image(noyau, configuration):
    """Contrôle les octets livrés : menu scellé, KASLR demandé, aucun chemin personnel."""
    menu = configuration.decode("ascii")
    entrees = menu.count("protocol: limine")
    exiger(entrees and menu.count("    kaslr: yes\n") == entrees, "KASLR dans chaque entrée du menu")
    exiger(len(re.findall(r"path: boot\(\):/\S+#[0-9a-f]{128}\n", menu)) == entrees, "empreinte du noyau")
    exiger("editor_enabled: no\n" in menu and "hash_mismatch_panic: yes\n" in menu, "menu verrouillé")
    exiger(str(Path.home()).encode() not in noyau, "chemin personnel dans l'image")
