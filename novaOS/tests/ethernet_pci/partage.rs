// SPDX-License-Identifier: MIT
//! Banc exclusivement en mémoire. Les capteurs couvrent seulement les événements
//! du modèle. Aucun producteur Live, accès réseau ou accès NVM.
#[path = "voisin_oem.rs"]
mod voisin_oem;
use voisin_oem::{CasStockage, SondeStockage};
#[path = "cooperation.rs"]
mod cooperation;
#[path = "files7.rs"]
mod files7;
#[path = "media.rs"]
mod media;
#[path = "production.rs"]
mod production;
use super::*;
use crate::{
    modele::{Bus, Nic},
    support::{bail, carte, trame},
};
use ethernet_pci::{
    domaine::Sens,
    port::{Acquit, Completion, Cycle},
    registres,
    selection::Profil,
    silicium::{Lien, Rx},
};
#[test]
fn preparation_avant_armement_et_sondage_du_lot() {
    use ethernet_pci::phy::Instantane;
    for (p,resolu) in [(Profil::I219Tgp,0x83),(Profil::AlxB0,0xa800)] {
        let image=Instantane([0x1234,0x5670,0,0x24,0x1000,0x1e1,0x41e1,0x200,0x3800,
            resolu,0x1234,0x5670,0x24]);
        let id=0x12345670;
        let lien=Lien::Actif{mbits:1000,duplex:true};
        assert_eq!(image.interpreter(p,id),Some(lien));
        for position in 0..13 {
            let mut absent=image;
            absent.0[position]=u32::MAX;
            assert_eq!(absent.interpreter(p,id),None);
        }
        let mut faute=image;
        faute.0[2]=0x10;
        assert_eq!(faute.interpreter(p,id),None);
        assert_eq!(image.interpreter(p,id+1),None);
        let attendus:&[(u16,u32,u32)]=if p==Profil::AlxB0 {&[(0x1480,0x0630fcef,0x201ce0)]}
            else {&[(0x5008,0x8000,0x8000),(0x100,u32::MAX,0x04000000),(0x400,u32::MAX,0x400f8)]};
        for (i,&(offset,masque,bits)) in attendus.iter().enumerate() {
            let c=registres::preparation_mac(p,lien,i).unwrap().unwrap();
            assert_eq!((c.offset,c.masque,c.bits),(offset,masque,bits));
        }
        assert_eq!(registres::preparation_mac(p,lien,attendus.len()),Ok(None));
    }
}

use media::{Dialogue, Media};
use production::Poste;
use vtd::{
    Adresse, Domaine, Droits, Fonction, Inventaire, Mapping, Plage, Traduction,
    remise_plateforme::{self as remise, partage as p},
};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum Panne {
    Prise(DefautPrise),
    SansGardeAnneaux,
    SansTitreAnneaux,
    AncienPlan,
    LargeurAnneau,
    OrdreAnneaux,
    AdresseVoisine,
    DernierMot,
    PerteGardeAnneaux,
    EcritureIncertaine,
    LectureAnneau,
    DeriveAnneaux,
    SansCharge,
    ChargeEtrangere,
    PerteReponse,
    Aucune,
    OrigineInconnue,
    CaseAbsente,
    ViergeModifiee,
    Intervalle,
    PretExterne,
    AncienneFin,
    TourTx,
    TourRx,
    DoubleFin,
    PertePilote,
    CauseFinale,
    LectureAbsente,
    RetourModifie,
    QueueModifiee,
    TardApresSolde,
    TardApresRetour,
    RrdAncien,
    Journal,
    Feuille,
    Racine,
    Irte,
    Exclusion,
    MdioDelai,
    MdioEcho,
    MdioAncien,
    MdioRupture,
    Identite,
    Drain,
    DrainTardif,
    SansIrq,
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
    poste: &'a Poste,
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
impl p::Surveillance for Ancien<'_> {
    fn consulter(&self, lire: impl FnOnce(p::Observation<'_>)) {
        if !self.poste.correspond(self.p, self.b, self.lot) {
            return;
        }
        self.poste.fournir(|intervalles, maintenant| {
            lire(p::Observation {
                patrimoine: self.p,
                bail: self.b,
                lot: self.lot,
                intervalles,
                maintenant,
                incident: None,
            })
        })
    }
    fn isoler(&mut self, l: remise::Liaison) {
        assert_eq!(l, self.p.vue.lien);
        self.ferme = true
    }
}
impl ActiviteModele<Bail> for Gestion<'_> {
    fn preparer_modele(
        &mut self,
        b: &Bail,
        transmettre: &mut dyn FnMut(
            &mut Self,
            &dyn CanalAnneaux<qi::Cible>,
            qi::Cible,
            PlanAnneaux,
        ) -> Option<()>,
    ) -> Option<()> {
        (*b == self.b).then_some(())?;
        let s = self.simulation?;
        let cible = self.identite();
        s.proposer(*b, cible, &mut |source, plan| {
            transmettre(self, s, source, plan).is_some()
        })
    }
    fn ouvrir_modele(&mut self, b: &Bail) -> Option<()> {
        (*b == self.b).then_some(())?;
        self.simulation?.ouvrir(self.t, self.identite())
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
    vues: Cell<usize>,
    cle: ethernet_v1::Binding,
    ancien: Option<qi::Cible>,
    trafic: Trafic,
    observations: RefCell<Option<files7::Observation>>,
    poste: &'a Poste,
    media: RefCell<Media>,
    profil: Profil,
    panne: Panne,
    controle: &'a dyn Fn(qi::Cible) -> bool,
    stockage: &'a dyn Fn(bool) -> Option<()>,
    bus: RefCell<Bus>,
    nic: RefCell<Nic>,
    pilote: RefCell<Option<ethernet_pci::port::Port>>,
    ecrits: Cell<usize>,
    relus: Cell<usize>,
    charges: Cell<usize>,
    arme: Cell<bool>,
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
impl CanalAnneaux<qi::Cible> for Actif<'_> {
    fn bases(&self, c: qi::Cible) -> Option<Bases> {
        if self.panne == Panne::SansTitreAnneaux || !self.lie(c) {
            return None;
        }
        let bus = self.bus.borrow();
        if bus.bme || bus.en_vol != 0 || bus.rang_anneaux()? != 0 {
            return None;
        }
        // Le patrimoine et ses traductions complètes sont vérifiés par la
        // garde du courtier. Dériver les IOVA des pages du lot, sans utiliser
        // la proposition du port. Ordre des rôles du profil RAM à une file.
        let mut pages = bus.traductions();
        let mut page = |d| {
            let (a, droits) = pages.next()?;
            (droits == d).then_some(a)
        };
        let intel = self.profil == Profil::I219Tgp;
        let droit = if intel { 3 } else { 1 };
        let tx = page(droit)?;
        let rx = page(droit)?;
        let retour = if intel { None } else { Some(page(2)?) };
        Some(Bases { tx, rx, retour })
    }
    fn deposer(&self, c: qi::Cible, m: MotAnneau) -> Option<()> {
        self.bases(c)?;
        let n = self.ecrits.get() + 1;
        self.ecrits.set(n);
        let mut nic = self.nic.borrow_mut();
        println!("DEPOT {:04x} {} {:08x}", m.0, m.1, m.2);
        if !(self.panne == Panne::SansCharge && n == 10) {
            nic.ecrire(m.0, m.1, m.2);
        }
        match (self.panne, n) {
            (Panne::PerteGardeAnneaux, 3) => self.poste.incident(Panne::Journal),
            (Panne::EcritureIncertaine, 4) => return None,
            (Panne::DeriveAnneaux, 5) => nic.ecrire(
                if self.profil == Profil::I219Tgp {
                    0x3800
                } else {
                    0x1580
                },
                32,
                0,
            ),
            _ => (),
        }
        Some(())
    }
    fn observer(&self, c: qi::Cible, o: u16) -> Option<u32> {
        self.bases(c)?;
        self.relus.set(self.relus.get() + 1);
        if self.panne == Panne::LectureAnneau && self.ecrits.get() == 2 {
            println!("RELU {o:04x} absent");
            return None;
        }
        let v = self.nic.borrow().configuration_lue(o)?;
        println!("RELU {o:04x} {v:08x}");
        Some(v)
    }
    fn charge_alx(&self, c: qi::Cible) -> Option<[u32; 9]> {
        self.bases(c)?;
        self.charges.set(self.charges.get() + 1);
        let Some(mut image) = self.nic.borrow().charge_alx() else {
            println!("CHARGE absente");
            return None;
        };
        if self.panne == Panne::ChargeEtrangere {
            image[1] ^= 4096
        }
        println!("CHARGE {image:?}");
        Some(image)
    }
}
impl Actif<'_> {
    fn lie(&self, c: qi::Cible) -> bool {
        let k = self.cle;
        (c.boot, c.titulaire, c.incarnation, c.epoque) == (k.boot, k.owner, k.incarnation, k.epoch)
    }
}
impl Simulation for Actif<'_> {
    fn dettes(&self) -> Option<BilanFiles> {
        Some(self.observations.borrow().as_ref()?.etat())
    }
    fn bilan_files(&self, c: qi::Cible, s: Solde) -> Option<ConstatFiles> {
        let mut obs = self.observations.borrow_mut();
        let obs = obs.as_mut()?;
        if obs.lectures == 0 {
            match self.panne {
                Panne::CaseAbsente => obs.omettre_case(),
                Panne::ViergeModifiee => self.bus.borrow_mut().cpu(0x1ff0, &[1]),
                Panne::Intervalle => {
                    // Les octets finaux sont identiques. Deux écritures
                    // supplémentaires interdisent pourtant le retour.
                    let mut b = self.bus.borrow_mut();
                    b.cpu(0x1ff0, &[1]);
                    b.cpu(0x1ff0, &[0]);
                }
                Panne::LectureAbsente => return None,
                Panne::CauseFinale => self.nic.borrow_mut().cause = 1,
                Panne::RetourModifie => self.bus.borrow_mut().cpu(
                    if self.profil == Profil::I219Tgp {
                        0x2008
                    } else {
                        0x300f
                    },
                    &[128],
                ),
                Panne::QueueModifiee => {
                    let (o, w) = if self.profil == Profil::I219Tgp {
                        (0x3818, 32)
                    } else {
                        (0x15f2, 16)
                    };
                    self.nic.borrow_mut().ecrire(o, w, 0)
                }
                _ => (),
            }
        }
        if matches!(
            (self.panne, obs.lectures),
            (Panne::TardApresSolde, 2) | (Panne::TardApresRetour, 3)
        ) {
            self.nic.borrow_mut().cause = if self.profil == Profil::I219Tgp {
                1
            } else {
                0x8000
            }
        }
        obs.bilan(c, &self.bus.borrow(), &self.nic.borrow(), s)
    }
    fn verifier(&self, c: qi::Cible) -> Option<()> {
        (self.controle)(c).then_some(())
    }
    fn borne_stockage(&self, finale: bool) -> Option<()> {
        (self.stockage)(finale)
    }
    fn proposer(
        &self,
        titre: Bail,
        cible: qi::Cible,
        envoyer: &mut dyn FnMut(qi::Cible, PlanAnneaux) -> bool,
    ) -> Option<()> {
        let b = self.cle;
        let p = self.profil;
        if !self.lie(cible)
            || titre.ids != [b.port, b.owner, b.channel, b.incarnation, b.epoch]
            || self.pilote.borrow().is_some()
        {
            return None;
        }
        *self.observations.borrow_mut() = Some(files7::Observation::neuve(cible));
        let mut pilote = ethernet_pci::port::Port::ouvrir(
            p,
            b,
            carte(p),
            crate::support::LOCAL,
            crate::support::PAIR,
            0x88b5,
        )
        .ok()?;
        {
            let bus = self.bus.borrow();
            carte(p)
                .correspond(p, bus.traductions().map(|(i, d)| (i, sens(d))))
                .ok()?;
            if bus.bme
                || bus.en_vol != 0
                || !bus
                    .traductions()
                    .all(|(a, _)| bus.copie(a, 4096) == [0; 4096])
            {
                return None;
            }
        }
        let resultat = pilote.soumettre_anneaux(b, |lot| {
            let mut source = cible;
            let mut plan = lot.map(|w| (w.offset, w.bits, w.valeur));
            match self.panne {
                Panne::AncienPlan => source.incarnation -= 1,
                Panne::LargeurAnneau => plan[9].1 = 16,
                Panne::OrdreAnneaux => plan.swap(0, 1),
                Panne::AdresseVoisine => {
                    plan[if p == Profil::I219Tgp { 0 } else { 1 }].2 = VOISIN.bar as u32
                }
                Panne::DernierMot => plan[9].2 ^= 1,
                _ => (),
            }
            if self.panne == Panne::SansGardeAnneaux {
                self.poste.incident(Panne::Journal);
            }
            let recu = envoyer(source, plan);
            if self.panne == Panne::PerteReponse {
                assert!(recu);
                return false;
            }
            recu
        });
        if resultat.is_err() {
            // Aucun second transport ni repli par étapes après incertitude.
            assert!(
                pilote
                    .soumettre_anneaux(b, |_| panic!("second dépôt"))
                    .is_err()
            );
            assert!(pilote.configuration_anneaux(b, 0).is_err());
            return None;
        }
        *self.pilote.borrow_mut() = Some(pilote);
        Some(())
    }
    fn ouvrir(&self, t: &Table, cible: qi::Cible) -> Option<()> {
        let b = self.cle;
        let p = self.profil;
        let intel = p == Profil::I219Tgp;
        let pilote = self.pilote.borrow_mut().take()?;
        let mut bus = self.bus.borrow_mut();
        let nic = self.nic.borrow();
        assert!(!bus.bme && t.cpu.get() && t.dma.get() && t.cfg.lire(4) == 0x80100402);
        if !nic.bases_valides() {
            return None;
        }
        if self.panne == Panne::OrigineInconnue {
            // Le contenu nul seul ne suffit pas à établir l'origine.
            bus.cpu(0x1000, &[0]);
        }
        self.observations
            .borrow_mut()
            .as_mut()?
            .initialiser(&bus, &nic)?;
        let mut cycle = Cycle::prendre(pilote, b).ok()?;
        if intel {
            t.bar.poser(8, 0x83)
        }
        let lien = cycle
            .sonder(
                b,
                0x12345001,
                &mut Dialogue {
                    actif: self,
                    t,
                    cible,
                },
            )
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
        self.arme.set(bus.bme);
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
        let b = self.cle;
        let p = self.profil;
        let intel = p == Profil::I219Tgp;
        let mut bus = self.bus.borrow_mut();
        let mut nic = self.nic.borrow_mut();
        let mut mesures = self.observations.borrow_mut();
        let obs = mesures.as_mut()?;
        let mut cycle = self.cycle.borrow_mut();
        let c = cycle.as_mut()?;
        let mut tmp = [0; 1514];
        // Un préfixe apparié, puis la fin indépendante du sens le plus long.
        let Trafic {
            tx: nt,
            rx: nr,
            pret,
        } = self.trafic;
        let total = nt.max(nr);
        for i in 0..total {
            self.verifier(cible)?;
            assert!(t.cpu.get() && bus.bme && t.cfg.lire(4) == 0x80100406);
            let seq = u64::from(i) + 1;
            let index = i as u8;
            let j = u64::from(index);
            let envoi = i < nt;
            let reception = i < nr;
            if envoi {
                let tx = trame(true, 1514, i);
                let d = c.emettre(b, 0, &tx, &mut tmp).ok()?;
                assert_eq!((d.index, d.serie), (i as u8, seq));

                bus.cpu(0x100000 + 2048 * j, &tmp);
                bus.cpu(0x1000 + 16 * j, &d.octets);
                obs.tx(&bus, seq, d.index)?;
                let w = registres::producteur(p, true, d.index);
                nic.ecrire(w.offset, w.bits, w.valeur);
                assert_eq!(nic.transmettre(&mut *bus), tx);
                obs.emis(&bus, index)?;
            }
            self.verifier(cible)?;
            if reception {
                let r = c.preter_rx(b).ok()?;
                assert_eq!((r.index, r.serie), (index, seq));
                let stride = if intel { 16 } else { 8 };
                bus.cpu(0x2000 + stride * j, &r.octets[..stride as usize]);
                file.depots += 1;
                assert!(file.ouverts.insert(file.depots));
                if i == 256 && self.panne == Panne::RrdAncien {
                    assert!(!intel && j == 0);
                    // Retour ancien marqué valide avant la nouvelle sonnette RX.
                    assert_eq!(bus.copie(0x3000, 16), vec![0; 16]);
                    bus.cpu(0x300f, &[128]);
                }
                obs.rx(&bus, seq, r.index)?;
                let w = registres::producteur(p, false, r.index);
                nic.ecrire(w.offset, w.bits, w.valeur);
            }
            if envoi && reception {
                obs.plein()?;
            }
            if i == 0 || i == 256 || i == 512 {
                obs.ligne("engagement", &nic);
            }
            if self.panne == Panne::PertePilote && i == 256 {
                // Arrêt injecté dans le modèle après dépôt des deux dettes.
                cycle.take();
                return None;
            }
            let recue = if reception {
                let rx = trame(false, 1514, i);
                let retour = nic.injecter(&mut *bus, &rx);
                let copie = bus.copie(0x200000 + 2048 * j, rx.len());
                assert_eq!(copie, rx);
                Some((retour, copie))
            } else {
                None
            };
            // Une transition de lien pendant TX ne solde rien. Le modèle
            // distingue lecture ICR, W1C et lecture destructive du PHY simulé.
            if i == 0 {
                nic.cause |= if intel { 4 } else { 1 << 12 }
            }
            let cause = nic.cause;
            let irq = if !intel && i == 0 {
                // Une seule notification contractuelle du modèle. La route
                // provient de la table installée. Les autres tours sondent.
                c.attendre_alx(b, 10, 12).ok()?;
                assert_eq!(c.reception_alx(b, 10, None).unwrap(), None);
                assert_eq!(self.poste.destination(STOCK, 5), None);
                assert_eq!(self.poste.destination(SID, 5), Some((0, LOCAL.vecteur)));
                if self.panne == Panne::SansIrq {
                    assert!(nic.cause != 0);
                    assert_eq!(c.reception_alx(b, 11, None).unwrap(), None);
                    assert!(c.reception_alx(b, 12, None).is_err());
                    assert_eq!(c.etat().tx, [0, 1]);
                    assert!(c.signaler(b, seq, nic.icr()).is_err());
                    return None;
                }
                c.reception_alx(b, 11, Some((seq, nic.icr()))).ok()??
            } else {
                c.signaler(b, seq, nic.icr()).ok()?
            };
            assert_eq!((irq.tx, irq.rx, irq.lien), (envoi, reception, i == 0));
            if envoi {
                assert_eq!(c.etat().tx, [seq - 1, seq]);
            }
            let n = if self.panne == Panne::Ordre {
                seq + 1
            } else {
                seq
            };
            if intel {
                c.acquitter(b, n, Acquit::LectureIcr).ok()?;
            } else {
                let mac = irq.acquitter?;
                nic.ecrire(0x1600, 32, mac);
                if irq.lien {
                    self.media.borrow_mut().transition();
                    c.acquitter_lien_alx(
                        b,
                        n,
                        mac,
                        0x12345001,
                        &mut Dialogue {
                            actif: self,
                            t,
                            cible,
                        },
                    )
                    .ok()?;
                } else {
                    c.acquitter(
                        b,
                        n,
                        Acquit::Alx {
                            mac: Some(mac),
                            phy: false,
                        },
                    )
                    .ok()?
                }
            }
            assert_eq!(nic.cause, 0);
            obs.cause(seq, cause, !intel && i == 0, envoi, reception)?;
            if i == 0 {
                assert_eq!(c.etat().lien, Lien::Negociation);
                self.media.borrow_mut().couper(true);
                let mut canal = Dialogue {
                    actif: self,
                    t,
                    cible,
                };
                assert_eq!(c.sonder(b, 0x12345001, &mut canal).ok()?, Lien::Coupe);
                assert!(c.emettre(b, 1, &trame(true, 1514, i), &mut tmp).is_err());
                self.media.borrow_mut().couper(false);
                assert_eq!(
                    c.sonder(b, 0x12345001, &mut canal).ok()?,
                    Lien::Actif {
                        mbits: 1000,
                        duplex: true
                    }
                );
            }
            if self.panne == Panne::Tx && i == 256 {
                break;
            }
            obs.constater(&bus, &nic, seq, index, self.panne, self.ancien)?;
            if envoi {
                let dd;
                let preuve = if intel {
                    dd = bus.copie(0x1000 + 16 * j, 16).try_into().ok()?;
                    Completion::Intel {
                        index,
                        serie: seq,
                        dd: &dd,
                    }
                } else {
                    Completion::Alx {
                        consommateur: nic.consommateur_alx(),
                        serie: seq,
                    }
                };
                assert_eq!(c.completer(b, preuve).ok()?, 1);
            }
            if let Some((retour, copie)) = recue {
                assert_eq!(
                    c.recevoir(b, index, seq, &retour, &copie).ok()?,
                    Rx::Trame(copie.len())
                );
                file.retours += 1;
                assert!(file.ouverts.remove(&seq));
                self.echanges.set(seq)
            }
            obs.solder(&mut bus, seq, index)?;
        }
        if self.panne != Panne::Tx {
            assert_eq!(c.etat().tx, [u64::from(nt); 2]);
            assert_eq!(c.etat().rx, [u64::from(nr); 2]);
            if pret {
                let d = c.preter_rx(b).ok()?;
                assert_eq!(d.serie, u64::from(nr) + 1);
                let stride = u64::from(d.longueur);
                bus.cpu(
                    0x2000 + stride * u64::from(d.index),
                    &d.octets[..stride as usize],
                );
                obs.rx(&bus, d.serie, d.index)?;
                let w = registres::producteur(p, false, d.index);
                nic.ecrire(w.offset, w.bits, w.valeur);
                file.depots += 1;
                assert!(file.ouverts.insert(file.depots));
            }
        }
        if self.panne == Panne::PretExterne {
            file.emprunteurs.insert(file.depots);
        }
        match self.panne {
            Panne::Journal
            | Panne::Voisin
            | Panne::Feuille
            | Panne::Irte
            | Panne::Racine
            | Panne::Exclusion => self.poste.incident(self.panne),
            Panne::EnVol => bus.en_vol = 1,
            Panne::Pret => {
                file.emprunteurs.insert(258);
            }
            _ => (),
        }
        Some(())
    }
    fn sceller(&self) -> Option<[u64; 2]> {
        self.observations
            .borrow()
            .as_ref()?
            .ligne("revocation", &self.nic.borrow());
        self.cycle.borrow_mut().take()?.sceller(self.cle)
    }
    fn fermer(&self, t: &Table) -> Option<()> {
        if t.cpu.get() || t.route.get() || t.cfg.lire(4) != 0x80100406 {
            return None;
        }
        t.cfg.poser(4, 0x80100402);
        self.bus.borrow_mut().bme = false;
        Some(())
    }
    fn installation(&self) -> Option<(Option<u32>, bool)> {
        let (mut d, present) = self.poste.vue()?;
        // Perturbation du transport de l'observation, sans mutation de
        // l'IRTE. La deuxième vue doit contredire le premier destinataire.
        if self.panne == Panne::Prise(DefautPrise::Destination)
            || (self.panne == Panne::Prise(DefautPrise::DestinationRetrait)
                && self.vues.get() != usize::MAX)
        {
            let n = self.vues.get().checked_add(1)?;
            self.vues.set(n);
            if n == 2 {
                d = Some(d? ^ 1);
            }
        }
        Some((d, present))
    }
    fn retirer_route(&self) -> Option<()> {
        self.poste.retirer_route()
    }
    fn retirer_dma(&self) -> Option<()> {
        self.poste.retirer_dma()
    }
    fn repos(&self, t: &Table) -> Option<ReposActif> {
        self.repos_lu(t)
    }
    fn effet(&self, t: &Table, drain: bool) {
        if drain && self.panne == Panne::Route {
            self.poste.incident(self.panne)
        }
        if self.panne == Panne::Drain && !drain || self.panne == Panne::DrainTardif && drain {
            if self.profil == Profil::I219Tgp {
                t.cfg.poser(0xe4, 0x100)
            } else {
                t.bar.poser(0x1410, 8)
            }
        }
    }
    fn vide(&self) -> bool {
        let b = self.bus.borrow();
        !b.bme && b.en_vol == 0
    }
    fn isoler(&self, t: &Table) {
        if let Some(obs) = self.observations.borrow().as_ref() {
            obs.ligne("isolement", &self.nic.borrow())
        }
        // Coupure de modèle. Aucune compensation MMIO sur perte de garde.
        t.cpu.set(false);
        t.route.set(false);
        self.bus.borrow_mut().isoler()
    }
}
fn parcours_actif(profil: Profil, mio: u64, panne: Panne) {
    parcours(profil, mio, panne, None)
}

fn parcours(profil: Profil, mio: u64, panne: Panne, cooperation: Option<cooperation::Cas>) {
    sequence(profil, mio, panne, cooperation, None, Trafic::paires(257))
}
#[derive(Clone, Copy, Debug)]
struct Trafic {
    tx: u16,
    rx: u16,
    pret: bool,
}
impl Trafic {
    fn paires(n: u16) -> Self {
        Self {
            tx: n,
            rx: n,
            pret: true,
        }
    }
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
enum DefautPrise {
    Absente,
    Demarrage,
    Perimetre,
    Carte,
    Generation,
    Incarnation,
    Barre,
    Page,
    Route,
    DrainageIrq,
    ScellementSansIrq,
    Destination,
    DestinationRetrait,
    PerteAvantOrdre,
    PerteApresOrdre,
}

struct Reprise {
    pages: Option<crate::modele::Reserve>,
    adresses: Vec<(u64, usize)>,
    ancien: Option<qi::Cible>,
}
fn sequence(
    profil: Profil,
    mio: u64,
    panne: Panne,
    cooperation: Option<cooperation::Cas>,
    reprise: Option<&mut Reprise>,
    trafic: Trafic,
) {
    sequence_stockage(profil, mio, panne, cooperation, reprise, trafic, None)
}

fn sequence_stockage(
    profil: Profil,
    mio: u64,
    panne: Panne,
    cooperation: Option<cooperation::Cas>,
    mut reprise: Option<&mut Reprise>,
    trafic: Trafic,
    stockage: Option<CasStockage>,
) {
    let intel = profil == Profil::I219Tgp;
    let (id, cr, variante) = if intel {
        (0x15fc8086, 0x02000020, Variante::Tgp)
    } else {
        (0xe0a11969, 0x02000010, Variante::Alx)
    };
    let t = Table::neuve();
    let precedent = reprise.as_ref().and_then(|r| r.ancien);
    let mut cle = bail();
    if let Some(k) = precedent {
        cle.incarnation = k.incarnation.checked_add(1).unwrap();
        cle.epoch = k.epoque.checked_add(1).unwrap();
    }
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
    let classe_stockage = if stockage.is_some() && intel {
        0x010802
    } else {
        0x010601
    };
    let fs = [(SID, 0x020000), (STOCK, classe_stockage)].map(|(rid, classe)| Fonction {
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
            production::RESERVE,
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
    let mut bus = if precedent.is_some() {
        let r = reprise.as_mut().unwrap();
        let bus = Bus::avec_pages(intel, haut, r.pages.take().unwrap())
            .ok()
            .unwrap();
        assert_eq!(bus.allocations(), r.adresses);
        assert!(
            bus.traductions()
                .all(|(a, _)| bus.copie(a, 4096) == [0; 4096])
        );
        bus
    } else {
        Bus::placer(intel, Some(haut)).unwrap()
    };
    let observe: Vec<_> = bus
        .placement()
        .map(|(a, r, d)| traduction(LOCAL.did, a, r, traduit(sens(d))))
        .collect();
    assert_eq!(observe, pages);
    // Le producteur ignore la carte finale attendue par le consommateur.
    let poste = Poste::nouveau(
        remise::Liaison {
            carte_finale: [0; 32],
            ..l
        },
        patrimoine.garde,
        &pages,
    );
    let mut ancien = Ancien {
        p: patrimoine,
        b: titre,
        lot: &observe,
        poste: &poste,
        rang: 0,
        reserve: false,
        ferme: false,
    };
    enum Origine<'a, P: p::Surveillance> {
        Historique(p::Protegee<'a, P>),
        Cooperative(p::GardeRam<'a, P>),
    }
    impl<P: p::Surveillance> Origine<'_, P> {
        fn verifier(
            &mut self,
            lien: Option<remise::Liaison>,
            b: p::Bail,
            lot: &[Mapping],
        ) -> core::result::Result<(), vtd::Refus> {
            match self {
                Self::Historique(g) => g.verifier_pour(lien, b, lot),
                Self::Cooperative(g) => g.verifier_pour(lien, b, lot),
            }
        }
    }
    let secteur = std::array::from_fn(|i| 0x195au32.to_le_bytes()[i % 4]);
    let sonde = SondeStockage::nouvelle(&poste, &t, l, &fs[1], titre, intel, &secteur, stockage);
    let garde = RefCell::new(if let Some(cas) = cooperation {
        let Some(preuve) = cooperation::relever(cas, &poste, &inv, patrimoine, titre, &pages)
        else {
            assert!(!ancien.reserve && ancien.rang == 0 && poste.retenue.get());
            poste.verifier_parc();
            return;
        };
        match cooperation::consommer(cas, preuve, &inv, &mut ancien, patrimoine, titre, &pages) {
            Some(g) => Origine::Cooperative(g),
            None => {
                assert!(poste.retenue.get());
                poste.verifier_parc();
                return;
            }
        }
    } else {
        if stockage.is_some() {
            sonde.soumettre();
        }
        poste.demarrer().unwrap();
        if let Some(cas) = stockage {
            sonde.lire();
            let g = inv.reprendre_avec_stockage(
                &mut ancien,
                patrimoine,
                titre,
                &pages,
                &[],
                false,
                p::voisin::Suivi::nouveau(sonde.reference(), &sonde),
            );
            if matches!(
                cas,
                CasStockage::InitialAbsent | CasStockage::AutrePlateforme
            ) {
                assert!(matches!(g, Err(remise::Issue::Refus)));
                drop(g);
                assert!(!ancien.reserve && ancien.rang == 0 && t.reserve());
                return;
            }
            Origine::Historique(g.unwrap())
        } else {
            Origine::Historique(
                inv.reprendre_protegee(&mut ancien, patrimoine, titre, &pages, &[], false)
                    .unwrap(),
            )
        }
    });
    // Contrôle avant publication des traductions du banc. Les défauts
    // portent sur la demande du courtier, pas sur la source du journal.
    use DefautPrise::*;
    let mut demande = l;
    let mut candidat = titre;
    let mut lot = pages.as_slice();
    match panne {
        Panne::Prise(Demarrage) => demande.boot[31] ^= 1,
        Panne::Prise(Perimetre) => demande.perimetre[0] ^= 1,
        Panne::Prise(Carte) => demande.carte_finale[0] ^= 1,
        Panne::Prise(Generation) => demande.generation += 1,
        Panne::Prise(Incarnation) => candidat.incarnation += 1,
        Panne::Prise(Barre) => candidat.bar.octets -= 4096,
        Panne::Prise(Page) => lot = &pages[..pages.len() - 1],
        _ => (),
    }
    let accord = garde.borrow_mut().verifier(
        (panne != Panne::Prise(Absente)).then_some(demande),
        candidat,
        lot,
    );
    if let Panne::Prise(defaut) = panne
        && !matches!(
            defaut,
            Route
                | DrainageIrq
                | ScellementSansIrq
                | Destination
                | DestinationRetrait
                | PerteAvantOrdre
                | PerteApresOrdre
        )
    {
        assert_eq!(accord, Err(vtd::Refus::Continuite));
        assert!(garde.borrow_mut().verifier(Some(l), titre, &pages).is_err());
        assert_eq!(poste.vue(), Some((None, false)));
        assert!(t.reserve() && !bus.bme && !t.irq.ouvert());
        poste.verifier_parc();
        println!(
            "PRISE {profil:?} {defaut:?} refus avant publication pages={} voisin=ok",
            pages.len()
        );
        return;
    }
    accord.unwrap();
    poste.armer(&mut bus).unwrap();
    let controles = Cell::new(0);
    let controle = |c: qi::Cible| {
        let i = controles.get() + 1;
        controles.set(i);
        let mut courant = l;
        if matches!(
            (panne, i),
            (Panne::Prise(PerteAvantOrdre), 3) | (Panne::Prise(PerteApresOrdre), 4)
        ) {
            courant.generation += 1;
        }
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
            && garde
                .borrow_mut()
                .verifier(Some(courant), attendu, &pages)
                .is_ok()
    };
    let actif = Actif {
        vues: Cell::new(if panne == Panne::Prise(DestinationRetrait) {
            usize::MAX
        } else {
            0
        }),
        cle,
        ancien: precedent,
        trafic,
        observations: RefCell::new(None),
        profil,
        panne,
        controle: &controle,
        stockage: &|finale| {
            let Some(cas) = stockage else { return Some(()) };
            let mut g = garde.try_borrow_mut().ok()?;
            let Origine::Historique(g) = &mut *g else {
                return None;
            };
            if !finale {
                g.commencer_retrait_stockage(l, titre, &pages).ok()?;
                sonde.soumettre();
                return Some(());
            }
            if sonde.nombre() == 8 && cas != CasStockage::AncienneLecture {
                sonde.lire();
            }
            g.verifier_fin_stockage(l, titre, &pages).ok()
        },
        poste: &poste,
        media: RefCell::new(Media::neuf()),
        bus: RefCell::new(bus),
        nic: RefCell::new(Nic::nouveau(intel)),
        pilote: RefCell::new(None),
        ecrits: Cell::new(0),
        relus: Cell::new(0),
        charges: Cell::new(0),
        arme: Cell::new(false),
        cycle: RefCell::new(None),
        echanges: Cell::new(0),
    };
    // Le matériel et les acquittements sont synthétiques. Le Port lit
    // uniquement les pages alignées du banc sous exclusion de ce fil.
    if panne == Panne::Prise(Route) {
        poste.incident(Panne::Route);
    }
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
    let cible = regie.identite();
    println!(
        "FILES7 debut profil={profil:?} panne={panne:?} mio={mio} inc={} e={} pages={} reprise={}",
        cle.incarnation,
        cle.epoch,
        pages.len(),
        precedent.is_some()
    );
    if panne == Panne::Prise(DrainageIrq) {
        assert!(t.irq.ouvrir() && t.irq.geler());
        assert!(!t.irq.ouvert() && !t.irq.incident());
    }
    if panne == Panne::Prise(ScellementSansIrq) {
        // Prise antérieure achevée sans IRQ. Seule la phase distingue ce
        // suivi d'un suivi neuf. La garde et le BAR doivent rester intacts.
        assert!(t.irq.ouvrir_pour_prise());
        assert!(t.irq.geler() && t.irq.sceller());
        assert_eq!(t.irq.nombre(), 0);
        assert!(!t.irq.ouvert() && !t.irq.incident());
    }
    let prise = unsafe {
        Retenue::prendre(
            b,
            regie,
            Titre { b, lot: LOCAL },
            (id, cr),
            (LOCAL.bar, b.taille as usize),
            t.cfg.adresse(),
            t.bar.adresse(),
            &titres,
        )
    };
    if panne == Panne::Prise(DestinationRetrait) {
        let mut r = prise.unwrap();
        // La première vue confirme la prise. La suivante, à l'entrée du
        // retrait sans programmation, contredit sa destination.
        actif.vues.set(0);
        let debut = t.journal.borrow().len();
        let resultat = r.retirer(&b);
        println!(
            "RETRAIT {profil:?} vues={} journal={:?}",
            actif.vues.get(),
            &t.journal.borrow()[debut..]
        );
        assert_eq!(
            &t.journal.borrow()[debut..],
            &["isolement"],
            "destination discordante au retrait"
        );
        assert_eq!(actif.vues.get(), 2);
        assert!(matches!(resultat, Err(Refus::Quarantaine)));
        assert!(matches!(r.retirer(&b), Err(Refus::Quarantaine)));
        assert!(r.en_quarantaine() && t.isole.get() && t.reserve() && !t.disponible(LOCAL));
        assert!(t.irq.incident() && !t.cpu.get() && !t.route.get() && !t.invalide.get());
        assert_eq!((actif.ecrits.get(), actif.echanges.get()), (0, 0));
        let mut bus = actif.bus.borrow_mut();
        assert_eq!(bus.quarantaine, pages.len());
        assert!(!bus.bme && !bus.retirer(true, true));
        assert!((0..1024).all(|i| t.temoin.lire(i * 4) == 0x195a));
        poste.verifier_parc();
        println!(
            "PRISE {profil:?} DestinationRetrait quarantaine pages={} voisin=ok",
            bus.quarantaine
        );
        return;
    }
    if let Panne::Prise(defaut) = panne {
        assert!(matches!(prise, Err(Refus::Quarantaine)));
        assert!(t.isole.get() && t.irq.incident() && !t.cpu.get() && !t.route.get());
        assert!(t.reserve() && !t.disponible(LOCAL) && !t.invalide.get());
        assert!(actif.observations.borrow().is_none() && !actif.arme.get());
        assert_eq!((actif.ecrits.get(), actif.echanges.get()), (0, 0));
        let mut bus = actif.bus.borrow_mut();
        assert_eq!(bus.quarantaine, pages.len());
        assert!(!bus.bme && !bus.retirer(true, true));
        println!(
            "AVANT {profil:?} {defaut:?} controles={} swflag={}",
            controles.get(),
            t.bar.lire(0xf00) & 32
        );
        if defaut == DrainageIrq {
            assert_eq!(controles.get(), 0, "drainage IRQ en cours");
        }
        if defaut == ScellementSansIrq {
            assert_eq!(controles.get(), 0, "suivi IRQ déjà scellé");
        }
        if defaut == Destination {
            assert_eq!(controles.get(), 2);
        }
        assert_eq!(
            t.bar.lire(0xf00) & 32,
            if intel && defaut == PerteApresOrdre {
                32
            } else {
                0
            }
        );
        assert_eq!(t.cfg.lire(4) & 0x407, 0x402);
        assert!((0..1024).all(|i| t.temoin.lire(i * 4) == 0x195a));
        poste.verifier_parc();
        println!(
            "PRISE {profil:?} {defaut:?} quarantaine controles={} pages={} voisin=ok",
            controles.get(),
            bus.quarantaine
        );
        return;
    }
    let mut retenue = prise.unwrap();
    let mut perime = b;
    perime.ids[3] -= 1;
    assert!(matches!(retenue.cycle_modele(&perime), Err(Refus::Perime)));
    let fin = retenue.cycle_modele(&b);
    assert_eq!(t.lignes.get()[1], Some(VOISIN));
    assert!((0..1024).all(|i| t.temoin.lire(i * 4) == 0x195a));
    let mut bus = actif.bus.borrow_mut();
    assert_eq!(bus.interne, [0xd6; 512]);
    assert!(!bus.bme);
    if let Some(cas) = stockage.filter(|&cas| cas != CasStockage::Nominal) {
        assert!(matches!(fin, Err(Refus::Quarantaine)));
        assert!(t.reserve() && t.isole.get() && !t.disponible(LOCAL));
        assert!(matches!(retenue.retirer(&b), Err(Refus::Quarantaine)));
        println!("STOCKAGE {profil:?} {cas:?} conservation=1 rendu=0");
        return;
    }
    if panne == Panne::Aucune {
        let rendu = fin.unwrap_or_else(|e| panic!("{profil:?} {e:?} {:?}", t.journal.borrow()));
        let n = u64::from(trafic.rx);
        assert_eq!(actif.echanges.get(), n);
        let observations = actif.observations.borrow();
        let obs = observations.as_ref().unwrap();
        assert_eq!(obs.lectures, 4);
        assert_eq!(
            obs.anciens,
            if precedent.is_some() && trafic.tx.min(trafic.rx) >= 257 {
                2
            } else {
                0
            }
        );
        assert_eq!(obs.etat().tx.soldes, u64::from(trafic.tx));
        assert_eq!(t.dettes.get(), Some(obs.etat()));
        assert_eq!(obs.etat().rx.depots, n + u64::from(trafic.pret));
        assert_eq!(obs.etat().rx.soldes, n);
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
        garde.borrow_mut().verifier(Some(l), titre, &pages).unwrap();
        let invalide = t.invalide.get() && t.irq_invalidee.get();
        if let Some(r) = reprise.as_mut() {
            r.adresses = bus.allocations();
            r.pages = Some(bus.reprendre_pages(t.draine.get(), invalide).unwrap());
            r.ancien = Some(cible);
        } else {
            assert!(bus.retirer(t.draine.get(), invalide));
        }
        assert_eq!(bus.traductions().count(), 0);
        poste.bilan(cooperation == Some(cooperation::Cas::Direct));
        t.restituer(rendu, b);
        assert!(t.disponible(LOCAL) && t.dettes.get().is_none());
        assert!(matches!(retenue.cycle_modele(&b), Err(Refus::DejaRendu)));
    } else {
        assert!(
            matches!(fin, Err(Refus::Quarantaine)),
            "{profil:?} {panne:?}"
        );
        assert!(retenue.en_quarantaine() && t.isole.get() && t.reserve() && !t.disponible(LOCAL));
        assert_eq!(t.dettes.get(), actif.dettes());
        assert!(matches!(retenue.cycle_modele(&b), Err(Refus::Quarantaine)));
        assert!(bus.reprendre_pages(true, true).is_none());
        // Une réponse ultérieure, même favorable, ne rend pas le lot.
        assert!(!bus.retirer(true, true));
        assert_eq!(bus.quarantaine, pages.len());
        let journal = t.journal.borrow();
        match panne {
            Panne::Prise(_) => unreachable!(),
            Panne::Route => assert!(t.draine.get() && !journal.contains(&"retrait IRQ")),
            Panne::Fin => assert!(t.invalide.get() && t.irq.incident()),
            Panne::Pret | Panne::Tx => assert!(t.invalide.get() && journal.contains(&"profil")),
            Panne::EnVol => assert!(journal.contains(&"drainage") && !t.draine.get()),
            Panne::Attente => assert!(t.irq_invalidee.get() && !t.dma.get() && !t.invalide.get()),
            Panne::Generation => assert!(t.irq_invalidee.get() && t.dma.get()),
            Panne::Commande | Panne::Phy | Panne::Ordre => assert_eq!(actif.echanges.get(), 0),
            Panne::MdioDelai
            | Panne::MdioEcho
            | Panne::MdioRupture
            | Panne::MdioAncien
            | Panne::Identite
            | Panne::SansIrq => assert_eq!(actif.echanges.get(), 0),
            Panne::Drain | Panne::DrainTardif => {
                assert!(!t.irq_invalidee.get() && !t.invalide.get())
            }
            Panne::Journal
            | Panne::Voisin
            | Panne::Feuille
            | Panne::Irte
            | Panne::Racine
            | Panne::Exclusion => {
                assert!(actif.echanges.get() == 257 && !journal.contains(&"CPU"))
            }
            Panne::TourTx | Panne::TourRx | Panne::DoubleFin | Panne::PertePilote => {
                let v = t.dettes.get().unwrap();
                assert_eq!(
                    (v.tx.depots, v.tx.soldes, v.rx.depots, v.rx.soldes),
                    (257, 256, 257, 256)
                );
                assert_eq!(actif.echanges.get(), 256);
            }
            Panne::CauseFinale
            | Panne::LectureAbsente
            | Panne::RetourModifie
            | Panne::QueueModifiee => {
                assert!(t.invalide.get() && !journal.contains(&"prêts"));
                assert_eq!(
                    actif.observations.borrow().as_ref().unwrap().lectures,
                    usize::from(panne != Panne::LectureAbsente)
                );
            }
            Panne::RrdAncien => {
                let v = t.dettes.get().unwrap();
                assert_eq!(
                    (v.tx.depots, v.tx.soldes, v.rx.depots, v.rx.soldes),
                    (257, 256, 256, 256)
                );
                assert_eq!(actif.nic.borrow().observer().unwrap().0, [257, 256]);
                assert_eq!(t.prets.borrow().as_ref().unwrap().1, [257]);
            }
            Panne::TardApresRetour => {
                assert!(journal.contains(&"rendu"));
                assert_eq!(actif.observations.borrow().as_ref().unwrap().lectures, 4);
                assert!(t.dettes.get().is_some());
            }
            Panne::TardApresSolde => {
                assert!(journal.contains(&"prêts") && !journal.contains(&"rendu"));
                assert_eq!(actif.observations.borrow().as_ref().unwrap().lectures, 3);
                let v = t.dettes.get().unwrap();
                assert_eq!(v.rx.depots, v.rx.soldes + 1)
            }
            Panne::SansGardeAnneaux
            | Panne::SansTitreAnneaux
            | Panne::AncienPlan
            | Panne::LargeurAnneau
            | Panne::OrdreAnneaux
            | Panne::AdresseVoisine
            | Panne::DernierMot
            | Panne::PerteGardeAnneaux
            | Panne::EcritureIncertaine
            | Panne::LectureAnneau
            | Panne::DeriveAnneaux
            | Panne::SansCharge
            | Panne::ChargeEtrangere
            | Panne::PerteReponse => {
                assert!(!actif.arme.get() && actif.cycle.borrow().is_none());
                assert_eq!(actif.echanges.get(), 0);
                assert!(actif.pilote.borrow().is_none());
            }
            Panne::OrigineInconnue => assert!(!journal.contains(&"CPU")),
            Panne::CaseAbsente | Panne::ViergeModifiee | Panne::Intervalle => {
                assert!(t.invalide.get() && !journal.contains(&"prêts"));
                assert_eq!(actif.observations.borrow().as_ref().unwrap().lectures, 1);
            }
            Panne::PretExterne => {
                assert!(journal.contains(&"prêts") && !journal.contains(&"rendu"));
                assert_eq!(t.prets.borrow().as_ref().unwrap().2, [2]);
            }
            Panne::AncienneFin => {
                let v = t.dettes.get().unwrap();
                assert_eq!((v.tx.depots, v.tx.termines, v.tx.soldes), (1, 0, 0));
                assert_eq!(t.prets.borrow().as_ref().unwrap().1, [1]);
            }
            Panne::Aucune => unreachable!(),
        }
        assert_eq!(bus.traductions().count(), pages.len());
        assert!(retenue.interdit(&b));
        assert!(matches!(retenue.retirer(&b), Err(Refus::Quarantaine)));
    }
    println!(
        "{profil:?} {mio} MiB {panne:?} paires={} pages={} retenues={}",
        actif.echanges.get().min(u64::from(trafic.tx)),
        pages.len(),
        bus.quarantaine
    );
    if let Some(obs) = actif.observations.borrow().as_ref() {
        obs.ligne("decision", &actif.nic.borrow())
    }
    println!(
        "FILES7 fin cpu={} dma={} route={} iec={} iotlb={} reserve={} dettes={} voisin=ok",
        t.cpu.get(),
        t.dma.get(),
        t.route.get(),
        t.irq_invalidee.get(),
        t.invalide.get(),
        t.reserve(),
        t.dettes.get().is_some()
    );
    let prets = t.prets.borrow();
    assert_eq!(prets.is_some(), panne != Panne::Aucune);
    if let Some((cle, ouverts, autres)) = prets.as_ref() {
        assert!(*cle == b);
        println!(
            "FILES7 conservation prets={ouverts:?} autres={autres:?} pages={} admission=refusee",
            bus.quarantaine
        );
    }
    let obs = actif.observations.borrow();
    let obs = obs.as_ref().unwrap();
    let (origine, cases, rang, causes, notifications) = obs.couverture();
    let nic = actif.nic.borrow();
    let (fins, tetes, publications) = nic.files_observees().unwrap();
    println!(
        "BUS rang={} fins={},{} tetes={},{} publications={:?} cause={} acquits={}",
        bus.rang_anneaux().unwrap(),
        fins[0],
        fins[1],
        tetes[0],
        tetes[1],
        publications,
        nic.cause,
        nic.acquits
    );
    drop(nic);
    let v = obs.etat();
    println!(
        "COURT {profil:?} {mio} {panne:?} tx={} rx={} pret={} inc={} e={} origine={origine} cases={cases} mutations={rang} causes={causes} notifications={notifications} lectures={} tx_obs={},{},{} rx_obs={},{},{} pages={} conservees={} reserve={} voisin=ok",
        trafic.tx,
        trafic.rx,
        trafic.pret,
        cle.incarnation,
        cle.epoch,
        obs.lectures,
        v.tx.depots,
        v.tx.termines,
        v.tx.soldes,
        v.rx.depots,
        v.rx.termines,
        v.rx.soldes,
        pages.len(),
        bus.quarantaine,
        t.reserve()
    );
    let plein = if intel { (10, 20, 0) } else { (10, 18, 1) };
    let compte = match panne {
        Panne::SansGardeAnneaux
        | Panne::SansTitreAnneaux
        | Panne::AncienPlan
        | Panne::LargeurAnneau
        | Panne::OrdreAnneaux
        | Panne::AdresseVoisine
        | Panne::DernierMot => (0, 0, 0),
        Panne::PerteGardeAnneaux => (3, 2, 0),
        Panne::EcritureIncertaine => (4, 3, 0),
        Panne::LectureAnneau => (2, 2, 0),
        Panne::DeriveAnneaux => {
            if intel {
                (10, 11, 0)
            } else {
                (9, 11, 0) // Le mot altéré est le deuxième (1580).
            }
        }
        _ => plein,
    };
    let mesures = (actif.ecrits.get(), actif.relus.get(), actif.charges.get());
    assert_eq!(mesures, compte, "{profil:?} {panne:?}");
    println!(
        "ANNEAUX {profil:?} {panne:?} inc={} e={} depots={} lectures={} charges={} arme={} reserve={} voisin=ok",
        cle.incarnation,
        cle.epoch,
        mesures.0,
        mesures.1,
        mesures.2,
        actif.arme.get(),
        t.reserve()
    );
    poste.verifier_parc();
    drop(bus);
    drop(retenue);
    drop(garde);
    // Même après restitution du seul lot, aucun transfert de racine.
    assert!(ancien.reserve && ancien.ferme && ancien.rang == 11);
}
#[test]
fn prise_sous_remise() {
    use DefautPrise::*;
    for profil in [Profil::I219Tgp, Profil::AlxB0] {
        for defaut in [
            Absente,
            Demarrage,
            Perimetre,
            Carte,
            Generation,
            Incarnation,
            Barre,
            Page,
            Route,
            DrainageIrq,
            Destination,
            DestinationRetrait,
            PerteAvantOrdre,
            PerteApresOrdre,
        ] {
            parcours_actif(profil, 384, Panne::Prise(defaut))
        }
        sequence(profil, 384, Panne::Aucune, None, None, Trafic::paires(1));
    }
}

#[test]
fn prise_refuse_scellement_sans_irq_tgp() {
    parcours_actif(
        Profil::I219Tgp,
        384,
        Panne::Prise(DefautPrise::ScellementSansIrq),
    );
}

#[test]
fn prise_refuse_scellement_sans_irq_alx() {
    parcours_actif(
        Profil::AlxB0,
        384,
        Panne::Prise(DefautPrise::ScellementSansIrq),
    );
}

#[test]
fn programmation_sous_bail() {
    for p in [Profil::I219Tgp, Profil::AlxB0] {
        for panne in [
            Panne::Aucune,
            Panne::SansGardeAnneaux,
            Panne::SansTitreAnneaux,
            Panne::AncienPlan,
            Panne::LargeurAnneau,
            Panne::OrdreAnneaux,
            Panne::AdresseVoisine,
            Panne::DernierMot,
            Panne::PerteGardeAnneaux,
            Panne::EcritureIncertaine,
            Panne::LectureAnneau,
            Panne::DeriveAnneaux,
            Panne::PerteReponse,
            Panne::CauseFinale,
            Panne::PretExterne,
            Panne::TardApresRetour,
            Panne::PertePilote,
        ] {
            let n = if panne == Panne::PertePilote { 257 } else { 1 };
            sequence(p, 384, panne, None, None, Trafic::paires(n));
        }
    }
    for panne in [Panne::SansCharge, Panne::ChargeEtrangere] {
        sequence(Profil::AlxB0, 384, panne, None, None, Trafic::paires(1));
    }
}

#[test]
fn restitution_courte() {
    for p in [Profil::I219Tgp, Profil::AlxB0] {
        for (tx, rx, pret) in [
            (0, 0, false),
            (0, 0, true),
            (1, 1, false),
            (1, 1, true),
            (4, 4, true),
            (3, 0, false),
            (0, 3, false),
            (3, 1, true),
            (1, 3, false),
            (255, 255, true),
            (256, 256, true),
            (257, 257, true),
            (513, 513, true),
        ] {
            let mut r = Reprise {
                pages: None,
                adresses: Vec::new(),
                ancien: None,
            };
            for _ in 0..2 {
                sequence(
                    p,
                    384,
                    Panne::Aucune,
                    None,
                    Some(&mut r),
                    Trafic { tx, rx, pret },
                );
                assert!(r.pages.is_some());
            }
        }
        // Les pages du cycle long contenaient des retours sur tous les
        // indices. Leur reprise silencieuse doit repartir de zéros vérifiés.
        let mut r = Reprise {
            pages: None,
            adresses: Vec::new(),
            ancien: None,
        };
        sequence(
            p,
            384,
            Panne::Aucune,
            None,
            Some(&mut r),
            Trafic::paires(513),
        );
        sequence(
            p,
            384,
            Panne::Aucune,
            None,
            Some(&mut r),
            Trafic {
                tx: 0,
                rx: 0,
                pret: false,
            },
        );
        assert!(r.pages.is_some());
        for panne in [
            Panne::OrigineInconnue,
            Panne::CaseAbsente,
            Panne::ViergeModifiee,
            Panne::Intervalle,
            Panne::PretExterne,
            Panne::CauseFinale,
            Panne::LectureAbsente,
            Panne::TardApresRetour,
        ] {
            sequence(p, 384, panne, None, None, Trafic::paires(1));
        }
        let mut r = Reprise {
            pages: None,
            adresses: Vec::new(),
            ancien: None,
        };
        sequence(p, 384, Panne::Aucune, None, Some(&mut r), Trafic::paires(1));
        sequence(
            p,
            384,
            Panne::AncienneFin,
            None,
            Some(&mut r),
            Trafic::paires(1),
        );
        assert!(r.pages.is_none());
    }
}

#[test]
fn bilan_par_famille_et_reemploi() {
    parcours_actif(Profil::AlxB0, 384, Panne::RrdAncien);
    for p in [Profil::I219Tgp, Profil::AlxB0] {
        for mio in [384, 4096, 16384, 32768, 65536, 131072] {
            let mut r = Reprise {
                pages: None,
                adresses: Vec::new(),
                ancien: None,
            };
            sequence(
                p,
                mio,
                Panne::Aucune,
                None,
                Some(&mut r),
                Trafic::paires(513),
            );
            assert!(r.pages.is_some());
            sequence(
                p,
                mio,
                Panne::Aucune,
                None,
                Some(&mut r),
                Trafic::paires(513),
            );
            assert!(r.pages.is_some());
        }
        for panne in [
            Panne::TourTx,
            Panne::TourRx,
            Panne::DoubleFin,
            Panne::PertePilote,
            Panne::CauseFinale,
            Panne::LectureAbsente,
            Panne::RetourModifie,
            Panne::QueueModifiee,
            Panne::TardApresSolde,
            Panne::TardApresRetour,
        ] {
            parcours_actif(p, 384, panne)
        }
    }
}

#[test]
fn deux_profils_six_hauteurs_et_quarantaines() {
    for p in [Profil::I219Tgp, Profil::AlxB0] {
        for mio in [384, 4096, 16384, 32768, 65536, 131072] {
            parcours_actif(p, mio, Panne::Aucune)
        }
        for panne in [
            Panne::Feuille,
            Panne::Racine,
            Panne::Irte,
            Panne::Exclusion,
            Panne::MdioDelai,
            Panne::MdioEcho,
            Panne::MdioRupture,
            Panne::MdioAncien,
            Panne::Identite,
            Panne::Drain,
            Panne::DrainTardif,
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
    parcours_actif(Profil::AlxB0, 384, Panne::SansIrq);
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

#[test]
fn notification_attendue_sans_repli() {
    let b = bail();
    let ouvrir = || Cycle::prendre(crate::support::port(Profil::AlxB0), b).unwrap();
    for faute in 0..6 {
        let mut c = ouvrir();
        c.attendre_alx(b, 7, 10).unwrap();
        assert_eq!(c.reception_alx(b, 8, None).unwrap(), None);
        assert!(c.preter_rx(b).is_err());
        let mut autre = b;
        autre.epoch += 1;
        assert!(c.reception_alx(autre, 8, Some((1, 1 << 15))).is_err());
        match faute {
            0 => assert!(c.reception_alx(b, 10, None).is_err()),
            1 => assert!(c.reception_alx(b, 10, Some((1, 1 << 15))).is_err()),
            2 => assert!(c.reception_alx(b, 7, None).is_err()),
            3 => assert!(c.reception_alx(b, 9, Some((2, 1 << 15))).is_err()),
            4 => assert!(c.reception_alx(b, 9, Some((1, 0))).is_err()),
            _ => assert!(c.signaler(b, 1, 1 << 15).is_err()),
        }
        assert!(c.reception_alx(b, 9, Some((1, 1 << 15))).is_err());
        assert!(c.sceller(b).is_none());
    }
    let mut c = ouvrir();
    c.attendre_alx(b, 7, 10).unwrap();
    assert!(
        c.reception_alx(b, 9, Some((1, 1 << 15)))
            .unwrap()
            .unwrap()
            .tx
    );
    assert_eq!(c.etat().tx, [0, 0]);
    c.acquitter(
        b,
        1,
        Acquit::Alx {
            mac: Some(1 << 15),
            phy: false,
        },
    )
    .unwrap();
    assert_eq!(c.sceller(b), Some([0, 0]));
    let mut c = ouvrir();
    c.signaler(b, 1, 1 << 12).unwrap();
    assert!(
        c.acquitter(
            b,
            1,
            Acquit::Alx {
                mac: Some(1 << 12),
                phy: true
            }
        )
        .is_err()
    );
    assert!(c.sceller(b).is_none());
}

// Applique le même consommateur aux fenêtres relevées. Les placements de RAM
// sont des sondes arithmétiques. Aucune page des ordinateurs n'est allouée.
#[test]
#[ignore = "nécessite les deux rapports passifs vérifiés"]
fn decodeurs_observes() {
    use std::io::Read;
    let mut texte = String::new();
    std::io::stdin().read_to_string(&mut texte).unwrap();
    let mut mots = texte.split_ascii_whitespace();
    let mut nombre = || u64::from_str_radix(mots.next().unwrap(), 16).unwrap();
    for (nom, profil, effectif, ponts) in [
        ("TGP", Profil::I219Tgp, 258, 4),
        ("ALX", Profil::AlxB0, 259, 3),
    ] {
        let bar = Plage {
            debut: nombre(),
            octets: nombre(),
        };
        let n = nombre();
        assert_eq!(n, if nom == "TGP" { 3 } else { 2 });
        let zones: Vec<_> = (0..n)
            .map(|_| {
                let pci = Plage {
                    debut: nombre(),
                    octets: nombre(),
                };
                p::Fenetre {
                    pci,
                    cpu: pci.debut,
                }
            })
            .collect();
        let x = p::Exclusions::verifier(&zones, 48, bar).unwrap();
        for mio in [384u64, 4096, 16384, 32768, 65536, 131072] {
            let mut total = 0;
            for (i, (a, _)) in carte(profil).pages(profil).unwrap().enumerate() {
                let ram = page((mio << 20) - (2 * i as u64 + 1) * 4096);
                x.traduction(page(a), ram).unwrap();
                total += 1;
            }
            assert_eq!(total, effectif);
            println!("PLACEMENT {nom} {mio} {total}");
        }
        for z in zones.iter() {
            for a in [z.cpu, z.cpu + z.pci.octets - 4096] {
                assert_eq!(
                    x.traduction(page(a), page(0x100000)),
                    Err(vtd::Refus::Permission)
                );
                assert_eq!(
                    x.traduction(page(0x100000), page(a)),
                    Err(vtd::Refus::Permission)
                );
            }
        }
        let cible = adresse(u16::try_from(nombre()).unwrap());
        let mut fs = Vec::new();
        let mut configs = Vec::new();
        let mut barres = Vec::new();
        for _ in 0..nombre() {
            let a = adresse(u16::try_from(nombre()).unwrap());
            assert!(!fs.iter().any(|f: &Fonction| f.adresse == a));
            let classe = u32::try_from(nombre()).unwrap();
            let pont = if classe == 0x060400 {
                Some((
                    u8::try_from(nombre()).unwrap(),
                    u8::try_from(nombre()).unwrap(),
                ))
            } else {
                None
            };
            fs.push(Fonction {
                adresse: a,
                classe,
                pont,
                titulaire: None,
            });
            configs.push((
                a,
                (0..if pont.is_some() { 2 } else { 6 })
                    .map(|_| u32::try_from(nombre()).unwrap())
                    .collect::<Vec<_>>(),
            ));
            for _ in 0..nombre() {
                barres.push(p::AffectationBar {
                    adresse: a,
                    pci: Plage {
                        debut: nombre(),
                        octets: nombre(),
                    },
                });
            }
        }
        let regs: Vec<_> = configs
            .iter()
            .map(|(a, w)| p::RegistresBar {
                adresse: *a,
                mots: w,
            })
            .collect();
        barres.sort_unstable_by_key(|r| r.pci.debut);
        let mut divergences = Vec::new();
        for r in &regs {
            let mut pi: Vec<_> = barres
                .iter()
                .filter(|z| z.adresse == r.adresse)
                .map(|z| z.pci.debut)
                .collect();
            pi.sort_unstable();
            let accord = r.bases().is_ok_and(|v| {
                let mut pci: Vec<_> = v.into_iter().flatten().collect();
                pci.sort_unstable();
                pci == pi
            });
            if !accord {
                divergences.push(r.adresse.rid);
            }
        }
        let resultat = x.confronter(&fs, &regs, &barres, cible, bar);
        println!(
            "BAR {nom} fonctions={} plages={} divergences={divergences:04x?} confrontation={resultat:?}",
            fs.len(),
            barres.len()
        );
        if nom == "TGP" {
            assert_eq!(divergences, [0xa8, 0xaa, 0xfd]);
            assert!(resultat.is_err());
            // La seule base active non couverte suffit même sans les deux BAR nuls.
            let i = regs.iter().position(|r| r.adresse.rid == 0xfd).unwrap();
            let a = regs[i].bases().unwrap()[0].unwrap();
            assert_eq!(a, 0xfe010000);
            assert!(!zones.iter().any(|z| z.cpu <= a && a < z.cpu + z.pci.octets));
            assert!(!barres.iter().any(|z| z.adresse == regs[i].adresse));
            // Exclusion DMI du profil passif, source 5, rôle 6. Aucun titre
            // ajouté aux affectations. Les fenêtres PI seules laisseraient
            // passer cette paire d'adresses dans le filtre spatial isolé.
            let spi = page(a);
            let ordinaire = page(0x100000);
            x.traduction(spi, ordinaire).unwrap();
            x.traduction(ordinaire, spi).unwrap();
            let mut avec_fixe = zones.clone();
            avec_fixe.push(p::Fenetre { pci: spi, cpu: a });
            avec_fixe.sort_unstable_by_key(|z| z.cpu);
            let filtre = p::Exclusions::verifier(&avec_fixe, 48, bar).unwrap();
            for (bus, ram) in [(spi, ordinaire), (ordinaire, spi)] {
                assert_eq!(filtre.traduction(bus, ram), Err(vtd::Refus::Permission));
            }
            assert!(filtre.confronter(&fs, &regs, &barres, cible, bar).is_err());
            println!("EXCLUSION SPI bus=refuse cpu=refuse titre=absent");
        } else {
            assert!(divergences.is_empty());
            resultat.unwrap(); // concordance spatiale uniquement
        }
        assert_eq!(nombre(), ponts);
        let mut lectures = Vec::new();
        for _ in 0..ponts {
            let rid = u16::try_from(nombre()).unwrap();
            let n = nombre();
            assert!(n <= 1024);
            let mut mots = std::collections::BTreeMap::new();
            for _ in 0..n {
                let off = usize::try_from(nombre()).unwrap();
                if let Some(valeur) = mots.insert(off, u32::try_from(nombre()).unwrap()) {
                    panic!("doublon {valeur}")
                }
            }
            lectures.push(
                vtd::trajets::Lecture::lire(adresse(rid), |i| mots.get(&i).copied()).unwrap(),
            );
            let mut dernier = None;
            let resultat = vtd::PontIsole::lire(adresse(rid), |o| {
                dernier = Some(o);
                mots.get(&o).copied()
            });
            let off = dernier.unwrap();
            println!(
                "PONT {nom} {rid:04x} {resultat:?} dernier={off:03x} present={}",
                mots.contains_key(&off)
            );
        }
        // Même flux de captures pour les deux lecteurs. Aucun titre n'est
        // injecté pour combler les alias inconnus dans la collecte passive.
        use vtd::trajets::{Carte as Graphe, Flux, Portee};
        let graphe = Graphe::verifier(&fs, &lectures).unwrap();
        let fmt = |a: Option<Adresse>| a.map_or_else(|| "-".into(), |x| format!("{:04x}", x.rid));
        let cible_bar = barres
            .iter()
            .find(|x| x.adresse == cible && x.pci == bar)
            .unwrap();
        for l in &lectures {
            let (id, rev) = l.identite();
            let (n, retour, opaque, off) = l.chaine();
            let (cap, ctl) = l.acs().map_or_else(
                || ("-".into(), "-".into()),
                |(a, b)| (format!("{a:x}"), format!("{b:x}")),
            );
            let hors = graphe.hors_fenetre(l.adresse(), cible_bar.pci).unwrap();
            println!(
                "LECTURE {nom} {:04x} {id:08x} {rev:02x} {n} {retour} {opaque} {} {:?} {cap} {ctl} {hors} {}",
                l.adresse().rid,
                off.unwrap_or(0),
                l.disposition(),
                l.heritage()
                    .map_or_else(|| "-".into(), |x| format!("{x:x}"))
            );
        }
        for f in &fs {
            if f.adresse == cible {
                continue;
            }
            for (s, d) in [(cible, f.adresse), (f.adresse, cible)] {
                let t = graphe.trajet(s, d).unwrap();
                assert!(t.titulaire_source.is_none() && t.titulaire_destination.is_none());
                let [r, c, b] = [Flux::Requete, Flux::Completion, Flux::Traduit]
                    .map(|flux| graphe.redirection(s, d, flux).unwrap());
                assert!(![r, c, b].contains(&Portee::Active));
                assert_eq!(graphe.attribuer(s, d), Err(vtd::Refus::Alias));
                let sens = graphe.lecture_non_postee(s, d).unwrap();
                assert_eq!((sens.aller, sens.requete, sens.traduit), (t, r, b));
                let [vs, vd] = sens.validation;
                let [us, ud] = sens.amont;
                let retour = sens.retour;
                let affectations = barres
                    .iter()
                    .filter(|x| x.adresse == d)
                    .map(|a| {
                        assert_eq!(graphe.vers_affectation(s, d, a.pci).unwrap(), t);
                        let mut exclus = 0;
                        for p in &lectures {
                            let hors = graphe.hors_fenetre(p.adresse(), a.pci).unwrap();
                            assert_eq!(hors, Some(p.adresse()) != t.sortie);
                            exclus += usize::from(hors);
                        }
                        format!("{:x}+{:x}/{exclus}", a.pci.debut, a.pci.octets)
                    })
                    .collect::<Vec<_>>();
                let plages = if affectations.is_empty() {
                    "-".into()
                } else {
                    affectations.join(",")
                };
                println!(
                    "TRAJET {nom} {:04x} {:04x} {} {} {r:?} {c:?} {b:?} {retour:?} {vs:?} {vd:?} {us:?} {ud:?} alias-refuse {plages}",
                    s.rid,
                    d.rid,
                    fmt(t.entree),
                    fmt(t.sortie)
                );
            }
        }
    }
    assert!(mots.next().is_none());
}
// Préparation des deux profils cuivre. Registres Clause 22 et retours du
// canal privé uniquement. Le pair n'est pas un PHY physique.
#[cfg(test)]
mod accord {
    use super::*;
    use ethernet_pci::phy::{Canal, donnee_lue};
    #[test]
    fn alx_attend_start_et_busy() {
        for bits in [1 << 23, 1 << 27, (1 << 23) | (1 << 27)] {
            assert_eq!(donnee_lue(Profil::AlxB0, 4, 0x07240007 | bits), Ok(None));
        }
        assert_eq!(donnee_lue(Profil::AlxB0, 4, 0x07240007), Ok(Some(7)));
    }
    struct Cuivre {
        p: Profil,
        lectures: usize,
        modifier: Option<(usize, u16)>,
        cuivre100: bool,
        mac: u32,
    }
    impl Canal for Cuivre {
        fn lire(&mut self, r: u8, cmd: u32) -> Option<u32> {
            let i = self.lectures;
            self.lectures += 1;
            let (reg, mut v) = [
                (2, 0x1234),
                (3, 0x5670),
                (1, 0),
                (1, 0x24),
                (0, 0x1000),
                (4, 0x1e1),
                (5, 0x41e1),
                (9, 0x200),
                (10, 0x3800),
                (17, 0xa800),
                (2, 0x1234),
                (3, 0x5670),
                (1, 0x24),
            ][i];
            assert_eq!(r, reg);
            if self.cuivre100 {
                v = match i {
                    7 | 8 => 0,
                    9 => 0x6800,
                    _ => v,
                };
            }
            if let Some((j, x)) = self.modifier {
                if j == i {
                    v = x;
                }
            }
            let alx = self.p == Profil::AlxB0;
            assert_eq!(
                cmd,
                (if alx { 0x07a00000 } else { 0x08400000 }) | u32::from(r) << 16
            );
            Some(
                (if alx {
                    cmd & !(1 << 23)
                } else {
                    cmd | (1 << 28)
                }) | u32::from(v),
            )
        }
        fn statut_mac(&mut self) -> Option<u32> {
            assert_eq!(self.p, Profil::I219Tgp);
            assert_eq!(self.lectures, 9);
            self.lectures += 1;
            Some(self.mac)
        }
    }
    #[test]
    fn deux_prets_acquittes_avant_marche() {
        let mut b = bail();
        b.epoch = b.incarnation;
        for p in [Profil::I219Tgp, Profil::AlxB0] {
            let creer = || Cuivre {
                p,
                lectures: 0,
                modifier: None,
                cuivre100: false,
                mac: 0x83,
            };
            let cycle = || {
                let mut x = ethernet_pci::port::Port::ouvrir(
                    p,
                    b,
                    carte(p),
                    crate::support::LOCAL,
                    crate::support::PAIR,
                    0x88b5,
                )
                .unwrap();
                x.soumettre_anneaux(b, |_| true).unwrap();
                Cycle::prendre(x, b).unwrap()
            };
            for panne in 0..=9 {
                let mut appels = vec![];
                let r = cycle().amorcer_ram(b, 0x12345670, &mut creer(), |mut w| {
                    appels.push(w[0]);
                    let i = appels.len();
                    if i == panne {
                        return Err(());
                    }
                    if i + 3 == panne {
                        w[8] ^= 1
                    }
                    Ok((w, if i + 6 == panne { 127 } else { 128 }))
                });
                if panne == 0 {
                    assert_eq!(appels, [9, 9, 7]);
                    let c = r.unwrap().unwrap();
                    assert_eq!(c.etat().rx, [0, 2]);
                    assert!(
                        c.amorcer_ram(
                            b,
                            0x12345670,
                            &mut creer(),
                            |_| -> core::result::Result<([u8; 128], u64), ()> { panic!() }
                        )
                        .unwrap()
                        .is_none()
                    );
                } else {
                    assert_eq!(appels, &[9, 9, 7][..1 + (panne - 1) % 3]);
                    if panne <= 3 {
                        assert!(r.is_err())
                    } else {
                        assert!(r.unwrap().is_none())
                    }
                }
            }
            for mauvais_bail in [true, false] {
                let mut cuivre = creer();
                let mut cle = b;
                if mauvais_bail {
                    cle.epoch += 1
                } else {
                    match p {
                        Profil::I219Tgp => cuivre.mac = 0,
                        Profil::AlxB0 => cuivre.modifier = Some((9, 0)), // registre PHY 17
                        _ => unreachable!(),
                    }
                }
                assert!(
                    cycle()
                        .amorcer_ram(
                            cle,
                            0x12345670,
                            &mut cuivre,
                            |_| -> core::result::Result<([u8; 128], u64), ()> { panic!() }
                        )
                        .unwrap()
                        .is_none()
                );
            }
        }
    }

    // Le premier BMSR peut mémoriser une coupure antérieure. Le dernier
    // échantillon, pris après résolution, ne doit jamais être relu pour
    // effacer une perte survenue pendant le dialogue.
    #[test]
    fn sondage_simple_encadre_la_resolution() {
        struct Sonde {
            p: Profil,
            etats: std::collections::VecDeque<Option<u16>>,
        }
        impl Canal for Sonde {
            fn lire(&mut self, r: u8, cmd: u32) -> Option<u32> {
                let v = match r {
                    1 => self.etats.pop_front()??,
                    2 => 0x1234,
                    3 => 0x5670,
                    17 if self.p == Profil::AlxB0 => 0xa800,
                    _ => panic!("lecture inattendue"),
                };
                let echo = if self.p == Profil::AlxB0 {
                    cmd & !(1 << 23)
                } else {
                    cmd | (1 << 28)
                };
                Some(echo | u32::from(v))
            }
            fn statut_mac(&mut self) -> Option<u32> {
                assert_eq!(self.p, Profil::I219Tgp);
                Some(0x83)
            }
        }
        let b = bail();
        let mut acceptes = vec![];
        for p in [Profil::I219Tgp, Profil::AlxB0] {
            for (i, panne) in [
                (0, Some(0x10)),
                (1, Some(0x34)),
                (2, Some(0x20)),
                (2, Some(4)),
                (2, Some(0x34)),
                (2, Some(0xffff)),
                (2, None),
            ] {
                let mut c = Cycle::prendre(crate::support::port(p), b).unwrap();
                let mut s = Sonde {
                    p,
                    etats: [Some(0), Some(0x24), Some(0x24)].into(),
                };
                assert_eq!(
                    c.sonder(b, 0x12345670, &mut s).unwrap(),
                    Lien::Actif {
                        mbits: 1000,
                        duplex: true
                    }
                );
                let mut etats = [Some(0), Some(0x24), Some(0x24), Some(0x24)];
                etats[i] = panne;
                s.etats = etats.into();
                if let Ok(lien) = c.sonder(b, 0x12345670, &mut s) {
                    acceptes.push((p, i, panne, lien));
                    continue;
                }
                if i == 2 {
                    assert_eq!(s.etats.len(), 1);
                }
                assert!(c.preter_rx(b).is_err());
                assert!(c.sceller(b).is_none());
            }
        }
        assert!(acceptes.is_empty(), "{acceptes:?}");
    }
    #[test]
    fn accord_avant_mac_et_perte_pendant_la_lecture() {
        let b = bail();
        for p in [Profil::I219Tgp, Profil::AlxB0] {
            let creer = || Cuivre {
                p,
                lectures: 0,
                modifier: None,
                cuivre100: false,
                mac: 0x83,
            };
            let mut c = Cycle::prendre(crate::support::port(p), b).unwrap();
            let mut ok = creer();
            assert_eq!(
                c.sonder_negocie(b, 0x12345670, &mut ok).unwrap(),
                Lien::Actif {
                    mbits: 1000,
                    duplex: true
                }
            );
            assert_eq!(ok.lectures, 13);
            let mut lent = Cuivre {
                cuivre100: true,
                mac: 0x43,
                ..creer()
            };
            assert_eq!(
                c.sonder_negocie(b, 0x12345670, &mut lent).unwrap(),
                Lien::Actif {
                    mbits: 100,
                    duplex: true
                }
            );
            for (i, x) in [
                (0, 0),
                (2, 0x10),
                (3, 4),
                (4, 0x1200),
                (4, 0x5000),
                (5, 0x21e1),
                (6, 0x1e1),
                (6, 0x61e1),
                (7, 0),
                (8, 0xb800),
                (8, 0x1800),
                (9, 0x6800),
                (10, 0x1235),
                (11, 0x5671),
                (12, 0x20),
                (12, 0x34),
                (12, 0xffff),
            ] {
                let mut c = Cycle::prendre(crate::support::port(p), b).unwrap();
                c.sonder_negocie(b, 0x12345670, &mut creer()).unwrap();
                let mut erreur = Cuivre {
                    modifier: Some((i, x)),
                    mac: if i == 9 { 0x43 } else { 0x83 },
                    ..creer()
                };
                assert!(
                    c.sonder_negocie(b, 0x12345670, &mut erreur).is_err(),
                    "{p:?} {i}"
                );
                assert!(c.preter_rx(b).is_err());
                assert!(c.sceller(b).is_none());
            }
        }
    }
}

// Deux échantillons déjà fournis par le courtier. Le premier peut avoir
// mémorisé une faute distante même si le second annonce à nouveau le lien.
#[test]
fn faute_distante_sur_etat_fourni() {
    use ethernet_pci::{
        port::Etat,
        silicium::{self, Erreur},
    };
    let b = bail();
    let mut ecarts = Vec::new();
    for (p, statut) in [(Profil::I219Tgp, 0x83), (Profil::AlxB0, 0xa800)] {
        for mots in [[0x10, 0x24], [0, 0x34], [0x34, 0x34], [0x10, 0], [0, 0x14]] {
            let mut c = Cycle::prendre(crate::support::port(p), b).unwrap();
            assert!(matches!(
                c.lien(b, [0, 0x24], statut),
                Ok(Lien::Actif { .. })
            ));
            c.preter_rx(b).unwrap();
            let avant = c.etat();
            let mut autre = b;
            autre.incarnation += 1;
            assert_eq!(c.lien(autre, mots, statut), Err(Erreur::Liaison));
            assert_eq!(c.etat(), avant);
            let verdict = c.lien(b, mots, statut);
            let mut tampon = [0x55; 128];
            let tx = c.emettre(b, 0, &trame(true, 60, 1), &mut tampon);
            if verdict != Err(Erreur::Quarantaine) {
                ecarts.push((p, mots, verdict, tx.is_ok()));
                continue;
            }
            assert_eq!(silicium::lien(p, mots, statut), Err(Erreur::Quarantaine));
            assert!(tx.is_err());
            assert_eq!(tampon, [0x55; 128]);
            assert!(c.lien(b, [0, 0x24], statut).is_err());
            assert!(c.preter_rx(b).is_err());
            let apres = c.etat();
            assert_eq!(apres.phase, Etat::Quarantaine);
            assert_eq!(apres.lien, Lien::Coupe);
            assert_eq!(apres.tx, avant.tx);
            assert_eq!(apres.rx, [0, 1]);
            assert!(c.sceller(b).is_none());
        }
        // Un marqueur de lecture invalide ne crée pas une faute, mais
        // ne peut pas non plus effacer une faute sur l'autre échantillon.
        assert_eq!(
            silicium::lien(p, [0xffff, 0x24], statut),
            Err(Erreur::Identite)
        );
        let mut charge = Cycle::prendre(crate::support::port(p), b).unwrap();
        charge.lien(b, [0, 0x24], statut).unwrap();
        charge.preter_rx(b).unwrap();
        charge
            .emettre(b, 0, &trame(true, 60, 1), &mut [0; 128])
            .unwrap();
        assert_eq!(
            charge.lien(b, [0x10, 0xffff], u32::MAX),
            Err(Erreur::Quarantaine)
        );
        assert_eq!(charge.etat().tx, [0, 1]);
        assert_eq!(charge.etat().rx, [0, 1]);
        assert!(charge.sceller(b).is_none());
        let mut c = Cycle::prendre(crate::support::port(p), b).unwrap();
        assert_eq!(c.lien(b, [0, 0], statut), Ok(Lien::Coupe));
        assert_eq!(c.lien(b, [0, 4], statut), Ok(Lien::Negociation));
        c.lien(b, [0, 0x24], statut).unwrap();
        c.emettre(b, 0, &trame(true, 60, 1), &mut [0; 128]).unwrap();
    }
    assert!(
        ecarts.is_empty(),
        "profil, BMSR, verdict, TX accepté : {ecarts:?}"
    );
}

#[test]
fn arret_series_conserve_les_prets_incoherents() {
    use ethernet_pci::port::Port;
    for p in [Profil::I219Tgp, Profil::AlxB0] {
        let mut b = bail();
        b.epoch = b.incarnation;
        let ouvrir = || {
            let mut port = Port::ouvrir(
                p,
                b,
                carte(p),
                crate::support::LOCAL,
                crate::support::PAIR,
                0x88b5,
            )
            .unwrap();
            port.soumettre_anneaux(b, |_| true).unwrap();
            let mut c = Cycle::prendre(port, b).unwrap();
            c.preter_rx(b).unwrap();
            c
        };
        // Un écho exact de Stop peut rendre le solde générique [0,1].
        // Il ne prouve aucune série complète du profil isolé.
        assert_eq!(
            ouvrir().arreter_et_sceller_ram(b, |x| Ok::<_, ()>((x, 128))),
            Ok(Some([0, 1]))
        );
        for n in [0, 1, 257, u64::MAX] {
            let mut appels = 0;
            let r = ouvrir().arreter_series_ram(b, n, |x| {
                appels += 1;
                Ok::<_, ()>((x, 128))
            });
            assert_eq!(appels, 1);
            assert_eq!(r, Ok(None));
        }
        let mut autre = b;
        autre.incarnation += 1;
        autre.epoch = autre.incarnation;
        assert_eq!(
            ouvrir().arreter_series_ram::<()>(autre, 1, |_| panic!()),
            Ok(None)
        );
        assert_eq!(ouvrir().arreter_series_ram(b, 1, |_| Err(17)), Err(17));
    }
}
