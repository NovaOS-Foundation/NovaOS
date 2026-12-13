# SPDX-License-Identifier: MIT
"""Relier les deux projections Rust dans un seul processus hôte, hors Live."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import reservation as r


def unique(data, tag, replacement):
    if data.count(tag) != 1:
        raise ValueError(tag)
    return data.replace(tag, replacement)


def preparer(dest):
    dest.mkdir(parents=True, exist_ok=False)
    r.module(dest)
    source = (r.HW / "physical_dma.rs").read_text()
    start = source.index("pub(in crate::hardware) mod continuite {")
    end = source.index("// Fin de la remise fermée.", start)
    # Inclure intégralement le contrôle, sans le cfg de cible bare-metal.
    module = source[start:end]
    chemin = r.NOVA / "boot/preparation-a8/parcours_natif_tests.rs"
    banc = (dest / "banc.rs").read_text()
    banc = unique(banc, "mod hardware {", """mod hardware {
    pub(crate) use crate::amont::hardware::acpi;""")
    banc = unique(banc, "pub mod physical_dma {", """pub mod physical_dma {
        pub(crate) use crate::lecture;
""" + module + """
    #[cfg(doubler)]
    fn deux_fois<S: vtd_reelle::remise_plateforme::partage::cooperation::Destinataire>(
        suivi: continuite::Suivi<'_, S>, etat: &crate::amont::mmio::mac_passif::delegation::Etat<'_>,
    ) {
        let _ = suivi.confronter(etat);
        let _ = suivi.confronter(etat);
    }
    #[cfg(fabriquer)]
    fn fabriquer<'a>(designation: continuite::Designation<'a>, periode: &'a continuite::Periode) {
        let _ = continuite::Piece { designation, periode };
    }
""")
    banc = unique(banc, "mod memory {", """mod memory {
    pub(crate) mod firmware { pub(crate) use crate::amont::mmio; }""")
    # Les doubles A8 ne projettent que les champs lus de CouvertureDeclaree.
    # Tous les validateurs d'inventaire et de coopération viennent de la rlib.
    banc += """
extern crate self as novaos_vtd_multi;
use vtd_reelle::*;
use amont::{CouvertureDeclaree, admission_a8, annexe_optique, heap, lecture, rapport, smp};
#[path = """ + json.dumps(str(chemin)) + """] mod amont;
"""
    path = dest / "chaine.rs"
    path.write_text(banc)
    print("continuite", sha256(module.encode()).hexdigest(), flush=True)
    return path


def ajouter_froid(path):
    source = (r.HW / "physical_dma.rs").read_text()
    start = source.index("pub(in crate::hardware) mod remise_froide {")
    end = source.index("// Fin de la remise froide.", start)
    # Même règle et même emprunt que le processus NVMe. La cible de ce
    # banc est Darwin, seule la condition d'architecture est extérieure.
    debut, fin = "// Debut superviseur NVMe.", "// Fin superviseur NVMe."
    if source.count(debut) != 1 or source.count(fin) != 1:
        raise ValueError("délimitation du superviseur NVMe")
    commun = source[source.index(debut):source.index(fin, source.index(debut))]
    print("superviseur_nvme", sha256(commun.encode()).hexdigest(), flush=True)
    module = commun + source[start:end]
    print("remise_froide", sha256(module.encode()).hexdigest(), flush=True)
    # Même prédicat privé que l'entrée 5U, sans l'exporter dans la bibliothèque.
    garde = (r.NOVA / "boot/diagnostic-5u/garde.rs").read_text()
    debut = garde.index("pub(crate) fn repos(")
    repos = garde[debut:garde.index("\n}", debut) + 2]
    print("repos", sha256(repos.encode()).hexdigest(), flush=True)
    path.write_text(unique(path.read_text() + "\n" + repos + "\n", "pub mod physical_dma {", "pub mod physical_dma {\n" + module + """
    #[cfg(titre_lu)]
    fn substitution(t: &crate::amont::mmio::mac_passif::TitreFroid<'_>) {
        let _: &crate::amont::mmio::mac_passif::RemiseMac<'_> = t;
    }
    #[cfg(confrontation_double)]
    fn deux_controles(c: remise_froide::Confronte<'_>, t: Token, titre: remise_froide::TitreTardif) {
        let _ = c.rapprocher(None, t, 1, titre);
        let _ = c.rapprocher(None, t, 1, titre);
    }
    #[cfg(piece_froide)]
    fn piece<'a>(origine: remise_froide::Origine<'a>, periode: &'a remise_froide::Periode) {
        let _ = remise_froide::Piece { origine, periode };
    }
    #[cfg(prise_double)]
    fn reprise(p: remise_froide::Prise<'_>, etat: &crate::amont::mmio::mac_passif::delegation::Etat<'_>) {
        let _ = p.confronter(etat);
        let _ = p.confronter(etat);
    }
    #[cfg(lien_double)]
    fn doublon(lien: remise_froide::Liaison<'_>) {
        let _un = Some(lien);
        let _deux = Some(lien);
    }
"""))


def ajouter_vues(path):
    """Lire des descripteurs du modèle sans poser ni retirer de page."""
    from emprunt_nvme import entre, constante
    src = r.HW.parent
    mem = (src / "memory/mod.rs").read_text()
    arch = (src / "arch/x86_64/paging.rs").read_text()
    frames = (src / "memory/frames.rs").read_text()
    exacte = entre(mem, "pub(crate) fn vue_io_exacte(", "\nfn map_io_acces(")
    # La table du modèle et son cache UC sont indépendants des pages proposées.
    # Seul l'emprunt du tas du noyau est dirigé vers la table du fil d'essai.
    corps = unique(exacte, "crate::heap::with_pages(", "table_cpu::with_pages(")
    entree = (entre(arch, "pub fn leaf(", "\n#[cfg(")
              + entre(arch, "pub fn matches(", "pub fn publish()"))
    for nom, texte in (("vue_io_exacte", exacte), ("feuille_x86", entree)):
        if any(m in texte for m in ("unsafe", "asm!", "map_io(", "read_volatile", "write_volatile")):
            raise ValueError(nom)
        print(nom, sha256(texte.encode()).hexdigest(), flush=True)
    table = """
    use std::{cell::RefCell, collections::BTreeMap};
    enum Access { ReadOnly, ReadWrite, ReadExecute }
    mod frames {
""" + constante(frames, "pub const PHYS_MASK") + """
    }
    mod paging {
        use super::{Access, Error};
        pub fn device_cache() -> Result<u64, Error> { Ok(0x18) }
""" + constante(arch, "const NX") + entree + """
    }
    mod table_cpu {
        use super::*;
        #[derive(Default)]
        pub struct Espace(BTreeMap<u64, u64>, std::cell::Cell<usize>);
        #[derive(Default)]
        pub struct Memoire { pub space: Espace, pub frames: () }
        thread_local! { static TABLE: RefCell<Memoire> = RefCell::default(); }
        pub fn remplacer(pages: &[(usize,u64)]) {
            TABLE.with_borrow_mut(|m| {
                m.space = Espace::default();
                for &(va, entree) in pages {
                    assert!(m.space.0.insert(va as u64, entree).is_none());
                }
            });
        }
        pub fn lectures() -> usize {
            TABLE.with_borrow(|m| m.space.1.get())
        }
        pub fn retirer(va: usize) {
            TABLE.with_borrow_mut(|m| assert!(m.space.0.remove(&(va as u64)).is_some()));
        }
        impl Espace {
            pub fn descriptor(&self, _: &(), va: u64) -> Result<u64, Error> {
                self.1.set(self.1.get() + 1);
                self.0.get(&va).copied().ok_or(Error::Missing)
            }
        }
        pub fn with_pages<T>(f: impl FnOnce(&Memoire) -> Result<T, Error>) -> Result<T, Error> {
            TABLE.with_borrow(f)
        }
    }
    pub(crate) use table_cpu::{remplacer as feuilles, lectures, retirer};
""" + entre(mem, "#[derive(Clone, Copy, Debug, PartialEq, Eq)]\npub enum Error {", "pub type Result") + corps
    path.write_text(unique(path.read_text(),
                           '    pub fn vue_io_exacte(_: u64, _: usize) -> bool {\n        panic!("BAR")\n    }',
                           table))


def ajouter_domaine(path):
    # Sondes depuis un consommateur du noyau, à l'extérieur du module privé.
    with path.open("a") as source:
        source.write("""
#[cfg(feature = "nvme-domaine-lab")]
mod bornes_ram {
    #[allow(unused_imports)]
    use crate::hardware::physical_dma::natif::domaine_vide::{AncienneIdentite, DomaineRam};
    #[cfg(jeton_lu)]
    fn lire(r: &DomaineRam) {
        let _ = r.jeton;
    }
    #[cfg(ancien_lu)]
    fn extraire(a: AncienneIdentite) {
        let _ = a.0;
    }
    #[cfg(ancien_double)]
    fn rejouer(r: &DomaineRam, a: AncienneIdentite) {
        let _ = r.rejeter_ancien(a);
        let _ = r.rejeter_ancien(a);
    }
    #[cfg(domaine_emprunt_actif)]
    fn detacher(r: &mut DomaineRam, p: u64, g: u64, id: u32, classe: u32) {
        let vue = r.controler(p, g, id, classe).unwrap();
        r.invalider();
        let _ = vue.did();
    }
}
""")


def main(dest, froid=False, emprunt=False, registre=False, alias=False, vues=False,
         invite=False, domaine=False):
    path = preparer(dest)
    options = ["--cfg", "remise_fermee", "--test"]
    refus_attendus = [("doubler", "E0382"), ("fabriquer", "E0451")]
    filtres = ["continuite_efi::"]
    if domaine:
        ajouter_domaine(path)
        options.extend(["--cfg", 'feature="nvme-domaine-lab"'])
        filtres.append("hardware::physical_dma::natif::domaine_vide::tests::")
        refus_attendus.extend([("jeton_lu", "E0616"), ("ancien_lu", "E0616"),
                               ("ancien_double", "E0382"), ("domaine_emprunt_actif", "E0499")])
    if froid:
        ajouter_froid(path)
        options.extend(["--cfg", "prise_froide"])
        refus_attendus.extend([("piece_froide", "E0451"), ("prise_double", "E0382"),
                               ("lien_double", "E0382"), ("confrontation_double", "E0382"),
                               ("titre_lu", "E0308")])
        filtres.extend(["remise_froide::", "amont::remise_mac_tests::"])
    if emprunt:
        import emprunt_nvme
        emprunt_nvme.ajouter(path, unique)
        options.extend(["--cfg", "emprunt_nvme", "--cfg", 'feature="nvme-lab"'])
        filtres.extend(["hardware::acpi_source::tests::drhd_q35", "hardware::vtd_lab::format::tests::",
                        "hardware::pci_inventory::tests::profil_nvme_q35",
                        "hardware::pci_inventory::attribution_pci::tests::",
                        "hardware::physical_dma::superviseur_nvme::tests::",
                        "hardware::nvme_domain::titulaire_"])
        refus_attendus.extend([("domaine_emprunte", "E0506"), ("bail_emprunte", "E0506"),
                               ("suivi_double", "E0382"), ("projection_perimee", "E0505"),
                               ("passe_double", "E0382"), ("passe_echappee", "E0521"),
                               ("constat_emprunte", "E0506"), ("titre_emprunte", "E0502"),
                               ("affectation_echappee", "E0521")])
        if registre:
            options.extend(["--cfg", 'feature="nvme-registre-lab"'])
            filtres.append("hardware::nvme_domain::registre_nvme::")
            refus_attendus.append(("registre_emprunte", "E0502"))
            if alias:
                options.extend(["--cfg", "alias_nvme"])
                filtres.extend(["hardware::nvme_domain::alias_nvme::", "hardware::nvme_domain::feuille_alias::",
                                "hardware::pci_inventory::resources::lab::"])
                refus_attendus.append(("cle_alias_double", "E0382"))
                if vues:
                    ajouter_vues(path)
                    options.extend(["--cfg", "vues_voisines"])
                    filtres.append("prise_froide::relais::vues_voisines::")
                    if invite:
                        options.extend(["--cfg", 'feature="nvme-vues-lab"'])
                        filtres.append("hardware::nvme_domain::plan_invite::")
    for cpu, mode in (("aarch64", "arm64"), ("x86_64", "x86_64")):
        rust = [os.environ["RUSTC"], "--edition=2024", "--target", cpu + "-apple-darwin",
                "-Dwarnings", "-Coverflow-checks=yes", "-O"]
        deps = dest / ("deps-" + cpu)
        deps.mkdir()
        ext = ["-L", "dependency=" + str(deps)]
        for nom, src in (("novaos_vtd_multi", "boot/diagnostic-5u/lib.rs"),
                         ("ethernet_v1", "tests/ethernet_v1/lib.rs"),
                         ("ethernet_pci", "user/ethernet-pci/lib.rs"),
                         ("oracle_nic", "tests/ethernet_pci/modele.rs")):
            fichier = deps / ("lib" + nom + ".rlib")
            subprocess.run([*rust, "--crate-name", nom, "--crate-type=rlib",
                            *ext, r.NOVA / src, "-o", fichier], check=True)
            usage = "vtd_reelle" if nom == "novaos_vtd_multi" else nom
            ext.extend(["--extern", usage + "=" + str(fichier)])
        out = dest / cpu
        subprocess.run([*rust, *ext, *options, path, "-o", out], check=True)
        for cfg, code in refus_attendus:
            refus = subprocess.run([*rust, *ext, *options,
                                    "--cfg", cfg, path, "--emit=metadata", "--error-format=json",
                                    "-o", dest / "refus.rmeta"], text=True, stderr=subprocess.PIPE)
            erreurs = [json.loads(x) for x in refus.stderr.splitlines()]
            codes = [x["code"]["code"] for x in erreurs if x.get("code") and x["level"] == "error"]
            if refus.returncode == 0 or codes != [code]:
                raise RuntimeError(refus.stderr)
            print(cpu, cfg, code, flush=True)
        subprocess.run(["lipo", "-verify_arch", mode, out], check=True)
        print(cpu, sha256(out.read_bytes()).hexdigest(), flush=True)
        subprocess.run(["/usr/bin/arch", "-" + mode, out, "--test-threads=1",
                        "--nocapture", *filtres], check=True)


if __name__ == "__main__":
    if sys.argv[2:] == ["--domaine"]:
        main(Path(sys.argv[1]).resolve(), domaine=True)
        sys.exit(0)
    profils = ("--prise-froide", "--emprunt-nvme", "--registre-nvme", "--alias-nvme", "--vues-voisines", "--vues-invite")
    if len(sys.argv) not in (2, 3) or (len(sys.argv) == 3 and sys.argv[2] not in profils):
        raise SystemExit("remise_fermee.py SORTIE [--domaine|" + "|".join(profils) + "]")
    main(Path(sys.argv[1]).resolve(), froid=len(sys.argv) == 3,
         emprunt=sys.argv[-1] in profils[1:] and len(sys.argv) == 3,
         registre=sys.argv[-1] in profils[2:] and len(sys.argv) == 3,
         alias=sys.argv[-1] in profils[3:] and len(sys.argv) == 3,
         vues=sys.argv[-1] in profils[4:] and len(sys.argv) == 3,
         invite=sys.argv[2:] == ["--vues-invite"])
