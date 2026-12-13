// SPDX-License-Identifier: MIT
// Fournisseur fictif construit dans le noyau de laboratoire du démarrage.
// Il ne représente ni collecte UEFI reçue depuis Limine, ni garde physique.
#[cfg(not(all(
    target_arch = "x86_64",
    target_os = "none",
    feature = "ethernet-oem-ferme-ram"
)))]
compile_error!("projection EFI réservée au profil fermé de laboratoire");

use super::{Controle, Designation, Periode, Token, r, recevoir};
use crate::projection_fermee::mmio::mac_passif::delegation::{Enfant, Epoque};
use alloc::vec::Vec;
use core::cell::{Cell, RefCell};
use novaos_vtd_multi::{
    Adresse, Droits, Inventaire, Mapping, Plage, Traduction, remise_plateforme as remise,
};
use p::cooperation as c;
use remise::partage as p;

// Une seule désignation pour la durée du contrôle. La continuité est
// détenue par le superviseur avant la remise au dépôt et jusqu'au retour.
// Aucun pointeur de cadre ni référence à Core ne traverse l'appel.
pub(in crate::hardware::physical_dma) struct Source<'a> {
    pub cas: u8,
    pub alx: bool,
    pub courte: [u8; 16],
    pub longue: [u8; 32],
    pub pid: u64,
    pub canal: u64,
    pub unite: u64,
    pub registres: [u64; 8],
    pub service: [u64; 5],
    pub voisin: (u64, u64),
    pub pages: &'a [u64],
    pub stable: &'a dyn Fn() -> bool,
    pub bilan: &'a Cell<[usize; 3]>,
    pub periode: &'a Periode,
    #[cfg(feature = "ethernet-oem-amont-ram")]
    pub amont: &'a crate::amont::Lien,
}

const UNITE: u64 = 0xfed9_1000;
const TX: u64 = 0x100000;
const RX: u64 = 0x200000;
const BAR: Plage = Plage {
    debut: 0x80000000,
    octets: 0x20000,
};
const BUS: c::Agent = c::Agent {
    binding: 4,
    image: 4,
    mesure: [40; 32],
};
const NIC_EFI: c::Agent = c::Agent {
    binding: 5,
    image: 6,
    mesure: [60; 32],
};
const AGENTS: c::Cible = c::Cible {
    racine: 1,
    nic: 2,
    enfant: 3,
    bus: BUS,
    pilote: NIC_EFI,
};
const RELATIONS: [(c::Ouverture, u32); 3] = [
    (
        c::Ouverture::Enfant {
            controleur: 1,
            agent: 4,
            enfant: 2,
        },
        1,
    ),
    (
        c::Ouverture::Gestion {
            controleur: 2,
            agent: 5,
        },
        1,
    ),
    (
        c::Ouverture::Enfant {
            controleur: 2,
            agent: 5,
            enfant: 3,
        },
        1,
    ),
];
// Références opaques du journal RAM, distinctes de la comparaison octet
// par octet de la carte finale. Aucun condensat ne sert d'authentification.
const SORTIES: [(u64, [u8; 32], bool); 2] = [(39, [7; 32], false), (40, [8; 32], true)];

// La première exclusion précède la demande de déconnexion ciblée. Le
// consommateur exige aussi le préfixe complet et un intervalle neuf par appel.
struct Banc<'a> {
    stable: &'a dyn Fn() -> bool,
    a: p::Patrimoine<'a>,
    b: p::Bail,
    cartes: &'a [Mapping],
    gel: Option<c::Portee>,
    dettes: [u32; 5],
    journal: RefCell<p::Chronique>,
    temps: Cell<u64>,
    operations: usize,
    #[cfg(feature = "ethernet-oem-amont-ram")]
    sortie: Option<u64>,
    #[cfg(feature = "ethernet-oem-amont-ram")]
    detache: bool,
    reserve: bool,
    ferme: bool,
    rang: usize,
    invalide: Cell<bool>,
}
impl Banc<'_> {
    fn graphe(&self, n: usize) -> c::Graphe<'_> {
        c::Graphe {
            lignes: &RELATIONS[..n],
            liaisons: &[(4, 4), (5, 6)],
            images: &[BUS, NIC_EFI],
            complet: true,
            enfant_present: n == 3,
            dependance_demarrage: false,
        }
    }
    fn constat(&mut self, q: c::Point) -> Option<c::Constat> {
        if q.rang != (self.operations + 1) as u64 || self.gel != Some(q.portee) {
            return None;
        }
        self.operations += 1;
        let vide = self.dettes == [0; 5];
        Some(c::Constat {
            point: q,
            gel_exclusif: self.gel == Some(q.portee),
            fermeture_autorisee: q.portee.cible == AGENTS,
            agents_bornes: !self.invalide.get(),
            pertes: u64::from(self.invalide.get()),
            solde: Some(c::Solde {
                restes: self.dettes.map(u64::from),
                repos: vide,
                dma_invalide: self.dettes[0] == 0,
                irq_invalidee: self.dettes[1] == 0,
                droits_retires: vide,
            }),
        })
    }
    fn borne(&self, ev: p::Evenement, id: [u8; 32]) -> Option<[p::Mesure; 4]> {
        let debut = self.temps.get();
        let fin = debut.checked_add(1)?;
        let mesures = core::array::from_fn(|i| {
            let mut piece = [0; 32];
            piece[..8].copy_from_slice(&fin.to_le_bytes());
            piece[8] = i as u8;
            p::Mesure {
                debut,
                fin,
                generation: self.b.epoque,
                incidents: u64::from(self.invalide.get()),
                piece,
            }
        });
        self.journal
            .try_borrow_mut()
            .ok()?
            .ajouter(ev, id, mesures)?;
        self.temps.set(fin);
        Some(mesures)
    }
}
impl c::Producteur for Banc<'_> {
    fn geler(&mut self, t: c::Portee, a: p::Patrimoine<'_>, cartes: &[Mapping]) -> bool {
        if !(self.stable)()
            || self.operations != 0
            || t.cible != AGENTS
            || t.bail != self.b
            || cartes != self.cartes
            || t.origine != a.vue.lien
            || self.gel.is_some()
        {
            return false;
        }
        self.gel = Some(t);
        true
    }
    fn inventaire(&mut self, q: c::Point) -> Option<(c::Constat, c::Graphe<'_>)> {
        (q.operation == c::Operation::Inventaire).then_some(())?;
        Some((self.constat(q)?, self.graphe(3)))
    }
    fn detacher(&mut self, q: c::Point) -> Option<(c::Constat, c::Graphe<'_>)> {
        (q.operation
            == c::Operation::Detacher {
                nic: 2,
                binding: 5,
                enfant: 3,
            })
        .then_some(())?;
        for dette in &mut self.dettes {
            *dette = dette.checked_sub(1)?;
        }
        #[cfg(feature = "ethernet-oem-amont-ram")]
        {
            self.detache = self.dettes == [0; 5];
        }
        Some((self.constat(q)?, self.graphe(1)))
    }
    fn avancer(&mut self, q: c::Point) -> Option<(c::Constat, c::Reponse)> {
        use c::{Operation as O, Reponse as R};
        let &(cle, empreinte, fin) =
            SORTIES.get(usize::try_from(q.tentative.checked_sub(1)?).ok()?)?;
        let r = match q.operation {
            O::Carte => R::Carte { cle, empreinte },
            O::Sortir { cle: k } if k == cle && !fin => R::CleRefusee,
            O::Sortir { cle: k } if k == cle && fin => {
                #[cfg(feature = "ethernet-oem-amont-ram")]
                if self.sortie.replace(k).is_some() {
                    return None;
                }
                R::Sortie
            }
            O::Relais if fin => R::Relais,
            O::Controle if fin => R::Controle,
            _ => return None,
        };
        Some((self.constat(q)?, r))
    }
    fn sceller(&mut self, ev: p::Evenement, id: [u8; 32]) -> Option<[p::Mesure; 4]> {
        self.borne(ev, id)
    }
}

impl remise::Plateforme for Banc<'_> {
    fn constater(&self) -> Option<remise::Vue<'_>> {
        if !(self.stable)() {
            self.invalide.set(true);
        }
        (!self.invalide.get()).then_some(self.a.vue)
    }
    fn reserver_ferme(&mut self, v: remise::Vue<'_>) -> remise::Reservation {
        if !(self.stable)() || self.reserve || self.a.vue != v || self.gel.is_some() {
            return remise::Reservation::Refus;
        }
        self.reserve = true;
        remise::Reservation::Gelee
    }
    fn achever(&mut self, e: remise::Etape, n: u64) -> Option<remise::Accuse<'_>> {
        if !self.reserve
            || remise::ORDRE.get(self.rang) != Some(&e)
            || n != self.rang as u64 + 1
            || self.dettes != [0; 5]
        {
            return None;
        }
        self.rang += 1;
        Some(remise::Accuse {
            vue: self.constater()?,
            etape: e,
            numero: n,
            termines: &[8, 24],
        })
    }
    fn sceller_ferme(&mut self, v: remise::Vue<'_>) -> bool {
        self.reserve && self.rang == remise::ORDRE.len() && self.constater() == Some(v)
    }
}
impl c::Destinataire for Banc<'_> {
    fn consommer_gel(&mut self, t: c::Portee) -> bool {
        self.operations == 8 && self.gel.take() == Some(t)
    }
}
impl p::Surveillance for Banc<'_> {
    fn consulter(&self, lire: impl FnOnce(p::Observation<'_>)) {
        if self.invalide.get() {
            return;
        }
        if self
            .borne(p::Evenement::Controle, self.a.vue.lien.carte_finale)
            .is_none()
        {
            return;
        }
        let Ok(j) = self.journal.try_borrow() else {
            return;
        };
        let maintenant = self.temps.get();
        let Some(intervalles) = j.lire(maintenant) else {
            return;
        };
        lire(p::Observation {
            patrimoine: self.a,
            bail: self.b,
            lot: self.cartes,
            intervalles,
            maintenant,
            incident: None,
        })
    }
    fn isoler(&mut self, l: remise::Liaison) {
        if l != self.a.vue.lien {
            self.invalide.set(true);
        }
        self.ferme = true
    }
}

// À partir des seuls cadres épinglés par le superviseur, reconstruire le
// plan de permissions. La relecture du reçu et des PTE reste indépendante.
fn affectations(s: &Source<'_>) -> Controle<Vec<Mapping>> {
    let n = if s.alx { 259 } else { 258 };
    if s.pages.len() != n {
        return Err("nombre de cadres du lot");
    }
    let mut lot = Vec::new();
    lot.try_reserve_exact(n).map_err(|_| "memoire plan EFI")?;
    for (i, &debut) in s.pages.iter().enumerate() {
        let (iova, droits) = match i {
            0 | 1 => (
                (i as u64 + 1) * 4096,
                if s.alx {
                    Droits::Lecture
                } else {
                    Droits::LectureEcriture
                },
            ),
            2 if s.alx => (12288, Droits::Ecriture),
            _ if i < n - 128 => (TX + (i + 256 - n) as u64 * 4096, Droits::Lecture),
            _ => (RX + (i + 128 - n) as u64 * 4096, Droits::Ecriture),
        };
        lot.push(Mapping {
            domaine: novaos_vtd_multi::Domaine {
                unite: s.unite,
                did: 1,
            },
            traduction: Traduction {
                iova,
                ram: Plage {
                    debut,
                    octets: 4096,
                },
                droits,
            },
        });
    }
    Ok(lot)
}

#[inline(never)]
pub(in crate::hardware::physical_dma) fn verifier<K, A: r::Publication<K>>(
    source: Source<'_>,
    token: Token,
    recu: &r::Recu,
    canal: u64,
    cle: &K,
    regie: &mut A,
    lot: &mut A::Lot,
) -> Controle<()> {
    let s = &source;
    if s.cas > 6 || s.unite != UNITE || !(s.stable)() {
        return Err("origine du superviseur");
    }
    let alx = s.alx;
    let (_, _, pages) = recu.vue(token).map_err(|_| "reservation initiale")?;
    let attendues = affectations(s)?;
    let adresse = |rid| Adresse { segment: 0, rid };
    let fonctions = [8, 24].map(|rid| novaos_vtd_multi::Fonction {
        adresse: adresse(rid),
        titulaire: Some(adresse(rid)),
        classe: if rid == 24 { 0x010601 } else { 0x020000 },
        pont: None,
    });
    let mut table = [0u8; 64];
    table[..4].copy_from_slice(b"DMAR");
    table[4] = 64;
    table[8] = 1;
    table[36] = 47;
    table[37] = 1;
    table[50] = 16;
    table[52] = 1;
    table[56..].copy_from_slice(&UNITE.to_le_bytes());
    table[9] = 0u8.wrapping_sub(table.iter().copied().fold(0u8, u8::wrapping_add));
    let inv = Inventaire::decouvrir_groupes(&[&table], &fonctions)
        .map_err(|_| "inventaire de projection")?;
    let consommateurs = [(8, 1), (24, 3)].map(|(sid, domaine)| remise::Consommateur {
        sid,
        alias: sid,
        domaine,
        contrat: [domaine as u8; 32],
    });
    let page = |debut| Plage {
        debut,
        octets: 4096,
    };

    let f = s.service;
    let service = [f[0], f[2] | 7, f[3], f[4]];
    let voisin = Mapping {
        domaine: novaos_vtd_multi::Domaine {
            unite: s.unite,
            did: 3,
        },
        traduction: Traduction {
            iova: s.voisin.0,
            ram: page(s.voisin.1),
            droits: Droits::Lecture,
        },
    };
    let protegees = f.map(page);
    let mut p = p::Patrimoine {
        commutation_ram: None,
        vue: remise::Vue {
            lien: remise::Liaison {
                boot: s.longue,
                carte_finale: [0; 32],
                generation: 1,
                titulaire: [3; 32],
                segment: 0,
                unite: UNITE,
                cible: 8,
                rtaddr: service[0],
                gsts: (s.registres[3] >> 32) as u32,
                perimetre: [4; 32],
            },
            consommateurs: &consommateurs,
            irq: &[],
            reservations: &[],
        },
        voisins: &[voisin],
        protegees: &protegees,
        registres_bar: &[8, 24].map(|rid| p::RegistresBar {
            adresse: adresse(rid),
            mots: if rid == 8 {
                &[0x80000000, 0, 0, 0, 0, 0]
            } else {
                &[0; 6]
            },
        }),
        barres: &[p::AffectationBar {
            adresse: adresse(8),
            pci: BAR,
        }],
        decodages: &[p::Fenetre {
            pci: BAR,
            cpu: BAR.debut,
        }],
        routes: &[(24, 5, 0x51)],
        stockage: [6; 32],
        garde: [9; 32],
    };
    let pci = if alx {
        (0xe0a1_1969, 0x0200_0010)
    } else {
        (0x15fc_8086, 0x0200_0020)
    };

    let bail = p::Bail {
        source: adresse(8),
        incarnation: 1,
        bar: BAR,
        epoque: 1,
        titulaire: s.pid,
        demarrage: s.courte,
        pci,
        service,
        did: 1,
        index: 6,
        vecteur: 0x56,
    };
    let mut banc = Banc {
        stable: s.stable,
        a: p,
        b: bail,
        cartes: pages,
        gel: None,
        dettes: [1; 5],
        journal: RefCell::new(p::Chronique::nouvelle(p.vue.lien, p.garde)),
        temps: Cell::new(0),
        operations: 0,
        #[cfg(feature = "ethernet-oem-amont-ram")]
        sortie: None,
        #[cfg(feature = "ethernet-oem-amont-ram")]
        detache: false,
        reserve: false,
        ferme: false,
        rang: 0,
        invalide: Cell::new(false),
    };
    let preuve = c::produire(&inv, &mut banc, AGENTS, p, bail, pages, &[], false);
    // Témoins de la coopération RAM, sans relation avec la clé finale
    // du chargeur. Ils sont recoupés par recevoir puis par le gestionnaire.
    #[cfg(feature = "ethernet-oem-amont-ram")]
    let usages = (
        banc.sortie,
        banc.detache && banc.dettes == [0; 5],
        banc.gel.is_some_and(|g| g.cible == AGENTS) && !banc.invalide.get(),
    );
    p.vue.lien.carte_finale = SORTIES[1].1;
    banc.a = p;
    let carte = [0u64, 0xfed90000, 0, 1, 0].map(u64::to_le_bytes);
    let designation = || Designation {
        epoque: Epoque {
            boot: s.longue,
            generation: 1,
            cle_efi: 40,
            producteur: [3; 32],
        },
        carte: carte.as_flattened(),
        pas: 40,
        enfant: Enfant {
            racine: (0x6a00_0000, 0x1a42_0000),
            bar: (BAR.debut, BAR.octets),
            adresse: (0, 0, 8),
            ident: pci.0,
            classe: pci.1,
        },
        agents: AGENTS,
        patrimoine: p,
        bail,
        lot: &attendues,
        destination: 1,
        canal: s.canal,
    };
    let resultat = preuve.ok_or("cooperation producteur").and_then(|preuve| {
        let mut d = designation();
        match s.cas {
            1 => d.epoque.boot[31] ^= 1,
            3 => d.enfant.adresse.2 = 16,
            4 => d.epoque.generation = 2,
            _ => (),
        }
        let mut piece = if s.cas == 2 {
            None
        } else {
            s.periode.simuler(
                d,
                #[cfg(feature = "ethernet-oem-amont-ram")]
                s.amont,
            )
        };
        let suivi = recevoir(
            &mut piece,
            &inv,
            preuve,
            &SORTIES,
            1,
            &mut banc,
            p,
            &[],
            false,
            token,
            recu,
        )?;
        if s.cas == 0 {
            if piece.is_some() || s.periode.simuler(
                designation(),
                #[cfg(feature = "ethernet-oem-amont-ram")]
                s.amont,
            ).is_some() {
                return Err("double emission");
            }
            crate::hal::log(format_args!(
                "REMISE piece pid={} canal={} seconde=refusee",
                s.pid, s.canal
            ));
        }
        crate::projection_fermee::avec_unite(
            alx,
            s.registres,
            s.longue,
            s.cas == 5,
            #[cfg(feature = "ethernet-oem-amont-ram")]
            s.amont,
            #[cfg(feature = "ethernet-oem-amont-ram")]
            &|| s.periode.continue_jusque_ici(),
            #[cfg(feature = "ethernet-oem-amont-ram")]
            usages,
            |etat| suivi.confronter(etat),
            |suivi, mac| {
                #[cfg(feature = "ethernet-oem-amont-ram")]
                if s.amont.variante() == 33 {
                    // Injection entre la dernière lecture interceptée et le
                    // contrôle du domaine. Les valeurs d'époque restent les mêmes.
                    s.periode.rompre();
                }
                if s.cas == 6 {
                    // L'événement est mémorisé par le détenteur, même après
                    // restauration apparente de l'époque annoncée par la source.
                    s.periode.rompre();
                }
                suivi.controler(mac, canal, cle, regie, lot)
            },
        )
    });
    let temps = usize::try_from(banc.temps.get()).map_err(|_| "compteur intervalles")?;
    s.bilan.set([banc.operations, banc.rang, temps]);
    resultat?;
    if !banc.ferme || !banc.reserve || banc.gel.is_some() || banc.invalide.get() || !(s.stable)() {
        return Err("continuite de la remise perdue");
    }
    Ok(())
}
