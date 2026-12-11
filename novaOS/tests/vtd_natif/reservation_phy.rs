// SPDX-License-Identifier: MIT
// Transport Clause 22 intercepté dans les pages RAM du Port déjà pris.
use super::super::super::port_oem::retrait::{CanalPhy, TransportIdentite};
use reservation::IdentificationPhy;

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
enum CasPhy {
    Nominal,
    SansBranche,
    SansTitre,
    PageEtrangere,
    AgentsInconnus,
    FinInitialeInconnue,
    MoteurOccupe,
    SansFin,
    RetourAncien,
    EchoDiscordant,
    Erreur,
    FinPrecedenteDiscordante,
    IdentiteVide,
    Rupture,
    FermetureRetour,
}

struct SondePhy {
    cas: CasPhy,
    // Pièces du modèle établies au transfert, indépendantes du mot MDIO.
    exclusif: Option<acquits::Cible>,
    derniere_transaction_remise: Option<u64>,
    commandes: AtomicUsize,
    lectures: AtomicUsize,
    ruptures: AtomicUsize,
}

struct MdioIntercepte<'a> {
    mac: &'a Transport,
    sonde: &'a SondePhy,
    offset: usize,
    en_cours: Option<(u64, u8)>,
    dernier: u64,
    tours: usize,
}

impl CanalPhy for MdioIntercepte<'_> {
    fn garde(&self, c: acquits::Cible, n: u64) -> Option<()> {
        (c == self.mac.cible && matches!(n, 1 | 2) && self.sonde.ruptures.load(SeqCst) == 0)
            .then_some(())
    }
    fn demander(&mut self, n: u64, r: u8, cmd: u32) -> Option<()> {
        // Attendus indépendants du constructeur privilégié.
        let attendu = match (self.mac.alx, r) {
            (false, 2) => 0x0842_0000,
            (false, 3) => 0x0843_0000,
            (true, 2) => 0x07a2_0000,
            (true, 3) => 0x07a3_0000,
            _ => return None,
        };
        assert_eq!(n, self.dernier + 1);
        assert_eq!(u64::from(r), n + 1);
        assert_eq!(cmd, attendu);
        assert!(self.en_cours.is_none());
        self.mac.bar.poser(self.offset, cmd);
        self.en_cours = Some((n, r));
        self.tours = 0;
        self.sonde.commandes.fetch_add(1, SeqCst);
        Some(())
    }
    fn relire(&mut self) -> Option<(u64, u32)> {
        let (n, r) = self.en_cours?;
        let mot = self.mac.bar.lire(self.offset);
        assert_eq!((mot >> 16) & 31, u32::from(r));
        self.sonde.lectures.fetch_add(1, SeqCst);
        self.tours += 1;
        if self.tours == 1 || self.sonde.cas == CasPhy::SansFin {
            return Some((n, mot));
        }
        let donnees = match (self.mac.alx, r) {
            (false, 2) => 0x1234,
            (false, 3) => 0xa5bc,
            (true, 2) => 0x3456,
            (true, 3) => 0x789b,
            _ => return None,
        };
        let donnees = if self.sonde.cas == CasPhy::IdentiteVide {
            0
        } else {
            donnees
        };
        let mut reponse = donnees
            | if self.mac.alx {
                mot & !(1 << 23)
            } else {
                mot | (1 << 28)
            };
        match self.sonde.cas {
            CasPhy::EchoDiscordant => reponse ^= 1 << 16,
            CasPhy::Erreur => reponse = u32::MAX,
            _ => {}
        }
        self.mac.bar.poser(self.offset, reponse);
        self.en_cours = None;
        self.dernier = n;
        if self.sonde.cas == CasPhy::FermetureRetour && r == 3 {
            ipc::fermer_au_retour_phy();
        }
        Some((
            if self.sonde.cas == CasPhy::RetourAncien {
                n - 1
            } else {
                self.dernier
            },
            self.mac.bar.lire(self.offset),
        ))
    }
}
impl TransportIdentite for MdioIntercepte<'_> {
    fn derniere_fin(&mut self) -> Option<(u64, u32)> {
        let mut mot = self.mac.bar.lire(self.offset);
        if self.dernier == 1 {
            match self.sonde.cas {
                CasPhy::Rupture => {
                    self.sonde.ruptures.fetch_add(1, SeqCst);
                }
                CasPhy::FinPrecedenteDiscordante => mot ^= 1,
                _ => {}
            }
        }
        Some((self.dernier, mot))
    }
}
impl IdentificationPhy<u64> for Regie {
    fn droit_identification(
        &self,
        k: &u64,
        lot: &Lot,
        t: &Intervalle,
        v: &VuePubliee<'_>,
        registre: (u64, usize),
    ) -> Option<()> {
        let m = self.transport();
        let s = self.phy.as_ref()?;
        let o = if m.alx { 0x1414 } else { 0x20 };
        let bus = if s.cas == CasPhy::PageEtrangere {
            v.bar.0 + 4096
        } else {
            v.bar.0
        };
        (self.verifier_lot(k, lot, v.canal, v.cible, v.destination, v.cartes)? == v.bar
            && v.cible == m.cible
            && s.exclusif == Some(v.cible)
            && registre == (bus + o as u64, m.bar.adresse() + o)
            && s.cas != CasPhy::SansTitre
            && t.historique.ruptures.load(SeqCst) == t.origine
            && s.ruptures.load(SeqCst) == 0)
            .then_some(())
    }
    fn canal_identification(
        &self,
        c: acquits::Cible,
        registre: (u64, usize),
    ) -> Option<impl TransportIdentite + '_> {
        let m = self.transport();
        let s = self.phy.as_ref()?;
        let o = if m.alx { 0x1414 } else { 0x20 };
        assert_eq!(m.cible, c);
        assert_eq!(registre, (0x80000000 + o as u64, m.bar.adresse() + o));
        Some(MdioIntercepte {
            mac: m,
            sonde: s,
            offset: o,
            en_cours: None,
            dernier: s.derniere_transaction_remise?,
            tours: 0,
        })
    }
}

fn exercer_identification(alx: bool, cas: CasPhy) {
    use CasPhy::*;
    let (token, lot) = preparer(alx, Panne::Aucune);
    let initial = bilan();
    let c = lot.cible;
    let s = Arc::new(SondePhy {
        cas,
        exclusif: (cas != AgentsInconnus).then_some(c),
        derniere_transaction_remise: (cas != FinInitialeInconnue).then_some(0),
        commandes: 0.into(),
        lectures: 0.into(),
        ruptures: 0.into(),
    });
    let h = Arc::new(SondePlan {
        cas: CasPlan::Nominal,
        historique: Arc::default(),
        adresse: 0.into(),
        prises: 0.into(),
        controles: 0.into(),
        ecrits: 0.into(),
        lus: 0.into(),
    });
    let preuve = Intervalle {
        origine: 0,
        historique: h.historique.clone(),
        veto: None,
    };
    let mut r = regie(None);
    let mut mac = Transport::neuf(c, alx, Faute::Aucune);
    let plan = reservation::Proposition(c, mac.attendu());
    let o = if alx { 0x1414 } else { 0x20 };
    // État initial représenté, fixé avant la publication.
    let etat = match (alx, cas == MoteurOccupe) {
        (true, true) => 1 << 27,
        (false, false) => 1 << 28,
        _ => 0,
    };
    mac.bar.poser(o, etat);
    mac.sonde = Some(h.clone());
    r.ram = Some(mac);
    r.phy = Some(s.clone());
    let objet = if cas == SansBranche {
        Detention::avec_anneaux(71, r, lot, preuve)
    } else {
        Detention::avec_identification(71, r, lot, preuve)
    };
    assert_eq!(ipc::installer(Box::new(objet)), Issue::Publie);
    assert_eq!(ipc::identifier_phy(), Issue::Refus);
    assert_eq!(ipc::programmer_detenu(plan), Issue::Programme);
    ipc::refuser_phy_etranger();
    let issue = ipc::identifier_phy();
    let (cmd, lectures) = (s.commandes.load(SeqCst), s.lectures.load(SeqCst));
    let attendu = match cas {
        SansBranche | SansTitre | PageEtrangere | AgentsInconnus | FinInitialeInconnue
        | MoteurOccupe => (0, 0),
        SansFin => (1, 4),
        RetourAncien | EchoDiscordant | Erreur | FinPrecedenteDiscordante | Rupture => (1, 2),
        Nominal | IdentiteVide | FermetureRetour => (2, 4),
    };
    assert_eq!((cmd, lectures), attendu, "{alx} {cas:?} {issue:?}");
    match cas {
        Nominal => {
            assert_eq!(
                issue,
                Issue::Identifie(if alx { 0x3456_789b } else { 0x1234_a5bc })
            );
            assert_eq!(ipc::identifier_phy(), Issue::Refus);
            assert_eq!(ipc::reprendre(), Issue::Maintenu);
            ipc::fermeture();
        }
        SansBranche => {
            assert_eq!(issue, Issue::Refus);
            ipc::fermeture();
        }
        _ => assert!(matches!(issue, Issue::Conserve(_)), "{cas:?} {issue:?}"),
    }
    let n = if alx { 259 } else { 258 };
    ipc::conserve(n);
    assert_eq!(ipc::identifier_phy(), Issue::Refus);
    assert_eq!(s.commandes.load(SeqCst), cmd);
    assert!(ouvrir(NIC, 8).is_err());
    let slot = UNITES.lock();
    voisin(&slot[0]);
    let d = &slot[0].domaines[0];
    assert_eq!(d.token, Some(token));
    assert!(d.did_present && !d.moteurs && !d.emprunt);
    assert_eq!(
        (d.pages.len(), d.arbre.len(), d.irq),
        (n, 5, Some((6, 0x56)))
    );
    assert_eq!(bilan(), initial);
    assert_eq!(h.prises.load(SeqCst), 1);
    println!(
        "PHY alx={alx} cas={cas:?} issue={issue:?} offset={o:#x} largeur=32 depots={cmd} lectures={lectures} pages={n} tables=5 rendu=0 voisin=ok"
    );
}

#[test]
fn identification_phy_sous_detention() {
    use CasPhy::*;
    for alx in [false, true] {
        for cas in [
            Nominal,
            SansBranche,
            SansTitre,
            PageEtrangere,
            AgentsInconnus,
            FinInitialeInconnue,
            MoteurOccupe,
            SansFin,
            RetourAncien,
            EchoDiscordant,
            Erreur,
            FinPrecedenteDiscordante,
            IdentiteVide,
            Rupture,
            FermetureRetour,
        ] {
            std::thread::spawn(move || exercer_identification(alx, cas))
                .join()
                .unwrap();
        }
    }
}
