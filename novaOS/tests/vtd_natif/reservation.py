# SPDX-License-Identifier: MIT
"""Compile le module natif intégral et ses dépendances privées avec des entrées en RAM."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ICI = Path(__file__).resolve().parent
NOVA = ICI.parents[1]
HW = NOVA / "kernel/src/hardware"
DMA = HW / "physical_dma"


def module(dest):
    types = (HW / "physical_dma.rs").read_text()
    types = types[types.index("#[derive("):types.index("/// Réserve un domaine fermé")]
    # Les tests enfants accèdent aux membres privés sans exposer un constructeur.
    natif = (DMA / "natif.rs").read_bytes()
    texte = natif + ('\n#[path = ' + json.dumps(str(ICI / "reservation_cas.rs")) +
                     '] mod reservation_cas;\n').encode()
    cible = dest / "natif.rs"
    cible.write_bytes(texte)
    assert cible.read_bytes()[:len(natif)] == natif
    print("natif.rs", hashlib.sha256(natif).hexdigest(), flush=True)
    mods = ""
    for nom in ("tables", "suivi_irq", "port_oem", "natif"):
        chemin = cible if nom == "natif" else DMA / (nom + ".rs")
        # Avertissements historiques des modules frères importés seuls.
        if nom == "suivi_irq":
            mods += "#[allow(deprecated)]\n"
        if nom == "port_oem":
            mods += "#[allow(unused_imports)]\n"
        mods += f'#[path = {json.dumps(str(chemin))}] pub(crate) mod {nom};\n'
    modele = (ICI / "reservation_hote.rs").read_text()
    assert modele.count("// TYPES") == modele.count("// MODULES") == 1
    # Conserver le corps du raccord et ses visibilités. Seules les vingt
    # conditions de cible du fournisseur natif sont remplacées sur l'hôte.
    ipc = (HW.parent / "sched/process/ipc/mod.rs").read_text()
    debut = ipc.index("pub(super) mod depot_prive {")
    fin = ipc.index("\n}", debut) + 2
    depot = ipc[debut:fin]
    garde = '#[cfg(all(target_os = "none", target_arch = "x86_64"))]'
    assert depot.count(garde) == 20
    print("depot_prive", hashlib.sha256(depot.encode()).hexdigest(), flush=True)
    fac = (ICI / "reservation_ipc.rs").read_text()
    assert fac.count("// DEPOT") == modele.count("// IPC") == 1
    # Construire séparément, sans --test, le module natif non modifié.
    # Un frère de reservation ne doit atteindre ni le sceau ni son alias de test.
    brut = mods.replace(json.dumps(str(cible)), json.dumps(str(DMA / "natif.rs")))
    sonde = modele.replace("// IPC", "pub fn fermeture() { panic!() }").replace("// TYPES", types)
    sonde = sonde.replace("// MODULES", brut + """
    #[allow(unused_imports)]
    use natif::{BorneRetrait, Cycle, DemandeActive, Detention, Issue, Persistance, Phase, Proposition, Publication, RecuPrive};
    #[cfg(garde_lue)]
    fn garde_lue(g: &natif::GardeTgp) {
        let _ = &g.veille;
    }
    #[cfg(veille_fabriquee)]
    fn veille_fabriquee() {
        let _ = port_oem::VeilleTgp::temoin(0, 0, [0; 8]);
    }
    #[cfg(intrus)]
    struct Intrus;
    #[cfg(sans_duree)]
    fn sans_duree<A: Publication<u64>>() {
        fn exige<B: Persistance<u64>>() {}
        exige::<A>();
    }
    #[cfg(double_duree)]
    fn double_duree<A: Persistance<u64>>(objet: Box<Detention<u64,A>>) {
        drop(objet);
        drop(objet);
    }
    #[cfg(alias_duree)]
    fn alias_duree<A: Persistance<u64>>(objet: &mut Detention<u64,A>) {
        let premier = &mut *objet;
        let second = &mut *objet;
        std::hint::black_box((premier,second));
    }
    #[cfg(sans_persistant)]
    fn sans_persistant<A: Persistance<u64> + natif::reservation::ProgrammationAnneaux<u64>>
      (a:A, l:A::Lot, t:A::Temoin) {
        let _ = Detention::<u64,A>::avec_anneaux(71,a,l,t);
    }
    #[cfg(sans_droit_causes)]
    fn sans_droit_causes<'p, A: natif::reservation::ActivitePersistante<'p, u64>>() {
        fn exige<B: port_oem::InterceptionCauses>() {}
        exige::<A>();
    }
    #[cfg(sceau_causes)]
    fn sceau_causes<A: port_oem::SceauCauses>() {}
    #[cfg(sans_identification)]
    fn sans_identification<A: natif::reservation::ProgrammationPersistante<u64>>(a:A, l:A::Lot, t:A::Temoin) {
        let _ = Detention::<u64,A>::avec_identification(71,a,l,t);
    }
    #[cfg(sans_activite)]
    fn sans_activite<A: natif::reservation::FinPersistante<'static,u64>>(a:A,l:A::Lot,t:A::Temoin) {
        let _ = Detention::<u64,A>::avec_activite(71,a,l,t);
    }
    #[cfg(sans_fin)]
    fn sans_fin<A: natif::reservation::ProgrammationPersistante<u64>
                  + natif::reservation::FinProgrammee<'static,u64>>
      (a:A, l:A::Lot, t:A::Temoin) {
        let _ = Detention::<u64,A>::avec_fin(71,a,l,t);
    }
    #[cfg(sans_mac)]
    fn sans_mac<A: Publication<u64>>(c:port_oem::acquits::Cible) {
        let _ = Cycle::<u64,A>::anneaux(c, [(0,32,0);10]);
    }
    #[cfg(sans_retrait)]
    fn sans_retrait<A: natif::reservation::ProgrammationAnneaux<u64>>(c:port_oem::acquits::Cible) {
        let _ = Cycle::<u64,A>::anneaux_et_retrait(c, [(0,32,0);10]);
    }
    #[cfg(double_port)]
    fn double_port<'p,A:natif::reservation::FinProgrammee<'p,u64>>(a:&mut A) {
        if let Some(port)=a.extraire_port() {
            let _=a.ranger_port(port);
            let _=a.ranger_port(port);
        }
    }
    #[cfg(intrus)]
    impl natif::reservation::sceau::Exclusif for Intrus {}
    #[cfg(intrus)]
    impl natif::reservation::Exclusif for Intrus {}
    """)
    (dest / "sceau.rs").write_text(sonde)
    # Sonde enfant limitée au test. Elle tente l'ancienne annulation même
    # en court-circuitant le premier refus du dépôt, hors garde ordonnanceur.
    sonde_annulation = """
    pub(super) fn tenter_annulation() {
        let mut r = with(|s| s.ipc.oem.as_mut().unwrap().recu.take().unwrap());
        assert!(!r.annuler_pour(PIL.number));
        with(|s| assert!(s.ipc.oem.as_mut().unwrap().recu.replace(r).is_none()));
    }
"""
    corps = depot.replace(garde, "#[cfg(test)]")
    modele = modele.replace("// IPC", fac.replace("// DEPOT", corps[:-1] + sonde_annulation + "}"))
    (dest / "banc.rs").write_text(modele.replace("// TYPES", types).replace("// MODULES", mods))


def main(dest):
    dest.mkdir(parents=True, exist_ok=False)
    module(dest)
    # Le même module doit refuser une annulation si sa vue est encore utilisée.
    conflit = dest / "conflit.rs"
    conflit.write_text((dest / "banc.rs").read_text().replace("mod hardware {", """mod hardware {
fn conflit(t: self::physical_dma::Token,
           mut r: self::physical_dma::natif::reservation::Recu) {
    let (_, _, lot) = r.vue(t).unwrap();
    self::physical_dma::natif::reservation::annuler(t, &mut r).unwrap();
    std::hint::black_box(lot);
}
""", 1))
    for cpu, mode in (("aarch64", "arm64"), ("x86_64", "x86_64")):
        rust = [os.environ["RUSTC"], "--edition=2024", "--target", cpu + "-apple-darwin",
                "-Dwarnings", "-Coverflow-checks=yes", "-O"]
        lib = dest / ("libvtd_" + cpu + ".rlib")
        out = dest / cpu
        subprocess.run([*rust, "--crate-name", "novaos_vtd_multi", "--crate-type=rlib",
                        NOVA / "boot/diagnostic-5u/lib.rs", "-o", lib], check=True)
        # Lier le vrai producteur du plan depuis l'assemblage contrôlé.
        deps = dest / ("deps-" + cpu)
        deps.mkdir()
        ext = ["-L", "dependency=" + str(deps)]
        for nom, src in (("ethernet_v1", NOVA / "tests/ethernet_v1/lib.rs"),
                         ("ethernet_pci", NOVA / "user/ethernet-pci/lib.rs"),
                         ("oracle_nic", NOVA / "tests/ethernet_pci/modele.rs")):
            fichier = deps / ("lib" + nom + ".rlib")
            subprocess.run([*rust, "--crate-name", nom, "--crate-type=rlib",
                            *ext, src, "-o", fichier], check=True)
            ext.extend(["--extern", nom + "=" + str(fichier)])
        rust.extend(ext)
        sceau = [*rust, "--crate-type=lib", dest / "sceau.rs", "--extern",
                 "novaos_vtd_multi=" + str(lib), "--emit=metadata", "--error-format=json",
                 "-o", dest / "sceau.rmeta"]
        subprocess.run(sceau, check=True)
        intrus = subprocess.run([*sceau, "--cfg", "intrus"], stderr=subprocess.PIPE, text=True)
        diagnostics = [json.loads(l) for l in intrus.stderr.splitlines()]
        erreurs = sorted(e["code"]["code"] for e in diagnostics if e.get("code") and e["level"] == "error")
        if intrus.returncode == 0 or erreurs != ["E0405", "E0603"]:
            raise RuntimeError(intrus.stderr)
        simple = subprocess.run([*sceau, "--cfg", "sans_mac"], stderr=subprocess.PIPE, text=True)
        erreurs = [json.loads(l) for l in simple.stderr.splitlines()]
        codes = [e["code"]["code"] for e in erreurs if e.get("code") and e["level"] == "error"]
        if simple.returncode == 0 or codes != ["E0599"] or "ProgrammationAnneaux" not in simple.stderr:
            raise RuntimeError(simple.stderr)
        for cfg, code, cause in (("garde_lue","E0616","veille"),
                                 ("veille_fabriquee","E0599","temoin"),
                                 ("sans_retrait","E0599","FinProgrammee"),
                                 ("double_port","E0382","port"),
                                 ("sans_fin","E0277","FinPersistante"),
                                 ("sans_activite","E0277","ActivitePersistante"),
                                 ("sans_persistant","E0599","ProgrammationPersistante"),
                                 ("sans_identification","E0599","IdentificationPhy"),
                                 ("sans_droit_causes","E0277","InterceptionCauses"),
                                 ("sceau_causes","E0405","SceauCauses"),
                                 ("sans_duree","E0277","Persistance"),
                                 ("double_duree","E0382","objet"),
                                 ("alias_duree","E0499","objet")):
            sonde = subprocess.run([*sceau,"--cfg",cfg], stderr=subprocess.PIPE, text=True)
            traces = [json.loads(l) for l in sonde.stderr.splitlines()]
            codes = [e["code"]["code"] for e in traces if e.get("code") and e["level"]=="error"]
            if sonde.returncode == 0 or codes != [code] or cause not in sonde.stderr:
                raise RuntimeError(sonde.stderr)
            print(cpu, cfg, code, flush=True)
        print(cpu, "publication seule E0599", flush=True)
        print(cpu, "sceau E0405 E0603", flush=True)
        subprocess.run([*rust, "--test", dest / "banc.rs", "--extern",
                        "novaos_vtd_multi=" + str(lib), "-o", out], check=True)
        refus = subprocess.run([*rust, "--test", conflit, "--extern",
                                "novaos_vtd_multi=" + str(lib), "--emit=metadata",
                                "--error-format=json", "-o", dest / "refus.rmeta"],
                               stderr=subprocess.PIPE, text=True)
        erreurs = [json.loads(ligne) for ligne in refus.stderr.splitlines()]
        codes = [e["code"]["code"] for e in erreurs if e.get("code") and e["level"] == "error"]
        if refus.returncode == 0 or codes != ["E0502"]:
            raise RuntimeError(refus.stderr)
        print(cpu, "E0502", flush=True)
        subprocess.run(["lipo", "-verify_arch", mode, out], check=True)
        print(cpu, hashlib.sha256(out.read_bytes()).hexdigest(), flush=True)
        subprocess.run(["/usr/bin/arch", "-" + mode, out, "--test-threads=1", "--nocapture"], check=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
