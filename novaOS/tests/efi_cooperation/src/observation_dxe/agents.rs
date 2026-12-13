// SPDX-License-Identifier: MIT
//! AGT001, observateur Q35 après les quatre listes PCI. Comme les contrôles
//! d'identifier dans main.rs et retrait.rs, vérifier les handles déclarés et
//! l'étendue de l'image. Ici le PE n'a chargé aucun pilote. Il n'est donc
//! pas le parent présumé et le handle du binding peut différer de l'image.
//! Les requêtes HandleProtocol suivantes portent seulement sur Driver
//! Binding et Loaded Image. Elles peuvent modifier leurs propres compteurs.
use super::{utilisateurs::Suivi, *};
use crate::liaison::{
    agents::{Agent, Agents, MAX_AGENTS},
    ouvertures::Ouverts,
};
use core::mem::offset_of;
use r_efi::protocols::{driver_binding as db, loaded_image as li};

// Ne pas former de pointeur de fonction Rust à partir d'une méthode non
// vérifiée. Aucune des trois méthodes ne sera appelée.
#[repr(C)]
#[derive(Clone, Copy)]
struct Binding {
    methodes: [usize; 3],
    version: u32,
    image: Handle,
    binding: Handle,
}
const _: () = {
    assert!(size_of::<Binding>() == size_of::<db::Protocol>());
    assert!(offset_of!(db::Protocol, supported) == 0);
    assert!(offset_of!(db::Protocol, start) == size_of::<usize>());
    assert!(offset_of!(db::Protocol, stop) == 2 * size_of::<usize>());
    assert!(offset_of!(Binding, version) == offset_of!(db::Protocol, version));
    assert!(offset_of!(Binding, image) == offset_of!(db::Protocol, image_handle));
    assert!(offset_of!(Binding, binding) == offset_of!(db::Protocol, driver_binding_handle));
};

unsafe fn relation(
    suivi: &mut Suivi,
    agent: u32,
    mut consulter: impl FnMut(Handle, Guid) -> (Status, *mut c_void),
    tampon: &mut [u64],
    lire_carte: impl Fn(&mut [u64]) -> R<Carte<'_>>,
) -> R<Agent> {
    let h = suivi.handle(agent)?;
    let (statut, ptr) = consulter(h, db::PROTOCOL_GUID);
    let mut a = Agent {
        agent,
        etape: 1,
        statut: statut.as_usize() as u64,
        statut_image: INCONNU,
        ..Agent::default()
    };
    let (image, methodes) = if statut == Status::UNSUPPORTED {
        // Un handle d'image peut être utilisé sans installer Driver Binding.
        // Ne pas généraliser cette lecture à une autre erreur du service.
        a.direct = 1;
        (h, None)
    } else {
        if statut != Status::SUCCESS || ptr.is_null() {
            return Ok(a);
        }
        a.etape = 2;
        let Ok(b) = lire_carte(tampon).and_then(|m| m.lire(ptr.cast::<Binding>(), 2)) else {
            return Ok(a);
        };
        a.binding = suivi.etiquette(b.binding)?;
        a.image = suivi.etiquette(b.image)?;
        a.version = b.version;
        a.etape = 3;
        if b.binding != h || b.image.is_null() {
            return Ok(a);
        }
        (b.image, Some(b.methodes))
    };

    let (statut, p) = consulter(image, li::PROTOCOL_GUID);
    a.statut_image = statut.as_usize() as u64;
    a.etape = 4;
    if statut != Status::SUCCESS || p.is_null() {
        return Ok(a);
    }
    if a.direct == 1 {
        a.image = agent;
    }
    a.etape = 5;
    let Ok(m) = lire_carte(tampon) else {
        return Ok(a);
    };
    if !m.couvre(p.addr(), size_of::<li::Protocol>(), false) {
        return Ok(a);
    }
    // Ne projeter que les champs de métadonnées après contrôle du
    // protocole. Aucune lecture des octets de l'image ou d'Unload.
    let p = p.cast::<li::Protocol>();
    let revision = (&raw const (*p).revision).read_unaligned();
    let debut = (&raw const (*p).image_base).read_unaligned().addr();
    a.parent = suivi.etiquette((&raw const (*p).parent_handle).read_unaligned())?;
    a.octets = (&raw const (*p).image_size).read_unaligned();
    a.etape = 6;
    if revision != li::REVISION || debut == 0 || a.octets == 0 {
        return Ok(a);
    }
    let Some(fin) = usize::try_from(a.octets)
        .ok()
        .and_then(|n| debut.checked_add(n))
    else {
        return Ok(a);
    };
    if let Some(methodes) = methodes {
        for (i, adr) in methodes.into_iter().enumerate() {
            if (debut..fin).contains(&adr) && m.couvre(adr, 1, true) {
                a.code |= 1 << i;
            }
        }
        if a.code != 7 {
            a.etape = 7;
            return Ok(a);
        }
    }
    a.etape = 100;
    Ok(a)
}

// Valider le budget de toutes les cibles avant la première consultation.
// Au-delà de la capacité du format, le relevé DXE et les quatre listes
// restent observables sans publier un sous-ensemble des relations.
fn inventorier(
    suivi: &mut Suivi,
    ouverts: &Ouverts,
    mut lire: impl FnMut(&mut Suivi, u32) -> R<Agent>,
) -> R<Agents> {
    exiger((ouverts.etape, ouverts.statut) == (100, 0), 6)?;
    let n = ouverts
        .nombres
        .iter()
        .try_fold(0usize, |n, &k| n.checked_add(k as usize))
        .ok_or((5, INCONNU))?;
    let lignes = ouverts.lignes.get(..n).ok_or((5, INCONNU))?;
    let mut cibles = [0; MAX_AGENTS];
    let mut nombre = 0;
    for id in lignes.iter().map(|l| l.agent).chain(ouverts.images) {
        if id != 0 && !cibles[..nombre].contains(&id) {
            suivi.handle(id)?;
            *cibles.get_mut(nombre).ok_or((5, INCONNU))? = id;
            nombre += 1;
        }
    }
    let mut resultat = Agents::default();
    for (a, &id) in resultat.lignes.iter_mut().zip(&cibles[..nombre]) {
        *a = lire(suivi, id)?;
    }
    resultat.nombre = nombre as u32;
    resultat.etape = 100;
    Ok(resultat)
}

pub(super) unsafe fn relever(
    st: &SystemTable,
    tampon: &mut [u64],
    suivi: &mut Suivi,
    ouverts: &Ouverts,
) -> Agents {
    inventorier(suivi, ouverts, |s, id| {
        // Un relevé complet implique que le préalable DXE a contrôlé
        // BootServices, conservé par le PE pour toute cette période.
        let bs = &*st.boot_services;
        relation(
            s,
            id,
            |h, mut guid| {
                let mut p = null_mut();
                let statut = (bs.handle_protocol)(h, &mut guid, &mut p);
                (statut, p)
            },
            tampon,
            |t| carte(bs, t, 5),
        )
    })
    .unwrap_or_else(|(etape, statut)| Agents {
        etape,
        statut,
        ..Agents::default()
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use core::ptr::without_provenance_mut as h;

    fn ancre() -> Suivi {
        let mut s = Suivi::nouveau(h(1));
        assert_eq!(s.etiquette(h(4)), Ok(4));
        s
    }

    #[repr(C, align(4096))]
    struct Donnees {
        db: Binding,
        li: li::Protocol,
    }

    fn donnees() -> Donnees {
        Donnees {
            db: Binding {
                binding: h(4),
                image: h(5),
                version: 0x42,
                methodes: [0x4000, 0x4050, 0x4fff],
            },
            li: li::Protocol {
                revision: li::REVISION,
                parent_handle: h(6),
                system_table: null_mut(),
                device_handle: null_mut(),
                file_path: null_mut(),
                reserved: null_mut(),
                load_options_size: 0,
                load_options: null_mut(),
                image_base: h(0x4000),
                image_size: 4096,
                image_code_type: efi::BOOT_SERVICES_CODE,
                image_data_type: efi::BOOT_SERVICES_DATA,
                unload: None,
            },
        }
    }

    fn sonder(d: &mut Donnees, b: Status, l: Status, defaut: u32) -> Agent {
        sonder_avec(&mut ancre(), d, b, l, defaut)
    }

    fn sonder_avec(s: &mut Suivi, d: &mut Donnees, b: Status, l: Status, defaut: u32) -> Agent {
        let page = page_test((&raw const *d).addr(), efi::BOOT_SERVICES_DATA, 0);
        let mut appels = 0;
        let mut lire = |agent: Handle, g: Guid| {
            appels += 1;
            if appels == 1 {
                assert!(g == db::PROTOCOL_GUID && agent == h(4));
                return (
                    b,
                    if defaut == 1 {
                        null_mut()
                    } else {
                        (&raw mut d.db).cast()
                    },
                );
            }
            assert!(appels == 2 && g == li::PROTOCOL_GUID);
            assert_eq!(
                agent,
                if b == Status::UNSUPPORTED {
                    h(4)
                } else {
                    d.db.image
                }
            );
            (
                l,
                if defaut == 4 {
                    null_mut()
                } else {
                    (&raw mut d.li).cast()
                },
            )
        };
        let code = page_test(
            0x4000,
            efi::BOOT_SERVICES_CODE,
            if defaut == 7 { efi::MEMORY_XP } else { 0 },
        );
        let mut tampon = [0u64; 12];
        let cartes = core::cell::Cell::new(0);
        let a = unsafe {
            relation(s, 4, &mut lire, &mut tampon, |m| {
                cartes.set(cartes.get() + 1);
                let lecture_image = b == Status::UNSUPPORTED || cartes.get() == 2;
                if (!lecture_image && defaut == 2) || (lecture_image && defaut == 5) {
                    return Err((5, INCONNU));
                }
                let brute = slice::from_raw_parts_mut(
                    m.as_mut_ptr().cast::<u8>(),
                    core::mem::size_of_val(m),
                );
                brute[..48].copy_from_slice(&page);
                brute[48..].copy_from_slice(&code);
                Ok(Carte { brute, pas: 48 })
            })
            .unwrap()
        };
        assert_eq!(appels, if a.etape <= 3 { 1 } else { 2 });
        a
    }

    fn observer(d: &mut Donnees) -> Agent {
        sonder(d, Status::SUCCESS, Status::SUCCESS, 0)
    }

    #[test]
    fn le_binding_peut_etre_distinct_de_son_image() {
        let mut d = donnees();
        assert_eq!(
            observer(&mut d),
            Agent {
                agent: 4,
                binding: 4,
                image: 5,
                parent: 6,
                version: 0x42,
                etape: 100,
                code: 7,
                octets: 4096,
                ..Agent::default()
            }
        );
        d.db.image = h(4);
        d.li.parent_handle = null_mut();
        let a = observer(&mut d);
        assert_eq!(
            (a.etape, a.image, a.binding, a.parent, a.direct),
            (100, 4, 4, 0, 0)
        );
    }

    #[test]
    fn le_rapprochement_reutilise_les_etiquettes_gcd_du_meme_releve() {
        let mut s = ancre();
        // L'image est déjà signalée par le GCD et le parent par le pont.
        let parent = s.etiquette(h(6)).unwrap();
        let image_gcd = s.etiquette(h(5)).unwrap();
        let a = sonder_avec(&mut s, &mut donnees(), Status::SUCCESS, Status::SUCCESS, 0);
        assert_eq!((a.etape, a.image, a.parent), (100, image_gcd, parent));
        let autre = s.etiquette(h(55)).unwrap();
        let mut d = donnees();
        d.db.image = h(55);
        let b = sonder_avec(&mut s, &mut d, Status::SUCCESS, Status::SUCCESS, 0);
        assert_eq!(b.image, autre);
        assert_ne!(b.image, image_gcd);
    }

    #[test]
    fn image_directe_uniquement_sur_absence_du_binding() {
        let mut d = donnees();
        let absent = Status::UNSUPPORTED;
        let a = sonder(&mut d, absent, Status::SUCCESS, 0);
        assert_eq!(
            a,
            Agent {
                agent: 4,
                image: 4,
                parent: 5,
                direct: 1,
                etape: 100,
                octets: 4096,
                statut: absent.as_usize() as u64,
                ..Agent::default()
            }
        );
        let a = sonder(&mut d, absent, absent, 0);
        assert_eq!(
            (a.etape, a.direct, a.image, a.statut_image),
            (4, 1, 0, absent.as_usize() as u64)
        );
        for etape in [4, 5] {
            let a = sonder(&mut d, absent, Status::SUCCESS, etape);
            assert_eq!(
                (a.etape, a.direct, a.image, a.statut_image),
                (etape, 1, if etape == 4 { 0 } else { 4 }, 0)
            );
        }
        let a = sonder(&mut d, Status::INVALID_PARAMETER, Status::SUCCESS, 0);
        assert_eq!(
            (a.etape, a.direct, a.image, a.statut_image),
            (1, 0, 0, INCONNU)
        );
        for etape in [1, 2, 4, 5] {
            let a = sonder(&mut d, Status::SUCCESS, Status::SUCCESS, etape);
            assert_eq!((a.etape, a.octets, a.parent, a.code), (etape, 0, 0, 0));
            assert_eq!(a.statut_image, if etape < 4 { INCONNU } else { 0 });
        }
    }

    #[test]
    fn refus_du_binding_etranger_et_de_l_image_sans_etendue_valide() {
        let mut d = donnees();
        d.db.binding = h(77);
        let a = observer(&mut d);
        assert_eq!(
            (a.etape, a.binding, a.image, a.statut_image),
            (3, 5, 6, INCONNU)
        );
        d.db.binding = h(4);
        d.db.image = null_mut();
        assert_eq!(observer(&mut d).etape, 3);
        for (adresse, taille, revision) in [
            (0, 4096, li::REVISION),
            (0x4000, 0, li::REVISION),
            (usize::MAX, 1, li::REVISION),
            (0x4000, 4096, 0),
        ] {
            let mut d = donnees();
            d.li.image_base = h(adresse);
            d.li.image_size = taille;
            d.li.revision = revision;
            let a = observer(&mut d);
            assert_eq!((a.etape, a.octets, a.parent, a.code), (6, taille, 6, 0));
        }
    }

    #[test]
    fn chaque_methode_exige_une_adresse_dans_l_image_et_une_page_de_code() {
        for i in 0..3 {
            for adr in [0x3fff, 0x5000] {
                let mut d = donnees();
                d.db.methodes[i] = adr;
                let a = observer(&mut d);
                assert_eq!((a.etape, a.code), (7, 7 ^ (1 << i)));
            }
        }
        let a = sonder(&mut donnees(), Status::SUCCESS, Status::SUCCESS, 7);
        assert_eq!((a.etape, a.code), (7, 0));
    }

    #[test]
    fn agents_distincts_puis_images_gcd_sans_inclure_les_controleurs() {
        let mut s = ancre();
        for i in 5..=9 {
            s.etiquette(h(i)).unwrap();
        }
        let mut o = Ouverts {
            etape: 100,
            nombres: [2, 1, 1, 2],
            images: [5, 6, 0, 6],
            appareils: [9, 0, 0, 0],
            ..Default::default()
        };
        for (l, agent) in o.lignes.iter_mut().zip([8, 4, 0, 8, 7, 4]) {
            l.agent = agent;
            l.controleur = 9;
        }
        let mut vus = Vec::new();
        let a = inventorier(&mut s, &o, |_, id| {
            vus.push(id);
            Ok(Agent {
                agent: id,
                ..Agent::default()
            })
        })
        .unwrap();
        assert_eq!((a.etape, a.nombre), (100, 5));
        assert_eq!(vus, [8, 4, 7, 5, 6]);
        assert!(a.lignes[5..].iter().all(|l| *l == Agent::default()));
        let vide = Ouverts {
            etape: 100,
            ..Default::default()
        };
        let a = inventorier(&mut s, &vide, |_, _| unreachable!()).unwrap();
        assert_eq!((a.etape, a.nombre), (100, 0));
    }

    #[test]
    fn rejet_avant_interrogation_si_capacite_ou_identite_inconnue() {
        let mut s = ancre();
        let mut o = Ouverts::default();
        assert_eq!(
            inventorier(&mut s, &o, |_, _| unreachable!()),
            Err((6, INCONNU))
        );
        o.etape = 100;
        o.images[0] = 5;
        assert_eq!(
            inventorier(&mut s, &o, |_, _| unreachable!()),
            Err((7, INCONNU))
        );
        o.images[0] = 0;
        for i in 0..MAX_AGENTS {
            o.lignes[i].agent = s.etiquette(h(i + 4)).unwrap();
        }
        o.nombres[0] = MAX_AGENTS as u32;
        assert_eq!(
            inventorier(&mut s, &o, |_, _| Ok(Agent::default()))
                .unwrap()
                .nombre,
            32
        );
        o.images[0] = s.etiquette(h(100)).unwrap();
        assert_eq!(
            inventorier(&mut s, &o, |_, _| unreachable!()),
            Err((5, INCONNU))
        );
    }
}
