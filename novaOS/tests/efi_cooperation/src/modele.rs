// SPDX-License-Identifier: MIT
//! Petit domaine déterministe fermé, dérivé du banc MIT ethernet_pci/partage.
//! Les domaines, files et routes sont des objets RAM, sans effet sur le bus Q35.
use super::*;
use core::cell::{Cell, RefCell};
use vtd::{Adresse, Domaine, Droits, Fonction, Inventaire, Mapping, Plage, Traduction};
const SID: u16 = 8;
#[derive(Clone, Copy)]
struct Zone {
    did: u16,
    bar: u64,
    vecteur: u8,
}
const LOCAL: Zone = Zone {
    did: 1,
    bar: 0x8000,
    vecteur: 65,
};
const VOISIN: Zone = Zone {
    did: 2,
    bar: 0x20000,
    vecteur: 66,
};
const STOCK: u16 = 0x40;
const UNITE: u64 = 0x1000;
const SERVICE: [u64; 4] = [0x10000, 0x11007, 0x12000, 0x13000];
fn adresse(rid: u16) -> Adresse {
    Adresse { segment: 0, rid }
}
fn page(debut: u64) -> Plage {
    Plage {
        debut,
        octets: 4096,
    }
}
fn traduction(did: u16, iova: u64, ram: u64, droits: Droits) -> Mapping {
    Mapping {
        domaine: Domaine { unite: UNITE, did },
        traduction: Traduction {
            iova,
            ram: page(ram),
            droits,
        },
    }
}
fn inventaire(fs: &[Fonction], reserve: bool) -> Inventaire<'_> {
    // Table minimale synthétique, une DRHD couvrant NIC et stockage.
    let mut d = vec![0u8; 64];
    d[..4].copy_from_slice(b"DMAR");
    d[4] = 64;
    d[8] = 1;
    d[36] = 47;
    d[37] = 1;
    d[50] = 16;
    d[52] = 1;
    d[56..].copy_from_slice(&UNITE.to_le_bytes());
    if reserve {
        // RMRR du stockage 00:08.0, une page en identité.
        d.extend([1, 0, 32, 0, 0, 0, 0, 0]);
        d.extend(0x31000u64.to_le_bytes());
        d.extend(0x31fffu64.to_le_bytes());
        d.extend([1, 8, 0, 0, 0, 0, 8, 0]);
        d[4] = 96;
    }
    d[9] = 0u8.wrapping_sub(d.iter().copied().fold(0u8, u8::wrapping_add));
    Inventaire::decouvrir_groupes(&[&d], fs).unwrap()
}

#[derive(Clone, Copy, PartialEq, Eq)]
struct Stock {
    page: Mapping,
    route: (u16, u16, u8),
    reserve: Plage,
    contenu: [u8; 32],
}
fn stock() -> Stock {
    Stock {
        page: traduction(2, 0x31000, 0x31000, Droits::LectureEcriture),
        route: (STOCK, 6, 66),
        reserve: page(0x31000),
        contenu: hash(b"disque temoin"),
    }
}
pub(super) struct Moniteur {
    voisin: Cell<Stock>,
    gel: Cell<Option<Portee>>,
    retenue: Cell<bool>,
    perdu: Cell<bool>,
    dettes: Cell<[u64; 5]>,
    anciens: Cell<[bool; 2]>,
    journal: RefCell<Option<p::Chronique>>,
    temps: Cell<u64>,
}
impl Moniteur {
    pub fn new() -> Self {
        Self {
            voisin: Cell::new(stock()),
            gel: Cell::new(None),
            retenue: Cell::new(false),
            perdu: Cell::new(false),
            dettes: Cell::new([1; 5]),
            anciens: Cell::new([true; 2]),
            journal: RefCell::new(None),
            temps: Cell::new(0),
        }
    }
    pub fn geler(&self, t: Portee, p: p::Patrimoine<'_>, lot: &[Mapping]) -> bool {
        let s = self.voisin.get();
        if self.retenue.replace(true)
            || s != stock()
            || p.voisins != [s.page]
            || p.routes != [s.route]
            || p.vue.reservations != [(STOCK, s.reserve)]
            || lot != [page_cible()]
        {
            return false;
        }
        self.gel.set(Some(t));
        self.journal
            .replace(Some(p::Chronique::nouvelle(t.origine, t.garde)));
        true
    }
    fn observer(&self) -> bool {
        if self.voisin.get() != stock() {
            self.perdu.set(true)
        }
        self.retenue.get() && !self.perdu.get()
    }
    pub fn perte(&self) {
        let s = self.voisin.get();
        let mut x = s;
        x.route.2 += 1;
        self.voisin.set(x);
        assert!(!self.observer());
        self.voisin.set(s);
        log!("PERTE ROUTE RAM RESTAUREE")
    }
    pub fn vider(&self) -> Option<Solde> {
        // Cinq fins de travaux synthétiques et retrait des deux entrées du modèle.
        let mut d = self.dettes.get();
        for n in &mut d {
            *n = n.checked_sub(1)?
        }
        self.dettes.set(d);
        self.anciens.set([false; 2]);
        let [dma, irq] = self.anciens.get();
        Some(Solde {
            restes: self.dettes.get(),
            repos: d == [0; 5],
            dma_invalide: !dma,
            irq_invalidee: !irq,
            droits_retires: !dma && !irq,
        })
    }
    pub fn constat(&self, q: Point, solde: Option<Solde>) -> Constat {
        Constat {
            point: q,
            gel_exclusif: self.gel.get() == Some(q.portee),
            fermeture_autorisee: true,
            agents_bornes: true,
            pertes: u64::from(!self.observer()),
            solde,
        }
    }
    pub fn mesurer(&self, e: p::Evenement, carte: [u8; 32]) -> Option<[p::Mesure; 4]> {
        if !self.observer() || self.anciens.get() != [false; 2] || self.dettes.get() != [0; 5] {
            return None;
        }
        let debut = self.temps.get();
        let fin = debut.checked_add(1)?;
        let m = core::array::from_fn(|i| {
            let mut h = Sha256::new();
            h.update(carte);
            h.update(fin.to_le_bytes());
            h.update([i as u8]);
            h.update(self.voisin.get().contenu);
            p::Mesure {
                debut,
                fin,
                generation: 1,
                incidents: 0,
                piece: h.finalize().into(),
            }
        });
        self.journal.borrow_mut().as_mut()?.ajouter(e, carte, m)?;
        self.temps.set(fin);
        Some(m)
    }
}
struct Ancien<'a> {
    p: p::Patrimoine<'a>,
    b: p::Bail,
    lot: &'a [Mapping],
    poste: &'a Moniteur,
    rang: usize,
    reserve: bool,
    ferme: bool,
}
impl remise::Plateforme for Ancien<'_> {
    fn constater(&self) -> Option<remise::Vue<'_>> {
        Some(self.p.vue)
    }
    fn reserver_ferme(&mut self, v: remise::Vue<'_>) -> remise::Reservation {
        if self.reserve || self.p.vue != v {
            return remise::Reservation::Refus;
        }
        self.reserve = true;
        remise::Reservation::Gelee
    }
    fn achever(&mut self, etape: remise::Etape, numero: u64) -> Option<remise::Accuse<'_>> {
        if !self.reserve
            || remise::ORDRE.get(self.rang) != Some(&etape)
            || numero != self.rang as u64 + 1
        {
            return None;
        }
        self.rang += 1;
        Some(remise::Accuse {
            vue: self.p.vue,
            etape,
            numero,
            termines: &[SID, STOCK],
        })
    }
    fn sceller_ferme(&mut self, v: remise::Vue<'_>) -> bool {
        self.reserve && self.rang == 11 && v == self.p.vue
    }
}

impl Destinataire for Ancien<'_> {
    fn consommer_gel(&mut self, t: Portee) -> bool {
        self.poste.observer() && self.poste.gel.take() == Some(t)
    }
}
impl p::Surveillance for Ancien<'_> {
    fn consulter(&self, lire: impl FnOnce(p::Observation<'_>)) {
        if self
            .poste
            .mesurer(p::Evenement::Controle, self.p.vue.lien.carte_finale)
            .is_none()
        {
            return;
        }
        let maintenant = self.poste.temps.get();
        if let Some(intervalles) = self
            .poste
            .journal
            .borrow()
            .as_ref()
            .unwrap()
            .lire(maintenant)
        {
            lire(p::Observation {
                patrimoine: self.p,
                bail: self.b,
                lot: self.lot,
                intervalles,
                maintenant,
                incident: None,
            })
        }
    }
    fn isoler(&mut self, l: remise::Liaison) {
        assert!(l == self.p.vue.lien);
        self.ferme = true
    }
}
fn page_cible() -> Mapping {
    traduction(1, 0x90000, 0x90000, Droits::LectureEcriture)
}
pub(super) fn passer(t: &mut Transport<'_>, cas: u32) -> bool {
    let (id, cr) = (0x15fc8086, 0x02000020); // identité fictive, aucun accès PCI
    let fs = [(SID, 0x020000), (STOCK, 0x010601)].map(|(rid, classe)| Fonction {
        adresse: adresse(rid),
        titulaire: Some(adresse(rid)),
        classe,
        pont: None,
    });
    // Le groupe à un SID est compatible avec un voisin autonome.
    // C'est la réservation du voisin qui interdit ici une racine neuve.
    assert_eq!(
        inventaire(&fs, false).unite_froide_singleton(adresse(SID), false),
        Ok((UNITE, 48))
    );
    let inv = inventaire(&fs, true);
    assert_eq!(
        inv.unite_froide_singleton(adresse(SID), false),
        Err(vtd::Refus::Reservation)
    );
    assert!(inv.perimetre_froid(adresse(SID)).is_err());
    let mut boot = [0; 32];
    boot[..16].copy_from_slice(&[1; 16]);
    let l = remise::Liaison {
        boot,
        carte_finale: [0; 32],
        generation: 1,
        titulaire: [3; 32],
        segment: 0,
        unite: UNITE,
        cible: SID,
        rtaddr: SERVICE[0],
        gsts: 0xc7000000,
        perimetre: [4; 32],
    };
    let consommateurs =
        [(SID, LOCAL.did), (STOCK, VOISIN.did)].map(|(sid, domaine)| remise::Consommateur {
            sid,
            alias: sid,
            domaine,
            contrat: [5; 32],
        });
    let patrimoine = p::Patrimoine {
        commutation_ram: None,
        vue: remise::Vue {
            lien: l,
            consommateurs: &consommateurs,
            irq: &[],
            reservations: &[(STOCK, page(0x31000))],
        },
        voisins: &[traduction(
            VOISIN.did,
            0x31000,
            0x31000,
            Droits::LectureEcriture,
        )],
        registres_bar: &[
            p::RegistresBar {
                adresse: adresse(SID),
                mots: &[LOCAL.bar as u32, 0, 0, 0, 0, 0],
            },
            p::RegistresBar {
                adresse: adresse(STOCK),
                mots: &[VOISIN.bar as u32, 0, 0, 0, 0, 0],
            },
        ],
        barres: &[LOCAL, VOISIN].map(|z| p::AffectationBar {
            adresse: adresse(if z.bar == LOCAL.bar { SID } else { STOCK }),
            pci: Plage {
                debut: z.bar,
                octets: 32768,
            },
        }),
        // Les deux décodeurs MMIO de cette maquette, sans translation.
        decodages: &[LOCAL.bar, VOISIN.bar].map(|cpu| p::Fenetre {
            pci: Plage {
                debut: cpu,
                octets: 32768,
            },
            cpu,
        }),
        protegees: &[
            page(0x400000),
            Plage {
                debut: SERVICE[0],
                octets: 16384,
            },
            Plage {
                debut: VOISIN.bar,
                octets: 32768,
            },
        ],
        routes: &[(STOCK, 6, VOISIN.vecteur)],
        stockage: [6; 32],
        garde: [7; 32],
    };
    let titre = p::Bail {
        source: adresse(SID),
        incarnation: 1,
        epoque: 1,
        titulaire: 1,
        demarrage: [1; 16],
        pci: (id, cr),
        service: SERVICE,
        bar: Plage {
            debut: LOCAL.bar,
            octets: 32768,
        },
        did: LOCAL.did,
        index: 5,
        vecteur: LOCAL.vecteur,
    };

    let lot = [page_cible()];
    let c = t.c;
    let mon = t.mon;
    let piece = produire(&inv, t, c, patrimoine, titre, &lot, &[], false);
    assert!(mon.retenue.get() && mon.voisin.get() == stock());
    log!(
        "RAM voisin=conserve perte={} dettes={:?}",
        mon.perdu.get() as u8,
        mon.dettes.get()
    );
    let Some(piece) = piece else { return false };
    assert!(t.termine);
    let mut lecture = t.appels.clone();
    if cas == 5 {
        lecture[0].1[0] ^= 1;
        log!("CONTRE CARTE")
    }
    let Some(piece) = piece.recouper_sorties(&lecture, SORTIES.load(SeqCst)) else {
        log!("DIVERGENCE");
        return false;
    };
    let mut p = patrimoine;
    p.vue.lien.carte_finale = t.brut;
    let mut dest = Ancien {
        p,
        b: titre,
        lot: &lot,
        poste: mon,
        rang: 0,
        reserve: false,
        ferme: false,
    };
    {
        let mut garde = inv
            .reprendre_cooperative_ram(piece, c, &mut dest, p, titre, &lot, &[], false)
            .ok()
            .expect("consumer");
        assert!(garde.verifier(titre, &lot).is_ok());
    }
    assert!(dest.ferme && dest.rang == 11 && mon.gel.get().is_none() && mon.observer());
    log!(
        "KERNEL garde=fermee etapes={} intervalles={}",
        dest.rang,
        mon.temps.get()
    );
    true
}
