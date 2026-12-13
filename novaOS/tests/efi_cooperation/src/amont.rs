// SPDX-License-Identifier: MIT
//! Application EFI de laboratoire Q35 mono-BSP, avant Limine. Seules les
//! pages d'observation sont allouées ici. Aucun lot aval ni titre matériel.
#![cfg_attr(not(test), no_std)]
#![cfg_attr(not(test), no_main)]

#[cfg(any(
    not(feature = "amont-efi-ram"),
    feature = "garde",
    feature = "bus",
    feature = "vtd",
    all(not(test), not(all(target_arch = "x86_64", target_os = "uefi")))
))]
compile_error!("amont EFI réservé au profil privé Q35 sans bail de stockage ni EDU");

mod amont_carte;
mod amont_enfant;
#[cfg(not(test))]
#[allow(dead_code)]
mod commun;
#[allow(dead_code)]
#[path = "../liaison.rs"]
mod liaison;
mod observation_dxe;

// Vérifier aussi la fin de fichier. Une première lecture de 32 octets
// n'établit pas à elle seule la longueur de l'entrée du banc.
fn exacte(mut lire: impl FnMut(&mut [u8]) -> Option<usize>) -> Option<[u8; 32]> {
    let mut entree = [0; 32];
    (lire(&mut entree)? == entree.len() && lire(&mut [0])? == 0).then_some(entree)
}

// Résident pendant la sortie des services EFI. Les tests utilisent deux
// tableaux locaux à la place des deux pages NVS, avec le même rappel logique.
type Page = [u8; liaison::TAILLE];
struct Envoi {
    piece: Page,
    temoin: Page,
    perte: bool,
}
impl Envoi {
    const fn vide() -> Self {
        Self {
            piece: [0; liaison::TAILLE],
            temoin: [0; liaison::TAILLE],
            perte: false,
        }
    }

    fn preparer(
        &mut self,
        demande: &liaison::Demande,
        lectures: &[amont_carte::Observation; 2],
        enfant: Option<&liaison::EnfantEfi>,
    ) {
        let [piece, temoin] = lectures;
        liaison::emettre_projete(&mut self.piece, demande, &piece.carte, piece.plages, enfant);
        liaison::temoin_projete(
            &mut self.temoin,
            demande,
            &temoin.carte,
            temoin.plages,
            enfant,
        );
    }

    // Les deux pointeurs sont ceux des pages réservées par ce PE, valables et
    // disjointes pendant toute la durée du rappel. Aucune adresse de la pièce
    // n'est déréférencée. Les lectures volatiles constatent l'état aux bornes.
    unsafe fn intact(&self, premiere: *const Page, seconde: *const Page) -> bool {
        [(premiere, &self.piece), (seconde, &self.temoin)]
            .into_iter()
            .all(|(p, attendu)| {
                attendu
                    .iter()
                    .enumerate()
                    .all(|(i, &v)| p.cast::<u8>().add(i).read_volatile() == v)
            })
    }

    unsafe fn copier(nvs: *mut Page, source: &Page) {
        for (i, &v) in source.iter().enumerate() {
            nvs.cast::<u8>().add(i).write_volatile(v);
        }
    }

    unsafe fn deposer(&self, premiere: *mut Page, seconde: *mut Page) -> bool {
        Self::copier(premiere, &self.piece);
        Self::copier(seconde, &self.temoin);
        self.intact(premiere, seconde)
    }

    unsafe fn signaler(&mut self, premiere: *const Page, seconde: *mut Page) {
        if !self.perte && self.intact(premiere, seconde) {
            liaison::signaler(&mut self.temoin);
        } else {
            // Le premier écart interdit définitivement la marque valide.
            self.perte = true;
            self.temoin.fill(0);
        }
        Self::copier(seconde, &self.temoin);
    }
}

#[cfg(not(test))]
mod relais {
    use super::{
        Envoi, Page,
        amont_carte::{BUDGET, Observation, observer, tracer},
        amont_enfant,
        commun::{Trace, fin, labo},
        exacte,
        liaison::{BASE, Demande, TAILLE},
    };
    use core::{ffi::c_void, fmt::Write, ptr::null_mut};
    use r_efi::{
        efi::*,
        protocols::{device_path, device_path_utilities, file, loaded_image, simple_file_system},
    };

    const _: () = assert!(BASE == 0x06100000 && TAILLE == 4096);

    fn ok(s: Status) -> Option<()> {
        (s == Status::SUCCESS).then_some(())
    }

    unsafe fn protocole(bs: &BootServices, h: Handle, mut id: Guid) -> Option<*mut c_void> {
        let mut p = null_mut();
        if h.is_null() {
            return None;
        }
        ok((bs.handle_protocol)(h, &mut id, &mut p))?;
        (!p.is_null()).then_some(p)
    }

    unsafe fn demande(bs: &BootServices, disque: Handle) -> Option<Demande> {
        let fs = protocole(bs, disque, simple_file_system::PROTOCOL_GUID)?
            .cast::<simple_file_system::Protocol>();
        let mut racine = null_mut();
        ok(((*fs).open_volume)(fs, &mut racine))?;
        if racine.is_null() {
            return None;
        }
        let mut nom = (*b"\\AMONT.BIN\0").map(u16::from);
        let mut entree = null_mut();
        let ouvert = ((*racine).open)(racine, &mut entree, nom.as_mut_ptr(), file::MODE_READ, 0);
        let fermeture = ((*racine).close)(racine);
        ok(ouvert)?;
        if entree.is_null() {
            return None;
        }
        let recu = exacte(|b| {
            let mut n = b.len();
            ok(((*entree).read)(entree, &mut n, b.as_mut_ptr().cast()))?;
            Some(n)
        });
        ok(((*entree).close)(entree))?;
        ok(fermeture)?;
        Demande::lire(&recu?)
    }

    // Même chemin fixe et même LoadImage que retrait.rs, adaptés de
    // boot/relais-bootid. Séparer le chargement du transfert de contrôle
    // pour relever les deux cartes après les allocations du chargement.
    #[repr(C)]
    struct Fichier {
        chemin: device_path::Protocol,
        nom: [u16; 12],
    }

    unsafe fn limine(bs: &BootServices, parent: Handle, disque: Handle) -> Option<Handle> {
        let base = protocole(bs, disque, device_path::PROTOCOL_GUID)?;
        let mut p = null_mut();
        let mut id = device_path_utilities::PROTOCOL_GUID;
        ok((bs.locate_protocol)(&mut id, null_mut(), &mut p))?;
        if p.is_null() {
            return None;
        }
        let fichier = Fichier {
            chemin: device_path::Protocol {
                r#type: device_path::TYPE_MEDIA,
                sub_type: device_path::Media::SUBTYPE_FILE_PATH,
                length: (core::mem::size_of::<Fichier>() as u16).to_le_bytes(),
            },
            nom: (*b"\\LIMINE.EFI\0").map(u16::from),
        };
        let chemin = ((*p.cast::<device_path_utilities::Protocol>()).append_device_node)(
            base.cast(),
            &fichier.chemin,
        );
        if chemin.is_null() {
            return None;
        }
        let mut h = null_mut();
        let chargement = (bs.load_image)(false.into(), parent, chemin, null_mut(), 0, &mut h);
        let liberation = (bs.free_pool)(chemin.cast());
        if chargement != Status::SUCCESS || liberation != Status::SUCCESS {
            if !h.is_null() {
                (bs.unload_image)(h);
            }
            return None;
        }
        (!h.is_null()).then_some(h)
    }

    // Unique application de test, deux appels séquentiels, aucun pointeur
    // sur le tampon renvoyé. Effacer aussi les octets réservés entre appels.
    static mut TAMPON: [u64; BUDGET / 8] = [0; BUDGET / 8];

    unsafe fn carte(bs: &BootServices) -> Option<Observation> {
        let mut taille = BUDGET;
        let (mut cle, mut pas, mut version) = (0, 0, 0);
        let p = (&raw mut TAMPON).cast::<u8>();
        p.write_bytes(0, BUDGET);
        ok((bs.get_memory_map)(
            &mut taille,
            p.cast(),
            &mut cle,
            &mut pas,
            &mut version,
        ))?;
        if taille > BUDGET {
            return None;
        }
        let brute = core::slice::from_raw_parts(p, taille);
        observer(brute, cle, pas, version)
    }

    static mut ENVOI: Envoi = Envoi::vide();
    const PREMIERE: *mut Page = BASE as *mut Page;
    const SECONDE: *mut Page = (BASE + TAILLE as u64) as *mut Page;

    // Un BSP, rappel à TPL_NOTIFY après transfert de contrôle à Limine.
    // Ni appel EFI, ni supposition sur la clé que Limine aura utilisée.
    unsafe extern "efiapi" fn sortie(_: Event, _: *mut c_void) {
        (&mut *(&raw mut ENVOI)).signaler(PREMIERE, SECONDE);
    }

    unsafe fn preparer(image: Handle, st: &SystemTable) -> Option<Handle> {
        let bs = &*st.boot_services;
        let charge =
            protocole(bs, image, loaded_image::PROTOCOL_GUID)?.cast::<loaded_image::Protocol>();
        let disque = (*charge).device_handle;
        let d = demande(bs, disque)?;
        let famille = match d.famille {
            1 => "tgp",
            2 => "alx",
            _ => return None,
        };
        let mut adresse = BASE;
        ok((bs.allocate_pages)(
            ALLOCATE_ADDRESS,
            ACPI_MEMORY_NVS,
            2,
            &mut adresse,
        ))?;
        if adresse != BASE {
            return None;
        }
        let chargeur = limine(bs, image, disque)?;
        let mut ev = null_mut();
        ok((bs.create_event)(
            EVT_SIGNAL_EXIT_BOOT_SERVICES,
            TPL_NOTIFY,
            Some(sortie),
            null_mut(),
            &mut ev,
        ))?;
        if ev.is_null() {
            return None;
        }

        // Les protocoles EFI et leurs éventuels tampons temporaires restent
        // dans observer. Réutiliser TAMPON avant les deux relevés de carte.
        let mut usages = None;
        let mut agents = None;
        let observation = if d.dxe {
            let v = if d.agents {
                let (v, o, a) =
                    super::observation_dxe::observer_agents(st, image, &mut *(&raw mut TAMPON));
                usages = Some(o);
                agents = Some(a);
                v
            } else if d.ouvertures {
                let (v, o) = super::observation_dxe::observer_ouverts(
                    st,
                    disque,
                    image,
                    &mut *(&raw mut TAMPON),
                );
                usages = Some(o);
                v
            } else {
                super::observation_dxe::observer(st, disque, &mut *(&raw mut TAMPON))
            };
            v.tracer("efi", d.generation, |ligne| {
                let _ = writeln!(Trace, "{ligne}");
            });
            if let Some(o) = &usages {
                o.tracer("efi", d.generation, |ligne| {
                    let _ = writeln!(Trace, "{ligne}");
                });
            }
            if let Some(a) = &agents {
                a.tracer("efi", d.generation, |ligne| {
                    let _ = writeln!(Trace, "{ligne}");
                });
            }
            Some(v)
        } else {
            None
        };
        let lectures = [carte(bs)?, carte(bs)?];
        // Aucun repli sur la première carte si la seconde manque ou diffère.
        // Le destinataire exige lui-même leur concordance.
        let envoi = &mut *(&raw mut ENVOI);
        let enfant = amont_enfant::designer(&d);
        envoi.preparer(&d, &lectures, enfant.as_ref());
        if let Some(o) = observation {
            if !o.joindre(&mut envoi.piece, &d) {
                return None;
            }
        }
        if let Some(o) = usages {
            if !o.joindre(&mut envoi.piece, &d) {
                return None;
            }
        }
        if let Some(a) = agents {
            if !a.joindre(&mut envoi.piece, &d) {
                return None;
            }
        }
        if !envoi.deposer(PREMIERE, SECONDE) {
            return None;
        }
        tracer(&mut Trace, &lectures).ok()?;
        amont_enfant::tracer(&mut Trace, &d, enfant.as_ref()).ok()?;
        writeln!(
            Trace,
            "AMONT efi famille={famille} variante={} generation={} etape=avant-relais",
            d.variante, d.generation
        )
        .ok()?;
        Some(chargeur)
    }

    #[no_mangle]
    pub unsafe extern "efiapi" fn efi_main(image: Handle, st: *mut SystemTable) -> Status {
        if !labo() || st.is_null() || (*st).boot_services.is_null() {
            return Status::UNSUPPORTED;
        }
        let Some(chargeur) = preparer(image, &*st) else {
            let _ = writeln!(Trace, "AMONT efi refus");
            fin(31)
        };
        ((*(*st).boot_services).start_image)(chargeur, null_mut(), null_mut());
        // Un retour du chargeur ne constitue jamais une sortie réussie.
        let _ = writeln!(Trace, "AMONT efi retour-limine");
        fin(31)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn fichier_strictement_borne() {
        let x = [0x5a; 32];
        let mut source = x.as_slice();
        assert_eq!(
            exacte(|b| std::io::Read::read(&mut source, b).ok()),
            Some(x)
        );
        for n in [0, 1, 31, 33, 4096] {
            let source = vec![0x5a; n];
            let mut vues = source.as_slice();
            assert!(exacte(|b| std::io::Read::read(&mut vues, b).ok()).is_none());
        }
        assert!(exacte(|_| None).is_none());
        assert!(exacte(|b| if b.len() == 32 { Some(32) } else { None }).is_none());
    }

    const ATTRIBUTS: u64 = 0x1_0000_000f;

    fn pages(
        attributs_tardifs: u64,
        famille: u8,
        variante: u8,
    ) -> (liaison::Demande, Envoi, Page, Page) {
        use amont_carte::{observer, segment};
        use liaison::BASE;
        use r_efi::efi::ACPI_MEMORY_NVS;
        let mut entree = [0; 32];
        entree[..16].fill(17);
        entree[16] = 1;
        entree[24] = famille;
        entree[25] = variante;
        let d = liaison::Demande::lire(&entree).unwrap();
        let mut tampon = [
            segment(BASE + 4096, 3, ACPI_MEMORY_NVS, ATTRIBUTS),
            segment(BASE - 4096, 2, ACPI_MEMORY_NVS, 8),
        ];
        let a = observer(tampon.as_flattened(), 42, 48, 1).unwrap();
        tampon[0] = segment(BASE + 4096, 3, ACPI_MEMORY_NVS, attributs_tardifs);
        let b = observer(tampon.as_flattened(), 42, 48, 1).unwrap();
        let mut envoi = Envoi::vide();
        envoi.preparer(&d, &[a, b], amont_enfant::designer(&d).as_ref());
        let mut p = [0; liaison::TAILLE];
        let mut t = [0; liaison::TAILLE];
        assert!(unsafe { envoi.deposer(&mut p, &mut t) });
        (d, envoi, p, t)
    }

    #[test]
    fn le_relais_preserve_aussi_les_defauts_a_confronter_au_gestionnaire() {
        for famille in [1, 2] {
            for variante in [0].into_iter().chain(16..=38) {
                let (d, mut envoi, p, mut t) = pages(ATTRIBUTS, famille, variante);
                unsafe { envoi.signaler(&p, &mut t) };
                let import = liaison::verifier(&d, &p, &t);
                let motif = match variante {
                    16 => "absent-enfant",
                    23 => "trou",
                    24 => "recouvrement",
                    25 => "demarrage",
                    26 => "generation-enfant",
                    38 => "usage-enfant",
                    _ => {
                        // La concordance des deux pages ne valide ni le
                        // détenteur, ni les ressources, ni la provenance.
                        assert_eq!(
                            import.unwrap().enfant(),
                            &amont_enfant::designer(&d).unwrap()
                        );
                        continue;
                    }
                };
                assert_eq!(import.err(), Some(motif));
            }
        }
    }

    #[test]
    fn le_signal_est_necessaire_et_unique() {
        let (d, mut envoi, p, mut t) = pages(ATTRIBUTS, 2, 0);
        assert_eq!(liaison::verifier(&d, &p, &t).err(), Some("signal"));
        unsafe { envoi.signaler(&p, &mut t) };
        let recu = liaison::verifier(&d, &p, &t).unwrap();
        assert!(recu.correspond(&d));
        let [piece, temoin] = recu.plages();
        assert_eq!(
            (piece.debut, piece.octets, piece.attributs),
            (liaison::BASE - 4096, 8192, 8)
        );
        assert_eq!(
            (temoin.debut, temoin.octets, temoin.attributs),
            (liaison::BASE + 4096, 12288, ATTRIBUTS)
        );
        unsafe { envoi.signaler(&p, &mut t) };
        assert_eq!(liaison::verifier(&d, &p, &t).err(), Some("signal"));
        assert_eq!(p, envoi.piece);
    }

    #[test]
    fn ne_pas_dupliquer_une_lecture_si_l_autre_differe() {
        let (d, mut envoi, p, mut t) = pages(15, 2, 0);
        unsafe { envoi.signaler(&p, &mut t) };
        assert_eq!(liaison::verifier(&d, &p, &t).err(), Some("carte"));
    }

    #[test]
    fn une_alteration_constatee_ne_se_repare_pas() {
        for piece in [true, false] {
            let (d, mut envoi, mut p, mut t) = pages(ATTRIBUTS, 2, 0);
            let original = (p, t);
            if piece {
                p[0] ^= 1
            } else {
                t[liaison::TAILLE - 1] ^= 1
            }
            unsafe { envoi.signaler(&p, &mut t) };
            assert!(envoi.perte);
            assert!(liaison::verifier(&d, &p, &t).is_err());
            (p, t) = original;
            unsafe { envoi.signaler(&p, &mut t) };
            assert!(liaison::verifier(&d, &p, &t).is_err());
            assert_eq!(p, envoi.piece);
        }
    }
}
