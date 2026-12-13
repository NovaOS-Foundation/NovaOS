// SPDX-License-Identifier: MIT
use core::{marker::PhantomData, mem, num::NonZeroUsize, ptr, slice};
use novapassif::*;
use r_efi::{efi, protocols::pci_io as pci};
fn succes(s: efi::Status, nom: &'static str) -> R<()> {
    if s == efi::Status::SUCCESS {
        Ok(())
    } else {
        Err(Erreur(nom, s.as_usize()))
    }
}

// Une marque invariante par appel de relever. Seule l'égalité a un sens
// pendant le relevé. Aucune conversion ou représentation de l'identité.
#[derive(Clone, Copy)]
pub(crate) struct Releve<'r>(PhantomData<fn(&'r ()) -> &'r ()>);

#[derive(Clone, Copy, PartialEq, Eq)]
pub(crate) struct Id<'r>(NonZeroUsize, PhantomData<fn(&'r ()) -> &'r ()>);

pub(crate) fn relever<T>(f: impl for<'r> FnOnce(Releve<'r>) -> T) -> T {
    f(Releve(PhantomData))
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum Protocole {
    Pci,
    Racine,
}

#[derive(Clone, Copy, PartialEq, Eq)]
pub(crate) struct Ligne<'r> {
    pub(crate) agent: Option<Id<'r>>,
    pub(crate) controleur: Option<Id<'r>>,
    pub(crate) attribut: u32,
    pub(crate) compte: u32,
}

pub(crate) type Entree = efi::OpenProtocolInformationEntry;
pub(crate) struct Liste<'liste, 'r> {
    pub(crate) protocole: Protocole,
    pub(crate) hote: Option<Id<'r>>,
    pub(crate) cible: Option<Id<'r>>,
    pub(crate) collecteur: Option<Id<'r>>,
    pub(crate) disponible: bool,
    releve: Releve<'r>,
    entrees: &'liste [Entree],
}

impl<'r> Liste<'_, 'r> {
    pub(crate) fn lignes(&self) -> impl ExactSizeIterator<Item = Ligne<'r>> + '_ {
        self.entrees.iter().map(|x| Ligne {
            agent: self.releve.id(x.agent_handle as usize),
            controleur: self.releve.id(x.controller_handle as usize),
            attribut: x.attributes,
            compte: x.open_count,
        })
    }
}

pub(crate) trait Observateur<'r> {
    fn commencer(&mut self, _cible: Option<Id<'r>>) {}
    fn lire(&mut self, liste: Liste<'_, 'r>);
}

// SAFETY: p non nul doit être le tampon reçu en cas de succès, lisible
// pour n éléments initialisés pendant le rappel si la géométrie est valide.
// Chaque allocation reçue est rendue une fois, même vide ou en échec.
unsafe fn liste<T, V>(
    p: *const T,
    n: usize,
    liberer: impl FnOnce() -> R<()>,
    f: impl FnOnce(&[T]) -> R<V>,
) -> R<V> {
    if p.is_null() {
        return if n == 0 {
            f(&[])
        } else {
            Err(Erreur("LISTE NULLE", n))
        };
    }
    let bytes = n.checked_mul(mem::size_of::<T>());
    let r = if !p.is_aligned()
        || bytes.is_none_or(|b| b > isize::MAX as usize || (p as usize).checked_add(b).is_none())
    {
        Err(Erreur("LONGUEUR", n))
    } else {
        // SAFETY: contrat du rappel ci-dessus. L'emprunt ne survit pas à f.
        f(unsafe { slice::from_raw_parts(p, n) })
    };
    liberer()?;
    r
}

struct Source {
    protocole: Protocole,
    hote: usize,
    cible: usize,
    collecteur: usize,
    disponible: bool,
}

impl<'r> Releve<'r> {
    fn id(self, h: usize) -> Option<Id<'r>> {
        NonZeroUsize::new(h).map(|h| Id(h, self.0))
    }

    fn commencer(self, observateur: &mut impl Observateur<'r>, h: [usize; 4]) {
        let nic = match (h[TGP], h[ALX]) {
            (0, n) | (n, 0) => self.id(n),
            _ => None,
        };
        observateur.commencer(nic);
    }

    // SAFETY: même contrat que liste. Les rôles proviennent du même emprunt
    // que les agrégats historiques. Le diagnostic reste sans effet sur eux.
    unsafe fn traiter(
        self,
        observateur: &mut impl Observateur<'r>,
        source: Source,
        p: *const Entree,
        n: usize,
        cumul: &mut Ouverts,
        liberer: impl FnOnce() -> R<()>,
    ) -> R<()> {
        let mut v = *cumul;
        let consulter = |entrees: &[Entree]| {
            observateur.lire(Liste {
                protocole: source.protocole,
                hote: self.id(source.hote),
                cible: self.id(source.cible),
                collecteur: self.id(source.collecteur),
                disponible: source.disponible,
                releve: self,
                entrees,
            });
            for x in entrees {
                match source.protocole {
                    Protocole::Pci => v.ajouter(x.attributes, x.open_count)?,
                    Protocole::Racine => v.racine.ajouter(
                        source.cible,
                        x.controller_handle as usize,
                        x.attributes,
                        x.open_count,
                        source.hote,
                        x.agent_handle as usize,
                    )?,
                }
            }
            Ok(())
        };
        unsafe { liste(p, n, liberer, consulter) }?;
        *cumul = v;
        Ok(())
    }
}

// Sur hôte uniquement. Les entiers de la fixture ne désignent aucune
// mémoire. Seul le tableau emprunté est parcouru.
#[cfg(not(target_os = "uefi"))]
pub(crate) fn entree_fictive(
    agent: usize,
    controleur: usize,
    attribut: u32,
    compte: u32,
) -> Entree {
    Entree {
        agent_handle: ptr::without_provenance_mut(agent),
        controller_handle: ptr::without_provenance_mut(controleur),
        attributes: attribut,
        open_count: compte,
    }
}

#[cfg(not(target_os = "uefi"))]
impl<'r> Releve<'r> {
    pub(crate) fn id_fictif(self, n: usize) -> Option<Id<'r>> {
        self.id(n)
    }

    pub(crate) fn projeter(
        self,
        observateur: &mut impl Observateur<'r>,
        protocole: Protocole,
        hote: usize,
        cible: usize,
        collecteur: usize,
        entrees: Option<&[Entree]>,
        cumul: &mut Ouverts,
        liberer: impl FnOnce() -> R<()>,
    ) -> R<()> {
        let source = Source {
            protocole,
            hote,
            cible,
            collecteur,
            disponible: entrees.is_some(),
        };
        let xs = entrees.unwrap_or_default();
        let p = if xs.is_empty() {
            ptr::null()
        } else {
            xs.as_ptr()
        };
        // SAFETY: aucun transfert de propriété du tableau. Le rappel ne
        // mesure ici que la demande de restitution d'une liste non vide.
        unsafe { self.traiter(observateur, source, p, xs.len(), cumul, liberer) }
    }
}

pub(crate) struct Efi<'a, 'r, O> {
    bs: &'a efi::BootServices,
    image: efi::Handle,
    h: [usize; 4],
    releve: Releve<'r>,
    observateur: &'a mut O,
}

impl<'a, 'r, O: Observateur<'r>> Efi<'a, 'r, O> {
    pub(crate) fn nouveau(
        bs: &'a efi::BootServices,
        image: efi::Handle,
        releve: Releve<'r>,
        observateur: &'a mut O,
    ) -> Self {
        Self {
            bs,
            image,
            h: [0; 4],
            releve,
            observateur,
        }
    }

    fn source(&self, protocole: Protocole, hote: usize, i: usize, disponible: bool) -> Source {
        Source {
            protocole,
            hote,
            cible: self.h[i],
            collecteur: self.image as usize,
            disponible,
        }
    }

    fn avec<T>(&self, h: usize, f: impl FnOnce(*mut pci::Protocol, [usize; 4]) -> R<T>) -> R<T> {
        if h == 0 {
            return Err(Erreur("HANDLE NUL", 0));
        }
        let mut guid = pci::PROTOCOL_GUID;
        let mut io = ptr::null_mut();
        // SAFETY: GET_PROTOCOL seul, agent de cette image. Aucun binding ni
        // attribut matériel. Le handle provient de la liste de ce passage.
        unsafe {
            succes(
                (self.bs.open_protocol)(
                    h as _,
                    &mut guid,
                    &mut io,
                    self.image,
                    ptr::null_mut(),
                    efi::OPEN_PROTOCOL_GET_PROTOCOL,
                ),
                "OPEN",
            )?;
            let io = io.cast::<pci::Protocol>();
            let r = (|| {
                if io.is_null() || !io.is_aligned() {
                    return Err(Erreur("INTERFACE", 0));
                }
                let (mut s, mut b, mut d, mut fct) =
                    (usize::MAX, usize::MAX, usize::MAX, usize::MAX);
                succes(
                    ((*io).get_location)(io, &mut s, &mut b, &mut d, &mut fct),
                    "LOCATION",
                )?;
                f(io, [s, b, d, fct])
            })();
            succes(
                (self.bs.close_protocol)(h as _, &mut guid, self.image, ptr::null_mut()),
                "CLOSE",
            )?;
            r
        }
    }
}
impl<'r, O: Observateur<'r>> Bus for Efi<'_, 'r, O> {
    fn trouver(&mut self) -> R<[usize; 4]> {
        let mut guid = pci::PROTOCOL_GUID;
        let (mut n, mut p) = (0, ptr::null_mut());
        // SAFETY: seule la liste EFI_PCI_IO_PROTOCOL est demandée.
        self.h = unsafe {
            succes(
                (self.bs.locate_handle_buffer)(
                    efi::BY_PROTOCOL,
                    &mut guid,
                    ptr::null_mut(),
                    &mut n,
                    &mut p,
                ),
                "LISTE PCI",
            )?;
            liste(
                p,
                n,
                || succes((self.bs.free_pool)(p.cast()), "FREE"),
                |liste| {
                    let mut v = [0; 4];
                    for &handle in liste {
                        let h = handle as usize;
                        self.avec(h, |_, loc| ranger(&mut v, h, loc))?;
                    }
                    Ok(v)
                },
            )?
        };
        self.releve.commencer(self.observateur, self.h);
        Ok(self.h)
    }
    fn lire(&mut self, i: usize, o: u8) -> R<u32> {
        let h = self.h[i];
        self.avec(h, |io, loc| {
            let mut v = [0; 4];
            ranger(&mut v, h, loc)?;
            if v[i] != h || o % 4 != 0 {
                return Err(Erreur("POSITION", o as usize));
            }
            let mut x = u32::MAX;
            // SAFETY: une lecture alignée de configuration, tampon de quatre octets.
            succes(
                unsafe {
                    ((*io).pci.read)(io, pci::WIDTH_UINT32, u32::from(o), 1, (&raw mut x).cast())
                },
                "PCI READ",
            )?;
            Ok(x)
        })
    }
    fn racine(&mut self, i: usize) -> R<Rattachement> {
        // EFI_PCI_ROOT_BRIDGE_IO_PROTOCOL. Consulter uniquement la comptabilité
        // du gestionnaire UEFI, sans appeler le protocole de pont.
        let mut guid = efi::Guid::from_fields(
            0x2f707ebb,
            0x4a1a,
            0x11d4,
            0x9a,
            0x38,
            &[0, 0x90, 0x27, 0x3f, 0xc1, 0x4d],
        );
        let (mut n, mut p) = (0, ptr::null_mut());
        let mut v = Ouverts::default();
        let bs = self.bs;
        // SAFETY: seuls les tampons d'un appel réussi sont donnés à liste
        // et traiter. Même quand la consultation d'un pont échoue, la liste
        // de ponts est rendue à son tour.
        unsafe {
            let code = (bs.locate_handle_buffer)(
                efi::BY_PROTOCOL,
                &mut guid,
                ptr::null_mut(),
                &mut n,
                &mut p,
            );
            let disponible = code != efi::Status::NOT_FOUND;
            if disponible {
                succes(code, "LISTE RACINES")?;
            } else {
                // Les paramètres de sortie sont indéterminés en cas d'erreur.
                p = ptr::null_mut();
                n = 0;
            }
            liste(
                p,
                n,
                || succes((bs.free_pool)(p.cast()), "FREE"),
                |ponts| {
                    if ponts.is_empty() {
                        let source = self.source(Protocole::Racine, 0, i, disponible);
                        self.releve.traiter(
                            self.observateur,
                            source,
                            ptr::null(),
                            0,
                            &mut v,
                            || Ok(()),
                        )?;
                    }
                    for &h in ponts {
                        let source = self.source(Protocole::Racine, h as usize, i, true);
                        let (mut m, mut q) = (0, ptr::null_mut());
                        succes(
                            (bs.open_protocol_information)(h, &mut guid, &mut q, &mut m),
                            "INFO RACINE",
                        )?;
                        self.releve
                            .traiter(self.observateur, source, q, m, &mut v, || {
                                succes((bs.free_pool)(q.cast()), "FREE")
                            })?;
                    }
                    Ok(())
                },
            )?;
        }
        Ok(v.racine)
    }
    fn ouverts(&mut self, i: usize) -> R<Ouverts> {
        let mut guid = pci::PROTOCOL_GUID;
        let (mut n, mut p) = (0, ptr::null_mut());
        let mut v = Ouverts::default();
        let source = self.source(Protocole::Pci, self.h[i], i, true);
        let bs = self.bs;
        // SAFETY: hors de notre propre ouverture. Emprunter uniquement le
        // tampon reçu en succès et le rendre avant de retourner l'agrégat.
        unsafe {
            succes(
                (bs.open_protocol_information)(self.h[i] as _, &mut guid, &mut p, &mut n),
                "INFO PCI",
            )?;
            self.releve
                .traiter(self.observateur, source, p, n, &mut v, || {
                    succes((bs.free_pool)(p.cast()), "FREE")
                })?;
        }
        Ok(v)
    }
}

#[cfg(all(test, not(target_os = "uefi")))]
mod tests {
    use super::{Protocole::*, *};
    use core::cell::Cell;

    #[derive(Default)]
    struct Capture<'r> {
        debuts: usize,
        cible: Option<Id<'r>>,
        lectures: usize,
        source: Option<Protocole>,
        disponible: bool,
        hote: Option<Id<'r>>,
        vise: Option<Id<'r>>,
        collecteur: Option<Id<'r>>,
        // Capacité des seuls exemples ci-dessous.
        lignes: [Option<Ligne<'r>>; 4],
    }

    impl<'r> Observateur<'r> for Capture<'r> {
        fn commencer(&mut self, cible: Option<Id<'r>>) {
            self.debuts += 1;
            self.cible = cible;
        }

        fn lire(&mut self, liste: Liste<'_, 'r>) {
            self.lectures += 1;
            self.source = Some(liste.protocole);
            self.disponible = liste.disponible;
            self.hote = liste.hote;
            self.vise = liste.cible;
            self.collecteur = liste.collecteur;
            self.lignes = [None; 4];
            for (i, l) in liste.lignes().enumerate() {
                self.lignes[i] = Some(l);
            }
            assert!(liste.lignes().eq(self.lignes.iter().copied().flatten()));
        }
    }

    #[test]
    fn chaque_contexte_designe_une_seule_cible_ou_aucune() {
        relever(|r| {
            let mut c = Capture::default();
            for (h, nic) in [
                ([1, 0, 3, 0], 0),
                ([1, 2, 0, 0], 2),
                ([1, 0, 3, 4], 4),
                ([1, 2, 3, 4], 0),
            ] {
                r.commencer(&mut c, h);
                assert!(c.cible == r.id_fictif(nic));
            }
            assert_eq!(c.debuts, 4);
        });
    }

    #[test]
    fn roles_communs_et_ordre_sans_reduire_les_lignes_hors_cible() {
        relever(|r| {
            let mut c = Capture::default();
            let mut v = Ouverts::default();
            let mut rendus = 0;
            let mut rendre = || {
                rendus += 1;
                Ok(())
            };
            let pci = [
                entree_fictive(7, 0, 2, 5),
                entree_fictive(8, 2, 16, 1),
                entree_fictive(8, 2, 16, 1),
                entree_fictive(0, 3, 8, 7),
            ];
            r.projeter(&mut c, Pci, 2, 2, 7, Some(&pci), &mut v, &mut rendre)
                .unwrap();
            assert!(c.hote == c.vise && c.vise == r.id_fictif(2));
            assert_eq!(c.source, Some(Pci));
            let [a, b, d, e] = c.lignes.map(Option::unwrap);
            assert!(a.agent.is_some() && a.agent == c.collecteur && a.controleur.is_none());
            assert!(b == d && b.agent != a.agent && b.controleur == c.hote);
            assert!(e.agent.is_none() && e.controleur == r.id_fictif(3));
            assert_eq!((v.total, v.pilote, v.enfant), (14, 2, 7));
            let pont = [
                entree_fictive(8, 2, 8, 2),
                entree_fictive(7, 3, 8, 9),
                entree_fictive(0, 0, 0x30, 0),
            ];
            for h in [20, 21] {
                r.projeter(&mut c, Racine, h, 2, 7, Some(&pont), &mut v, &mut rendre)
                    .unwrap();
                assert_eq!(c.source, Some(Racine));
                assert!(c.hote == r.id_fictif(h) && c.vise == b.controleur);
                let x = c.lignes[0].unwrap();
                assert!(x.agent == b.agent && x.controleur == b.controleur);
                assert!(c.lignes[1].unwrap().controleur == e.controleur);
                let y = c.lignes[2].unwrap();
                assert!(y.agent.is_none() && y.controleur.is_none());
                assert_eq!((y.attribut, y.compte), (0x30, 0));
            }
            assert_eq!((c.lectures, rendus), (3, 3));
            assert_eq!((v.racine.lignes, v.racine.total), (2, 4));
        });
    }

    #[test]
    fn racine_absente_enumeration_vide_et_pont_sans_ouverture() {
        relever(|r| {
            let mut c = Capture::default();
            let mut v = Ouverts::default();
            for (h, entrees) in [(0, None), (0, Some(&[][..])), (3, Some(&[][..]))] {
                r.projeter(&mut c, Racine, h, 2, 7, entrees, &mut v, || unreachable!())
                    .unwrap();
                assert_eq!(c.disponible, entrees.is_some());
                assert!(c.hote == r.id_fictif(h) && c.vise == r.id_fictif(2));
                assert!(c.lignes.iter().all(Option::is_none));
            }
            assert_eq!(c.lectures, 3);
            assert_eq!(v, Ouverts::default());
        });
    }

    #[test]
    fn toute_la_liste_est_visible_avant_un_refus_ou_un_echec_de_restitution() {
        relever(|r| {
            let mut c = Capture::default();
            let mut v = Ouverts::default();
            for (protocole, hote, attr, compte, echec, erreur) in [
                (Pci, 2, 0x30, 1, false, Erreur("OUVERTURE/EXCLUSIF", 0x30)),
                (Pci, 2, 16, 0, false, Erreur("OUVERTURE/EXCLUSIF", 16)),
                (Racine, 3, 8, 0, false, Erreur("RACINE", 8)),
                (Racine, 3, 8, 1, true, Erreur("FREE", 17)),
            ] {
                let entrees = [
                    entree_fictive(7, 2, 8, 1),
                    entree_fictive(8, 2, attr, compte),
                    entree_fictive(9, 2, 8, 1),
                ];
                let mut demandes = 0;
                let ret = r.projeter(
                    &mut c,
                    protocole,
                    hote,
                    2,
                    7,
                    Some(&entrees),
                    &mut v,
                    || {
                        demandes += 1;
                        if echec {
                            Err(Erreur("FREE", 17))
                        } else {
                            Ok(())
                        }
                    },
                );
                assert_eq!(ret, Err(erreur));
                assert_eq!(demandes, 1);
                assert!(c.lignes[2].unwrap().agent == r.id_fictif(9));
                assert_eq!(v, Ouverts::default());
            }
            assert_eq!(c.lectures, 4);
        });
    }

    #[test]
    fn debordement_refuse_apres_consultation_sans_cumul_partiel() {
        relever(|r| {
            let mut c = Capture::default();
            let avant = Ouverts {
                total: u64::MAX - 1,
                ..Ouverts::default()
            };
            let mut v = avant;
            let xs = [entree_fictive(7, 0, 2, 1), entree_fictive(8, 2, 16, 1)];
            let mut demandes = 0;
            let ret = r.projeter(&mut c, Pci, 2, 2, 7, Some(&xs), &mut v, || {
                demandes += 1;
                Ok(())
            });
            assert_eq!(ret, Err(Erreur("COMPTE", 0)));
            assert_eq!((demandes, c.lectures), (1, 1));
            assert!(c.lignes[1].unwrap().agent == r.id_fictif(8));
            assert_eq!(v, avant);
        });
    }
    #[test]
    fn restituer_le_tampon_interne_avant_le_tampon_externe_meme_en_echec() {
        let etape = Cell::new(0);
        let x = 7u64;
        let y = 8u64;
        // SAFETY: tampons fictifs valides tant que les rappels s'exécutent.
        let ret: R<()> = unsafe {
            liste(
                &x,
                1,
                || {
                    assert_eq!(etape.replace(3), 2);
                    Ok(())
                },
                |externe| {
                    assert!(!ptr::eq(externe.as_ptr(), &y));
                    liste(
                        &y,
                        0,
                        || {
                            assert_eq!(etape.replace(2), 1);
                            Ok(())
                        },
                        |interne| {
                            assert!(interne.is_empty());
                            assert_eq!(etape.replace(1), 0);
                            Err(Erreur("INT", 1))
                        },
                    )
                },
            )
        };
        assert_eq!(ret, Err(Erreur("INT", 1)));
        assert_eq!(etape.get(), 3);
    }

    #[test]
    fn geometrie_refusee_avant_emprunt_restitution_si_tampon_recu() {
        let mut rendus = 0;
        let x = 7u64;
        for (p, n, erreur) in [
            (ptr::null::<u64>(), 1, "LISTE NULLE"),
            (&x, usize::MAX, "LONGUEUR"),
            (ptr::without_provenance(1), 1, "LONGUEUR"),
            (ptr::without_provenance(usize::MAX - 7), 1, "LONGUEUR"),
        ] {
            // SAFETY: géométries invalides, aucun emprunt ou déréférencement.
            let ret: R<()> = unsafe {
                liste(
                    p,
                    n,
                    || {
                        rendus += 1;
                        Ok(())
                    },
                    |_| unreachable!(),
                )
            };
            assert_eq!(ret, Err(Erreur(erreur, n)));
        }
        assert_eq!(rendus, 3);
    }
}
