// SPDX-License-Identifier: MIT
//! Banc exclusivement en mémoire. La continuité et la garde PHY sont des
//! hypothèses injectées. Aucun producteur Live, accès réseau ou accès NVM.
use super::*;
use crate::{
    modele::{Bus, Nic},
    support::{bail, carte, port_neuf, trame},
};
use ethernet_pci::{
    domaine::Sens,
    port::{Acquit, Completion, Cycle},
    registres,
    selection::Profil,
    silicium::{Lien, Rx},
};
use vtd::{
    Adresse, Domaine, Droits, Fonction, Inventaire, Mapping, Plage, Traduction,
    remise_plateforme::{self as remise, partage as p},
};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Panne {
    Aucune,
    Journal,
    Voisin,
    Commande,
    Phy,
    Ordre,
    Route,
    EnVol,
    Pret,
    Attente,
    Generation,
    Fin,
    Tx,
}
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
struct Ancien<'a> {
    p: p::Patrimoine<'a>,
    b: p::Bail,
    lot: &'a [Mapping],
    j: Vec<p::Intervalle>,
    borne: Cell<usize>,
    rang: usize,
    reserve: bool,
    ferme: bool,
    incident: &'a Cell<bool>,
    voisin: &'a Cell<bool>,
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
impl p::Surveillance for Ancien<'_> {
    fn observer(&self) -> Option<p::Observation<'_>> {
        let mut patrimoine = self.p;
        if self.voisin.get() {
            patrimoine.stockage = [9; 32]
        }
        let n = self.borne.get();
        self.borne.set(n + 1);
        Some(p::Observation {
            patrimoine,
            bail: self.b,
            lot: self.lot,
            intervalles: self.j.get(..n)?,
            maintenant: n as u64,
            incident: self.incident.get().then_some(1),
        })
    }
    fn isoler(&mut self, l: remise::Liaison) {
        assert_eq!(l, self.p.vue.lien);
        self.ferme = true
    }
}
impl ActiviteModele<Bail> for Gestion<'_> {
    fn ouvrir_modele(&mut self, b: &Bail) -> Option<()> {
        (*b == self.b).then_some(())?;
        self.simulation?.ouvrir(self.t)
    }
    fn echanger_modele(&mut self, b: &Bail) -> Option<()> {
        (*b == self.b).then_some(())?;
        let cible = self.identite();
        self.simulation?.echanger(cible, self.t, &mut self.file)
    }
    fn fermer_modele(&mut self, b: &Bail) -> Option<()> {
        (*b == self.b).then_some(())?;
        self.simulation?.fermer(self.t)
    }
}
struct Actif<'a> {
    profil: Profil,
    panne: Panne,
    controle: &'a dyn Fn(qi::Cible) -> bool,
    incident: &'a Cell<bool>,
    voisin: &'a Cell<bool>,
    bus: RefCell<Bus>,
    nic: RefCell<Nic>,
    cycle: RefCell<Option<Cycle>>,
    echanges: Cell<u64>,
}
fn sens(x: u8) -> Sens {
    match x {
        1 => Sens::Lire,
        2 => Sens::Ecrire,
        3 => Sens::DescripteurMixte,
        _ => panic!("droits du modèle"),
    }
}
fn traduit(s: Sens) -> Droits {
    match s {
        Sens::Lire => Droits::Lecture,
        Sens::Ecrire => Droits::Ecriture,
        Sens::DescripteurMixte => Droits::LectureEcriture,
    }
}
impl Simulation for Actif<'_> {
    fn verifier(&self, c: qi::Cible) -> Option<()> {
        (self.controle)(c).then_some(())
    }
    fn ouvrir(&self, t: &Table) -> Option<()> {
        let b = bail();
        let p = self.profil;
        let intel = p == Profil::I219Tgp;
        let mut bus = self.bus.borrow_mut();
        let mut nic = self.nic.borrow_mut();
        let mut pilote = port_neuf(p);
        carte(p)
            .correspond(p, bus.traductions().map(|(i, d)| (i, sens(d))))
            .ok()?;
        assert!(!bus.bme && t.cpu.get() && t.dma.get() && t.cfg.lire(4) == 0x80100402);
        for i in 0..10 {
            let w = pilote.configuration_anneaux(b, i).ok()??;
            nic.ecrire(w.offset, w.bits, w.valeur)
        }
        assert!(pilote.configuration_anneaux(b, 10).ok()?.is_none() && nic.bases_valides());
        let mut cycle = Cycle::prendre(pilote, b).ok()?;
        let lien = cycle
            .lien(b, [0, 0x24], if intel { 0x83 } else { 0xa800 })
            .ok()?;
        // Sondage. Aucun démasquage matériel de vecteur. Les trois champs
        // de moteurs portent sur les pages RAM que le vrai retrait relira.
        for i in 0..3 {
            let w = registres::moteurs(p, lien, i).ok()??;
            let o = usize::from(w.offset);
            t.bar.poser(o, (t.bar.lire(o) & !w.masque) | w.bits)
        }
        *self.cycle.borrow_mut() = Some(cycle);
        t.cfg.poser(4, 0x80100406);
        bus.bme = t.cfg.lire(4) & 4 != 0;
        for (a, d) in bus.traductions() {
            for droit in [1, 2] {
                assert_eq!(bus.dma(a, 4096, droit), d & droit != 0)
            }
        }
        assert!(!bus.dma(0x180000 - 1, 2, 1) && !bus.dma(0x31000, 1, 2));
        if self.panne == Panne::Commande {
            t.cfg.poser(4, 0x80100006)
        }
        Some(())
    }
    fn echanger(&self, cible: qi::Cible, t: &Table, file: &mut FileRx) -> Option<()> {
        let b = bail();
        let p = self.profil;
        let intel = p == Profil::I219Tgp;
        let mut bus = self.bus.borrow_mut();
        let mut nic = self.nic.borrow_mut();
        let mut cycle = self.cycle.borrow_mut();
        let c = cycle.as_mut()?;
        let mut tmp = [0; 1514];
        // Un tour entier, retour au premier descripteur, relecture des deux
        // types de complétion. Les comptes du gestionnaire suivent les dépôts.
        for i in 0..257u16 {
            self.verifier(cible)?;
            assert!(t.cpu.get() && bus.bme && t.cfg.lire(4) == 0x80100406);
            let seq = u64::from(i) + 1;
            let tx = trame(true, 1514, i);
            let d = c.emettre(b, 0, &tx, &mut tmp).ok()?;
            assert_eq!((d.index, d.serie), (i as u8, seq));
            let j = u64::from(d.index);
            bus.cpu(0x100000 + 2048 * j, &tmp);
            bus.cpu(0x1000 + 16 * j, &d.octets);
            let w = registres::producteur(p, true, d.index);
            nic.ecrire(w.offset, w.bits, w.valeur);
            assert_eq!(nic.transmettre(&mut bus), tx);
            self.verifier(cible)?;
            let r = c.preter_rx(b).ok()?;
            assert_eq!((r.index, r.serie), (d.index, seq));
            let stride = if intel { 16 } else { 8 };
            bus.cpu(0x2000 + stride * j, &r.octets[..stride as usize]);
            file.depots += 1;
            assert!(file.ouverts.insert(file.depots));
            let w = registres::producteur(p, false, r.index);
            nic.ecrire(w.offset, w.bits, w.valeur);
            let rx = trame(false, 1514, i);
            let retour = nic.injecter(&mut bus, &rx);
            let copie = bus.copie(0x200000 + 2048 * j, rx.len());
            assert_eq!(copie, rx);
            // Une transition de lien pendant TX ne solde rien. Le modèle
            // distingue lecture ICR, W1C et acquittement PHY supposé sur ALX.
            if i == 0 {
                nic.cause |= if intel { 4 } else { 1 << 12 }
            }
            let irq = c.signaler(b, seq, nic.icr()).ok()?;
            assert!(irq.tx && irq.rx && irq.lien == (i == 0));
            assert_eq!(c.etat().tx, [seq - 1, seq]);
            let fait = if intel {
                Acquit::LectureIcr
            } else {
                let mac = irq.acquitter?;
                nic.ecrire(0x1600, 32, mac);
                Acquit::Alx {
                    mac: Some(mac),
                    phy: irq.lien && self.panne != Panne::Phy,
                }
            };
            c.acquitter(
                b,
                if self.panne == Panne::Ordre {
                    seq + 1
                } else {
                    seq
                },
                fait,
            )
            .ok()?;
            assert_eq!(nic.cause, 0);
            if i == 0 {
                assert_eq!(c.etat().lien, Lien::Negociation);
                assert_eq!(c.lien(b, [4, 0], 0).ok()?, Lien::Coupe);
                assert!(c.emettre(b, 1, &tx, &mut tmp).is_err());
                c.lien(b, [0, 0x24], if intel { 0x83 } else { 0xa800 })
                    .ok()?;
            }
            let dd;
            let preuve = if intel {
                dd = bus.copie(0x1000 + 16 * j, 16).try_into().ok()?;
                Completion::Intel {
                    index: d.index,
                    serie: seq,
                    dd: &dd,
                }
            } else {
                Completion::Alx {
                    consommateur: nic.consommateur_alx(),
                    serie: seq,
                }
            };
            if self.panne == Panne::Tx && i == 256 {
                break;
            }
            assert_eq!(c.completer(b, preuve).ok()?, 1);
            assert_eq!(
                c.recevoir(b, r.index, seq, &retour, &copie).ok()?,
                Rx::Trame(rx.len())
            );
            file.retours += 1;
            assert!(file.ouverts.remove(&seq));
            self.echanges.set(seq)
        }
        if self.panne != Panne::Tx {
            assert_eq!(c.etat().tx, [257, 257]);
            assert_eq!(c.etat().rx, [257, 257]);
            let d = c.preter_rx(b).ok()?;
            assert_eq!(d.serie, 258);
            let stride = u64::from(d.longueur);
            bus.cpu(
                0x2000 + stride * u64::from(d.index),
                &d.octets[..stride as usize],
            );
            let w = registres::producteur(p, false, d.index);
            nic.ecrire(w.offset, w.bits, w.valeur);
            file.depots += 1;
            assert!(file.ouverts.insert(file.depots));
        }
        match self.panne {
            Panne::Journal => self.incident.set(true),
            Panne::Voisin => self.voisin.set(true),
            Panne::EnVol => bus.en_vol = 1,
            Panne::Pret => {
                file.emprunteurs.insert(258);
            }
            _ => (),
        }
        Some(())
    }
    fn sceller(&self) -> Option<[u64; 2]> {
        self.cycle.borrow_mut().take()?.sceller(bail())
    }
    fn fermer(&self, t: &Table) -> Option<()> {
        if t.cpu.get() || t.route.get() || t.cfg.lire(4) != 0x80100406 {
            return None;
        }
        t.cfg.poser(4, 0x80100402);
        self.bus.borrow_mut().bme = false;
        Some(())
    }
    fn destination(&self, drain: bool) -> u32 {
        u32::from(drain && self.panne == Panne::Route)
    }
    fn vide(&self) -> bool {
        let b = self.bus.borrow();
        !b.bme && b.en_vol == 0
    }
    fn isoler(&self, t: &Table) {
        // Coupure de modèle. Aucune compensation MMIO sur perte de garde.
        t.cpu.set(false);
        t.route.set(false);
        assert!(!self.bus.borrow_mut().retirer(false, false))
    }
}
fn parcours_actif(profil: Profil, mio: u64, panne: Panne) {
    let intel = profil == Profil::I219Tgp;
    let (id, cr, variante) = if intel {
        (0x15fc8086, 0x02000020, Variante::Tgp)
    } else {
        (0xe0a11969, 0x02000010, Variante::Alx)
    };
    let t = Table::neuve();
    let cle = bail();
    let b = Bail {
        boot: [
            u64::from_le_bytes(cle.boot[..8].try_into().unwrap()),
            u64::from_le_bytes(cle.boot[8..].try_into().unwrap()),
        ],
        ids: [cle.port, cle.owner, cle.channel, cle.incarnation, cle.epoch],
        profil: variante,
        phy: 0x12345001,
        taille: 32768,
    };
    let titres = [
        (0, id),
        (4, 0x80100402),
        (8, cr),
        (12, 0),
        (16, 0x8000),
        (52, 128),
        (128, 0x30001),
    ];
    for (o, v) in titres {
        t.cfg.poser(usize::from(o), v)
    }
    t.bar.poser(0x5f04, 4096);
    t.bar.poser(0xf00, 0x12340000);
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
    boot[..16].copy_from_slice(&cle.boot);
    let l = remise::Liaison {
        boot,
        carte_finale: [2; 32],
        generation: cle.epoch,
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
        protegees: &[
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
        incarnation: cle.incarnation,
        epoque: cle.epoch,
        titulaire: cle.owner,
        demarrage: cle.boot,
        pci: (id, cr),
        service: SERVICE,
        bar: Plage {
            debut: LOCAL.bar,
            octets: b.taille as u64,
        },
        did: LOCAL.did,
        index: 5,
        vecteur: LOCAL.vecteur,
    };
    // RAM clairsemée. Chaque page est distincte, non contiguë et bornée
    // par la taille annoncée. Au-delà de 4 Gio, les PA dépassent 32 bits.
    let haut = mio.checked_mul(1 << 20).unwrap();
    let pages: Vec<_> = carte(profil)
        .pages(profil)
        .unwrap()
        .enumerate()
        .map(|(i, (a, s))| traduction(LOCAL.did, a, haut - (2 * i as u64 + 1) * 4096, traduit(s)))
        .collect();
    assert_eq!(pages.len(), if intel { 258 } else { 259 });
    let bus = Bus::placer(intel, Some(haut)).unwrap();
    let observe: Vec<_> = bus
        .placement()
        .map(|(a, r, d)| traduction(LOCAL.did, a, r, traduit(sens(d))))
        .collect();
    assert_eq!(observe, pages);
    let incident = Cell::new(false);
    let voisin = Cell::new(false);
    use p::Passage::*;
    // Horloge logique du modèle. Chaque observation scelle un préfixe
    // de plus. L'épuisement de la fixture est un refus, même sans incident.
    let j = [PremierePage, RepriseEfi, SortieEfi, Recouvrement, Noyau]
        .into_iter()
        .chain(std::iter::repeat_n(Noyau, 700))
        .enumerate()
        .map(|(n, phase)| p::Intervalle {
            debut: n as u64,
            fin: n as u64 + 1,
            phase,
            lien: l,
            carte: l.carte_finale,
            garde: patrimoine.garde,
            pieces: [[(n % 250 + 1) as u8; 32]; 4],
        })
        .collect();
    let mut ancien = Ancien {
        p: patrimoine,
        b: titre,
        lot: &observe,
        j,
        borne: Cell::new(5),
        rang: 0,
        reserve: false,
        ferme: false,
        incident: &incident,
        voisin: &voisin,
    };
    let garde = RefCell::new(
        inv.reprendre_protegee(&mut ancien, patrimoine, titre, &pages, &[], false)
            .unwrap(),
    );
    let controle = |c: qi::Cible| {
        let attendu = p::Bail {
            source: Adresse {
                segment: c.segment,
                rid: c.sid,
            },
            incarnation: c.incarnation,
            epoque: c.epoque,
            titulaire: c.titulaire,
            demarrage: c.boot,
            pci: c.pci,
            service: c.service,
            bar: Plage {
                debut: t.cfg.lire(16) as u64,
                octets: b.taille as u64,
            },
            did: c.did,
            index: c.index,
            vecteur: c.vecteur,
        };
        c.unite == l.unite
            && t.lignes.get()[1] == Some(VOISIN)
            && garde.borrow_mut().verifier(attendu, &pages).is_ok()
    };
    let actif = Actif {
        profil,
        panne,
        controle: &controle,
        incident: &incident,
        voisin: &voisin,
        bus: RefCell::new(bus),
        nic: RefCell::new(Nic::nouveau(intel)),
        cycle: RefCell::new(None),
        echanges: Cell::new(0),
    };
    // Le matériel et les acquittements sont synthétiques. Le Port lit
    // uniquement les pages alignées du banc sous exclusion de ce fil.
    let mut port = unsafe {
        Port::lier(
            b,
            t.cfg.adresse(),
            t.bar.adresse(),
            32768,
            LOCAL.bar,
            id,
            cr,
            &titres,
        )
    }
    .unwrap();
    let (transition, _) = transition_initiale(&port).unwrap();
    port.appliquer(&b, Ordre::Prendre, Some(transition))
        .unwrap();
    assert!(t.irq.ouvrir());
    let cas = match panne {
        Panne::Attente => Cas::Delai(2),
        Panne::Generation => Cas::Generation,
        Panne::Fin => Cas::ApresSceau,
        _ => Cas::Bon,
    };
    let file = FileRx {
        pilote: None,
        annonce: None,
        depots: 0,
        retours: 0,
        emprunteurs: Default::default(),
        ouverts: Default::default(),
    };
    let regie = Gestion {
        simulation: Some(&actif),
        file,
        etape: 0,
        compteur: 10,
        irte_fermee: false,
        t: &t,
        b,
        cas,
    };
    let mut retenue = Retenue::lier(port, regie, Titre { b, lot: LOCAL });
    let mut perime = b;
    perime.ids[3] -= 1;
    assert!(matches!(retenue.cycle_modele(&perime), Err(Refus::Perime)));
    let fin = retenue.cycle_modele(&b);
    assert_eq!(t.lignes.get()[1], Some(VOISIN));
    assert!((0..1024).all(|i| t.temoin.lire(i * 4) == 0x195a));
    let mut bus = actif.bus.borrow_mut();
    assert_eq!(bus.interne, [0xd6; 512]);
    assert!(!bus.bme);
    if panne == Panne::Aucune {
        let rendu = fin.unwrap_or_else(|e| panic!("{profil:?} {e:?} {:?}", t.journal.borrow()));
        assert_eq!(actif.echanges.get(), 257);
        assert_eq!(t.irq.nombre(), 0);
        assert!(
            !t.cpu.get()
                && !t.dma.get()
                && !t.route.get()
                && !t.isole.get()
                && t.ferme.get()
                && t.purge.get()
        );
        assert_eq!(t.cfg.lire(4), 0x80100402);
        assert_eq!(t.bar.lire(0xf00), 0x12340000);
        garde.borrow_mut().verifier(titre, &pages).unwrap();
        assert!(bus.retirer(t.draine.get(), t.invalide.get() && t.irq_invalidee.get()));
        assert_eq!(bus.traductions().count(), 0);
        t.restituer(rendu, b);
        assert!(t.disponible(LOCAL));
        assert!(matches!(retenue.cycle_modele(&b), Err(Refus::DejaRendu)));
    } else {
        assert!(
            matches!(fin, Err(Refus::Quarantaine)),
            "{profil:?} {panne:?}"
        );
        assert!(retenue.en_quarantaine() && t.isole.get() && t.reserve() && !t.disponible(LOCAL));
        // Une réponse ultérieure, même favorable, ne rend pas le lot.
        assert!(!bus.retirer(true, true));
        assert_eq!(bus.quarantaine, pages.len());
        let journal = t.journal.borrow();
        match panne {
            Panne::Route => assert!(t.draine.get() && !journal.contains(&"retrait IRQ")),
            Panne::Fin => assert!(t.invalide.get() && t.irq.incident()),
            Panne::Pret | Panne::Tx => assert!(t.invalide.get() && journal.contains(&"profil")),
            Panne::EnVol => assert!(journal.contains(&"drainage") && !t.draine.get()),
            Panne::Attente => assert!(t.irq_invalidee.get() && !t.dma.get() && !t.invalide.get()),
            Panne::Generation => assert!(t.irq_invalidee.get() && t.dma.get()),
            Panne::Commande | Panne::Phy | Panne::Ordre => assert_eq!(actif.echanges.get(), 0),
            Panne::Journal | Panne::Voisin => {
                assert!(actif.echanges.get() == 257 && !journal.contains(&"CPU"))
            }
            Panne::Aucune => unreachable!(),
        }
        assert_eq!(bus.traductions().count(), pages.len());
        assert!(retenue.interdit(&b));
        assert!(matches!(retenue.retirer(&b), Err(Refus::Quarantaine)));
    }
    println!(
        "{profil:?} {mio} MiB {panne:?} paires={} pages={} retenues={}",
        actif.echanges.get(),
        pages.len(),
        bus.quarantaine
    );
    drop(bus);
    drop(retenue);
    drop(garde);
    // Même après restitution du seul lot, aucun transfert de racine.
    assert!(ancien.reserve && ancien.ferme && ancien.rang == 11);
}
#[test]
fn deux_profils_six_hauteurs_et_quarantaines() {
    for p in [Profil::I219Tgp, Profil::AlxB0] {
        for mio in [384, 4096, 16384, 32768, 65536, 131072] {
            parcours_actif(p, mio, Panne::Aucune)
        }
        for panne in [
            Panne::Journal,
            Panne::Voisin,
            Panne::Commande,
            Panne::Ordre,
            Panne::Route,
            Panne::EnVol,
            Panne::Pret,
            Panne::Attente,
            Panne::Generation,
            Panne::Fin,
            Panne::Tx,
        ] {
            parcours_actif(p, 384, panne)
        }
    }
    parcours_actif(Profil::AlxB0, 384, Panne::Phy)
}
#[test]
fn geometries_et_causes_incompletes() {
    for p in [Profil::I219Tgp, Profil::AlxB0] {
        for taille in [0, 4096, 4097, 1 << 20] {
            assert!(Bus::placer(p == Profil::I219Tgp, Some(taille)).is_none())
        }
        let m = carte(p);
        let v: Vec<_> = m.pages(p).unwrap().collect();
        for i in 0..v.len() {
            let mut faux = v.clone();
            faux.remove(i);
            assert!(m.correspond(p, faux).is_err());
            let mut faux = v.clone();
            faux[i].1 = if faux[i].1 == Sens::Lire {
                Sens::Ecrire
            } else {
                Sens::Lire
            };
            assert!(m.correspond(p, faux).is_err());
        }
        assert!(m.correspond(p, v.iter().copied().chain([v[0]])).is_err());
        let mut m2 = m;
        m2.donnees_rx.base = m.tx.base;
        assert!(m2.pages(p).is_err());
        m2 = m;
        m2.donnees_rx.base = u64::MAX - 4095;
        assert!(m2.pages(p).is_err());
        if let Some(mut r) = m.retours {
            r.base += 1 << 32;
            m2 = m;
            m2.retours = Some(r);
            assert!(m2.pages(p).is_err())
        }
        let b = bail();
        let mut c = Cycle::prendre(crate::support::port(p), b).unwrap();
        let mut autre = b;
        autre.epoch += 1;
        assert!(c.signaler(autre, 1, 1).is_err());
        c.signaler(b, 1, 0).unwrap();
        assert!(c.preter_rx(b).is_err());
        assert!(c.sceller(b).is_none());
        let mut c = Cycle::prendre(crate::support::port(p), b).unwrap();
        c.signaler(b, 1, 0).unwrap();
        assert!(c.signaler(b, 1, 0).is_err());
        assert!(c.sceller(b).is_none());
        let mut c = Cycle::prendre(crate::support::port(p), b).unwrap();
        let faux = if p == Profil::I219Tgp {
            Completion::Alx {
                consommateur: 0,
                serie: 1,
            }
        } else {
            Completion::Intel {
                index: 0,
                serie: 1,
                dd: &[0; 16],
            }
        };
        assert!(c.completer(b, faux).is_err());
        assert!(c.sceller(b).is_none());
    }
}
