# SPDX-License-Identifier: MIT
"""Projection hôte de la lecture logicielle. Aucun cycle d'E/S ni destructeur."""
from hashlib import sha256
import json

import reservation as r


def entre(source, debut, fin):
    if source.count(debut) != 1:
        raise ValueError(debut)
    i = source.index(debut)
    return source[i:source.index(fin, i)]


def constante(source, nom):
    lignes = [l for l in source.splitlines() if l.startswith(nom + ":")]
    if len(lignes) != 1:
        raise ValueError(nom)
    return lignes[0] + "\n"


def chemin(fichier):
    return json.dumps(str(fichier))


def ajouter(path, unique):
    hw = r.HW
    mem = (hw.parent / "memory/mod.rs").read_text()
    m = (hw / "vtd_lab.rs").read_text()
    d = (hw / "nvme_domain.rs").read_text()
    n = (hw / "nvme/mod.rs").read_text()
    p = (hw / "nvme_domain/reuse.rs").read_text()
    b = (hw.parent / "sched/process/nvme/broker.rs").read_text()
    suivi = entre(b, "// Debut suivi emprunt.", "// Fin suivi emprunt.")
    suivi = unique(suivi, "use crate::hardware::nvme::Memory;\n"
                   "use crate::hardware::nvme_domain::{Domain, Origine};",
                   "use super::{Domain, Memory, Origine};")
    moteur = (
        f'#[path = {chemin(hw / "vtd_lab/format.rs")}] mod format;\n'
        + entre(m, "use format::{DID,", "const TE:")
        + entre(m, "const ANCHORS:", "const MMIO_SLOT:")
        + entre(m, "#[derive(Clone, Copy, Debug, Eq, PartialEq)]\npub(crate) enum Error", "/// Capacite interne.")
        + entre(m, "#[derive(Clone, Copy, Debug, Eq, PartialEq)]\npub(crate) struct Lease", "#[derive(Clone, Copy, Eq, PartialEq)]\npub(crate) struct FrameStamp")
        + entre(m, "#[derive(Clone, Copy, PartialEq, Eq)]\nenum State", "impl Mapping")
        + entre(m, "pub(crate) struct Engine {", "// Fin emprunt NVMe.")
        + "impl Engine {\n"
        + entre(m, "    fn lire_did(", "    pub(crate) fn parked(")
        + entre(m, "    pub(crate) fn close(", "    /// Annule une préparation")
        + "}\n"
    )
    domaine = (
        constante(d, "const PAGE") + constante(d, "const BAR_SLOT")
        + entre(d, "struct Bar {", "    fn snapshot(") + "}\n"
        + entre(d, "enum DataPage {", "impl DataPage")
        + entre(d, "enum State {", "/// Une instance physique")
        + entre(d, "pub(crate) struct Domain {", "// Fin emprunt voisin.")
        + entre(n, "#[derive(Clone, Copy, PartialEq, Eq)]\npub(crate) struct Memory {", "\n}") + "\n}\n"
        + "mod reuse { use super::{Lease, super::block::io::Frame};\n"
        + constante(p, "const SLOTS")
        + entre(p, "pub(super) struct Probe {", "\n}") + "\n}\n}\n"
    )
    # Reprendre la fabrication de l'inventaire du test PCI existant, avant
    # sa première assertion. La qualification s'exécute dans Bar::admitted.
    jeu = (hw / "pci_inventory/tests.rs").read_text()
    debut = jeu.index("fn profil_nvme_q35_ferme_et_bar_64_du_firmware()")
    inventaire = (
        "mod pci_fictive {\nuse super::pci_inventory::*;\n"
        + entre(jeu, "use std::collections::BTreeMap;", "#[test]")
        + "pub(super) fn inventaire() -> Vec<(Address, Function)> {\n"
        + entre(jeu[debut:], "    let mut fabric = Fabric::default();", "    assert_eq!(qualify_nvme(")
        .replace("let mut entries: Vec<_>", "let entries: Vec<_>")
        + "entries\n}\n}\n"
    )
    # Même table DMAR explicite que le test ACPI du noyau. Aucun objet
    # d'autorisation Drhd et aucun accès aux services de démarrage.
    jeu_acpi = (hw / "acpi/tests.rs").read_text()
    inventaire += (
        f'#[path = {chemin(hw / "acpi.rs")}] mod acpi_source;\n'
        + "mod dmar_fictive {\nuse super::acpi_source::{discover, Inventory, Error};\n"
        + "type Result<T> = core::result::Result<T, Error>;\n"
        + entre(jeu_acpi, "const RSDP: usize", "fn mcfg(")
        + entre(jeu_acpi, "fn dmar_q35(", "#[test]")
        + "pub(super) fn unite() -> (u64, u8) {\n"
        + "let d = probe(&image(false, dmar_q35(false))).unwrap().q35_dmar.unwrap();\n"
        + "assert!(d.explicit); (d.base, d.host_bits)\n}\n}\n"
    )
    hote = (r.ICI / "source_emprunt.rs").read_text()
    hote = unique(hote, 'include!("domaine.rs");', 'include!("domaine.rs");\n'
                  + '    #[cfg(feature = "nvme-registre-lab")]\n'
                  + f'    #[path = {chemin(r.ICI / "registre_nvme.rs")}] mod registre_nvme;\n'
                  + '    #[cfg(alias_nvme)]\n'
                  + f'    #[path = {chemin(r.ICI / "alias_nvme.rs")}] mod alias_nvme;')
    feuille = (entre(mem, "#[derive(Clone, Copy, Debug, PartialEq, Eq)]\npub enum Error {",
                     "/// Première opération refusée")
               + entre(mem, "fn installer_feuille_io<", "fn projeter_io<"))
    for nom, texte in (("moteur", moteur), ("domaine", domaine), ("inventaire", inventaire),
                        ("suivi", suivi), ("feuille", feuille)):
        if any(mot in texte for mot in ("unsafe ", ".regs.", "read_volatile", "write_volatile",
                                         "map_io(", "impl Drop", "fn publish(")):
            raise ValueError("accès hors projection " + nom)
        print(nom, sha256(texte.encode()).hexdigest(), flush=True)
        (path.parent / (nom + ".rs")).write_text(texte)
    chaine = unique(path.read_text(), "mod memory {", "mod memory {\n"
                    + constante(mem, "pub const PAGE") + constante(mem, "pub(crate) const IO_BASE"))
    path.write_text(unique(chaine, "mod hardware {", "mod hardware {\n"
                           + f'#[path = {chemin(hw / "pci_inventory.rs")}] mod pci_inventory;\n'
                           + 'include!("inventaire.rs");\n' + hote))
