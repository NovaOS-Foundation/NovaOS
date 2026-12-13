// SPDX-License-Identifier: MIT
//! EFI_BOOT_SERVICES.OpenProtocolInformation sur les deux protocoles déjà
//! consultés. Deux instantanés ne prouvent ni exclusivité ni continuité.
//! HandleProtocol peut incrémenter BY_HANDLE_PROTOCOL au nom du cœur DXE.
//! Conserver la ligne brute sans en faire l'identité de l'appelant.
use super::*;
use crate::liaison::ouvertures::{Ligne, Ouverts, MAX};
use r_efi::{efi::OpenProtocolInformationEntry as Entree, protocols::pci_io};

// Borne du transport privé. Deux handles par ligne et deux par segment
// GCD, en plus du nul, du PE, de l'enfant PCI et du pont. Un dépassement
// rend le relevé entier indisponible. Aucun préfixe n'est publié.
// En v6 seulement, jusqu'à trois handles supplémentaires par agent
// (binding, image, parent) après toutes les étiquettes du relevé v5.
const CAPACITE: usize = 4 + MAX * 2 + 4 * 2 + 3 * crate::liaison::agents::MAX_AGENTS;
const _: () = assert!(CAPACITE <= u32::MAX as usize);

pub(super) struct Suivi {
    handles: [Handle; CAPACITE],
    prochain: usize,
    total: usize,
    listes: usize,
    sortie: Ouverts,
}

impl Suivi {
    pub(super) fn nouveau(image: Handle) -> Self {
        let mut handles = [null_mut(); CAPACITE];
        handles[1] = image;
        Self {
            handles,
            prochain: 4,
            total: 0,
            listes: 0,
            sortie: Ouverts::default(),
        }
    }

    fn ancrer(&mut self, enfant: Handle, racine: Handle) -> R<()> {
        self.handles[2] = enfant;
        self.handles[3] = racine;
        for i in 1..=3 {
            exiger(!self.handles[..i].contains(&self.handles[i]), 7)?;
        }
        Ok(())
    }

    // Dictionnaire temporaire injectif par valeur opaque, dans l'ordre
    // d'observation des lignes puis des segments. Aucune adresse exportée.
    pub(super) fn etiquette(&mut self, h: Handle) -> R<u32> {
        if let Some(i) = self.handles[..self.prochain].iter().position(|&x| x == h) {
            return Ok(i as u32);
        }
        let i = self.prochain;
        *self.handles.get_mut(i).ok_or((7, INCONNU))? = h;
        self.prochain += 1;
        Ok(i as u32)
    }

    pub(super) fn handle(&self, id: u32) -> R<Handle> {
        self.handles[..self.prochain]
            .get(id as usize)
            .copied()
            .filter(|h| !h.is_null())
            .ok_or((7, INCONNU))
    }

    unsafe fn liste<'a>(
        &mut self,
        interroger: impl FnOnce(&mut *mut Entree, &mut usize) -> Status,
        carte_courante: impl FnOnce() -> R<Carte<'a>>,
        liberer: impl FnOnce(*mut c_void) -> Status,
    ) -> R<()> {
        exiger(self.listes < self.sortie.nombres.len(), 5)?;
        let etape = self.listes as u64 + 1;
        let (mut p, mut n) = (null_mut(), 0);
        succes(interroger(&mut p, &mut n), etape)?;
        // EDK II alloue même pour une liste vide. Une erreur de capacité,
        // de carte ou de lecture n'autorise pas à abandonner cette copie.
        let lecture = (|| {
            exiger(n <= MAX - self.total, 5)?;
            if n != 0 {
                let taille = n.checked_mul(size_of::<Entree>()).ok_or((5, INCONNU))?;
                let carte = carte_courante()?;
                exiger(
                    p.is_aligned() && carte.couvre(p.addr(), taille, false),
                    etape,
                )?;
                for e in slice::from_raw_parts(p, n) {
                    let agent = self.etiquette(e.agent_handle)?;
                    let controleur = self.etiquette(e.controller_handle)?;
                    // Ni agrégation ni filtrage des attributs inconnus, des
                    // doublons ou des comptes incohérents. Le BSP en juge.
                    self.sortie.lignes[self.total] = Ligne {
                        agent,
                        controleur,
                        attributs: e.attributes,
                        compte: e.open_count,
                    };
                    self.total += 1;
                }
            }
            self.sortie.nombres[self.listes] = n as u32;
            self.listes += 1;
            Ok(())
        })();
        if !p.is_null() {
            succes(liberer(p.cast()), etape)?;
        }
        lecture
    }

    unsafe fn paire(&mut self, bs: &BootServices, tampon: &mut [u64]) -> R<()> {
        for (h, mut id) in [
            (self.handles[3], pci::RACINE),
            (self.handles[2], pci_io::PROTOCOL_GUID),
        ] {
            let etape = self.listes as u64 + 1;
            self.liste(
                |p, n| (bs.open_protocol_information)(h, &mut id, p, n),
                || carte(bs, tampon, etape),
                |p| (bs.free_pool)(p),
            )?;
        }
        Ok(())
    }

    // Un échec arrête uniquement les lectures additionnelles et annule
    // les lignes précédentes. Le contrôle DXE initial reste indépendant.
    fn mesurer(&mut self, f: impl FnOnce(&mut Self) -> R<()>) {
        if self.sortie.etape == 0 {
            if let Err(e) = f(self) {
                self.sortie = echec(e);
            }
        }
    }

    pub(super) unsafe fn avant(
        &mut self,
        bs: &BootServices,
        tampon: &mut [u64],
        enfant: Handle,
        racine: Handle,
    ) {
        self.mesurer(|s| {
            s.ancrer(enfant, racine)?;
            s.paire(bs, tampon)
        });
    }

    fn rapprocher(&mut self, detenteurs: gcd::Detenteurs) -> R<()> {
        exiger(self.listes == 4, 6)?;
        for (i, (image, appareil)) in detenteurs.into_iter().enumerate() {
            self.sortie.images[i] = self.etiquette(image)?;
            self.sortie.appareils[i] = self.etiquette(appareil)?;
        }
        self.sortie.etape = 100;
        Ok(())
    }

    pub(super) unsafe fn apres(
        &mut self,
        bs: &BootServices,
        tampon: &mut [u64],
        detenteurs: gcd::Detenteurs,
    ) {
        self.mesurer(|s| {
            s.paire(bs, tampon)?;
            s.rapprocher(detenteurs)
        });
    }

    pub(super) fn terminer(&self, dxe: &ObservationDxe) -> Ouverts {
        if (dxe.etape, dxe.statut) != (100, 0) || self.sortie.etape == 0 {
            return echec((6, INCONNU));
        }
        self.sortie
    }
}

fn echec((etape, statut): (u64, u64)) -> Ouverts {
    Ouverts {
        etape,
        statut,
        ..Ouverts::default()
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use core::ptr::without_provenance_mut as h;

    fn ancre() -> Suivi {
        let mut s = Suivi::nouveau(h(11));
        s.ancrer(h(22), h(33)).unwrap();
        s
    }

    fn dxe() -> ObservationDxe {
        ObservationDxe {
            etape: 100,
            ..Default::default()
        }
    }

    fn ligne(a: usize, c: usize, attributs: u32, compte: u32) -> Entree {
        Entree {
            agent_handle: h(a),
            controller_handle: h(c),
            attributes: attributs,
            open_count: compte,
        }
    }

    #[repr(align(4096))]
    struct Pool([Entree; MAX]);

    fn liste(s: &mut Suivi, entrees: &[Entree]) -> R<()> {
        // Adresses du pool et de sa carte strictement locales. Les jetons
        // h(n) ci-dessus restent opaques comme ceux du firmware.
        let mut pool = Pool([ligne(0, 0, 0, 0); MAX]);
        pool.0[..entrees.len()].copy_from_slice(entrees);
        let p = pool.0.as_mut_ptr();
        let brute = page_test(p.addr(), efi::BOOT_SERVICES_DATA, 0);
        let mut rendu = false;
        let r = unsafe {
            s.liste(
                |ptr, n| {
                    *ptr = p;
                    *n = entrees.len();
                    Status::SUCCESS
                },
                || {
                    Ok(Carte {
                        brute: &brute,
                        pas: 48,
                    })
                },
                |ptr| {
                    assert_eq!(ptr, p.cast());
                    rendu = true;
                    Status::SUCCESS
                },
            )
        };
        assert!(rendu);
        r
    }

    #[test]
    fn meme_dictionnaire_par_protocole_par_borne_et_pour_le_gcd() {
        let mut s = ancre();
        liste(&mut s, &[ligne(44, 22, 8, 1), ligne(55, 0, 1, 7)]).unwrap();
        liste(&mut s, &[ligne(66, 22, 16, 1), ligne(11, 0, 2, 1)]).unwrap();
        liste(&mut s, &[ligne(55, 0, 1, 8), ligne(44, 22, 8, 1)]).unwrap();
        liste(
            &mut s,
            &[ligne(66, 22, 16, 1), ligne(55, 0, 1, 1), ligne(11, 0, 2, 1)],
        )
        .unwrap();
        s.rapprocher([(h(44), h(33)), (h(77), h(66)), (h(11), h(22)), (h(0), h(0))])
            .unwrap();
        let o = s.terminer(&dxe());
        assert_eq!((o.etape, o.statut, o.nombres), (100, 0, [2, 2, 2, 3]));
        assert_eq!(o.images, [4, 7, 1, 0]);
        assert_eq!(o.appareils, [3, 6, 2, 0]);
        let brut = o.lignes[..9]
            .iter()
            .map(|l| (l.agent, l.controleur, l.attributs, l.compte))
            .collect::<Vec<_>>();
        assert_eq!(
            brut,
            [
                (4, 2, 8, 1),
                (5, 0, 1, 7),
                (6, 2, 16, 1),
                (1, 0, 2, 1),
                (5, 0, 1, 8),
                (4, 2, 8, 1),
                (6, 2, 16, 1),
                (5, 0, 1, 1),
                (1, 0, 2, 1)
            ]
        );
        assert!(o.lignes[9..].iter().all(|l| *l == Ligne::default()));
    }

    #[test]
    fn lignes_inconnues_et_doublons_conserves_sans_normalisation() {
        let mut s = ancre();
        liste(&mut s, &[ligne(0, 0, u32::MAX, 0); 2]).unwrap();
        for _ in 0..3 {
            liste(&mut s, &[]).unwrap();
        }
        s.rapprocher([(h(0), h(0)); 4]).unwrap();
        let o = s.terminer(&dxe());
        assert_eq!(o.nombres, [2, 0, 0, 0]);
        assert_eq!(
            o.lignes[0],
            Ligne {
                agent: 0,
                controleur: 0,
                attributs: u32::MAX,
                compte: 0
            }
        );
        assert_eq!(o.lignes[1], o.lignes[0]);
    }

    #[test]
    fn capacite_globale_et_dernier_identifiant_representable() {
        let tous: Vec<_> = (0..MAX)
            .map(|i| ligne(100 + 2 * i, 101 + 2 * i, 8, 1))
            .collect();
        let mut s = ancre();
        for l in tous.chunks_exact(16) {
            liste(&mut s, l).unwrap();
        }
        s.rapprocher(core::array::from_fn(|i| (h(300 + 2 * i), h(301 + 2 * i))))
            .unwrap();
        let o = s.terminer(&dxe());
        assert_eq!(o.nombres, [16; 4]);
        assert_eq!(o.appareils[3], 139);
        let mut s = ancre();
        s.mesurer(|s| {
            liste(s, &tous[..MAX - 1])?;
            liste(s, &tous[..2])
        });
        assert_eq!(s.terminer(&dxe()), echec((5, INCONNU)));
    }

    #[test]
    fn identites_ambigues_ou_dxe_inacheve_aucun_prefixe() {
        for (pe, pci, pont) in [
            (0, 22, 33),
            (11, 0, 33),
            (11, 22, 0),
            (11, 11, 33),
            (11, 22, 11),
            (11, 22, 22),
        ] {
            let mut s = Suivi::nouveau(h(pe));
            s.mesurer(|s| s.ancrer(h(pci), h(pont)));
            s.mesurer(|_| panic!("reprise après échec"));
            assert_eq!(s.terminer(&dxe()), echec((7, INCONNU)));
        }
        let mut s = ancre();
        liste(&mut s, &[ligne(66, 22, 16, 1)]).unwrap();
        assert_eq!(s.terminer(&ObservationDxe::default()), echec((6, INCONNU)));
    }

    #[test]
    fn liste_vide_relevee_ou_information_indisponible() {
        let mut s = ancre();
        for _ in 0..4 {
            liste(&mut s, &[]).unwrap();
        }
        s.rapprocher([(h(0), h(0)); 4]).unwrap();
        assert_eq!(
            s.terminer(&dxe()),
            Ouverts {
                etape: 100,
                ..Default::default()
            }
        );
        for i in 1..=4 {
            let mut s = ancre();
            for _ in 1..i {
                liste(&mut s, &[ligne(55, 0, 1, 7)]).unwrap();
            }
            s.mesurer(|s| unsafe {
                s.liste(
                    |_, _| Status::NOT_FOUND,
                    || unreachable!(),
                    |_| unreachable!(),
                )
            });
            assert_eq!(
                s.terminer(&dxe()),
                echec((i, Status::NOT_FOUND.as_usize() as u64))
            );
        }
    }

    #[test]
    fn depassement_mauvaise_carte_et_echec_de_liberation() {
        let mut pool = Pool([ligne(0, 0, 0, 0); MAX]);
        let p = pool.0.as_mut_ptr();
        let brute = page_test(p.addr(), efi::BOOT_SERVICES_DATA, 0);
        let err = Status::DEVICE_ERROR;
        for (q, n, statut, attendu) in [
            (p, usize::MAX, Status::SUCCESS, (5, INCONNU)),
            (null_mut(), 1, Status::SUCCESS, (1, INCONNU)),
            (p.wrapping_byte_add(1), 1, Status::SUCCESS, (1, INCONNU)),
            (
                p.wrapping_byte_add(4096 - 8),
                1,
                Status::SUCCESS,
                (1, INCONNU),
            ),
            (p, 1, err, (1, err.as_usize() as u64)),
        ] {
            let mut s = ancre();
            let mut rendu = false;
            s.mesurer(|s| unsafe {
                s.liste(
                    |ptr, taille| {
                        *ptr = q;
                        *taille = n;
                        Status::SUCCESS
                    },
                    || {
                        Ok(Carte {
                            brute: &brute,
                            pas: 48,
                        })
                    },
                    |ptr| {
                        assert_eq!(ptr, q.cast());
                        rendu = true;
                        statut
                    },
                )
            });
            assert_eq!(rendu, !q.is_null());
            assert_eq!(s.terminer(&dxe()), echec(attendu));
        }
    }
}
