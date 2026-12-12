// SPDX-License-Identifier: MIT
// Transport Clause 22 intercepté dans les pages RAM du Port déjà pris.
use super::super::super::port_oem::{Moteur, retrait::TransportIdentite};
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
    MoteurEmprunte,
    PortAbsent,
    PortOccupe,
    DepotOmis,
    DepotPerdu,
    RetourOmis,
    PrisePerdue,
    ReposPerdu,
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
    acces: AtomicUsize,
    io: AtomicUsize,
    depots: AtomicUsize,
    commandes: AtomicUsize,
    progres: AtomicUsize,
    lectures: AtomicUsize,
    ruptures: AtomicUsize,
}

struct MdioIntercepte<'a> {
    mac: &'a Transport,
    sonde: &'a SondePhy,
    // Un seul propriétaire du moteur, y compris entre deux accès brefs au Port.
    _exclusif: std::cell::RefMut<'a, ()>,
    offset: usize,
    en_cours: Option<(u64, u8)>,
    dernier: u64,
    tours: usize,
}

impl TransportIdentite for MdioIntercepte<'_> {
    fn garde(&self, c: acquits::Cible, n: u64) -> Option<()> {
        (c == self.mac.cible && matches!(n, 1 | 2) && self.sonde.ruptures.load(SeqCst) == 0)
            .then_some(())
    }
    fn apres_depot(&mut self, n: u64, r: u8) -> Option<()> {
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
        assert_eq!(self.mac.bar.lire(self.offset), attendu);
        self.sonde.depots.fetch_add(1, SeqCst);
        // Le dépôt a été exécuté. Simuler une commande non prise en compte
        // avant que le contrôleur ne puisse la consommer.
        if self.sonde.cas == CasPhy::DepotPerdu {
            self.mac
                .bar
                .poser(self.offset, if self.mac.alx { 0 } else { 1 << 28 });
        }
        (self.mac.bar.lire(self.offset) == attendu).then_some(())?;
        assert!(self.en_cours.is_none());
        self.en_cours = Some((n, r));
        self.tours = 0;
        self.sonde.commandes.fetch_add(1, SeqCst);
        Some(())
    }
    fn progresser(&mut self) -> Option<u64> {
        let (n, r) = self.en_cours?;
        let mot = self.mac.bar.lire(self.offset);
        assert_eq!((mot >> 16) & 31, u32::from(r));
        self.sonde.progres.fetch_add(1, SeqCst);
        self.tours += 1;
        if self.tours == 1 || self.sonde.cas == CasPhy::SansFin {
            return Some(n);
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
        Some(if self.sonde.cas == CasPhy::RetourAncien {
            n - 1
        } else {
            self.dernier
        })
    }
    fn derniere_fin(&mut self) -> Option<u64> {
        if self.dernier == 1 {
            match self.sonde.cas {
                CasPhy::Rupture => {
                    self.sonde.ruptures.fetch_add(1, SeqCst);
                }
                CasPhy::FinPrecedenteDiscordante => {
                    let mot = self.mac.bar.lire(self.offset);
                    self.mac.bar.poser(self.offset, mot ^ 1);
                }
                _ => {}
            }
        }
        Some(self.dernier)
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
        // Les vérifications précédentes (dont consulter_port) n'ont pas
        // effectué d'E/S depuis le dernier accès explicitement autorisé.
        let p = m.port.try_borrow().ok()?;
        assert_eq!(p.as_ref()?.io_locales.load(SeqCst), s.io.load(SeqCst));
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
    fn avec_moteur(&self, action: impl FnOnce(Moteur<'_, '_, u64>) -> Option<()>) -> Option<()> {
        use CasPhy::*;
        let t = self.transport();
        let s = self.phy.as_ref()?;
        let i = s.acces.fetch_add(1, SeqCst);
        assert!(t.moteur.try_borrow_mut().is_err());
        let _occupe = if s.cas == PortOccupe && i == 0 {
            Some(t.port.try_borrow_mut().ok()?)
        } else {
            None
        };
        match (s.cas, i) {
            (PortAbsent, 0) => {
                let p = t.port.try_borrow_mut().ok()?.take()?;
                assert!(t.ecarte.try_borrow_mut().ok()?.replace(p).is_none());
            }
            // Le transport annonce le succès mais omet le rappel effectif.
            (DepotOmis, 1) | (RetourOmis, 3) => return Some(()),
            (PrisePerdue, 1) if t.alx => t.cfg.poser(4, 0x80100002),
            (PrisePerdue, 1) => t.bar.poser(0xf00, 0),
            (ReposPerdu, 1) if t.alx => t.bar.poser(0x1410, 1),
            (ReposPerdu, 1) => t.bar.poser(0x5f04, 0),
            _ => {}
        }
        let garde = t.port.try_borrow().ok()?;
        let port = garde.as_ref()?;
        let h = t.sonde.as_ref()?;
        assert_eq!(h.adresse.load(SeqCst), std::ptr::from_ref(port).addr());
        assert_eq!(t.emprunts.get(), 1);
        assert!(!t.actif.get());
        let avant = s.io.load(SeqCst);
        assert_eq!(port.io_locales.load(SeqCst), avant);
        action(port.moteur_identification())?;
        let apres = port.io_locales.load(SeqCst);
        assert!(apres > avant);
        s.io.store(apres, SeqCst);
        // Une progression du contrôleur peut précéder un prêt omis. Ne
        // compter alors aucune lecture supplémentaire du mot de retour.
        if s.progres.load(SeqCst) != s.lectures.load(SeqCst) {
            assert_eq!(s.progres.load(SeqCst), s.lectures.fetch_add(1, SeqCst) + 1);
        }
        if s.cas == FermetureRetour && i == 7 {
            // Le dernier mot a été lu. Les trois contrôles restants
            // précèdent la fermeture injectée au retour dans le dépôt.
            assert_eq!(s.lectures.load(SeqCst), 4);
            ipc::fermer_au_retour_phy();
        }
        Some(())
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
        let _concurrent = if s.cas == CasPhy::MoteurEmprunte {
            Some(m.moteur.try_borrow_mut().ok()?)
        } else {
            None
        };
        Some(MdioIntercepte {
            _exclusif: m.moteur.try_borrow_mut().ok()?,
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
        acces: 0.into(),
        io: 0.into(),
        depots: 0.into(),
        commandes: 0.into(),
        progres: 0.into(),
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
    assert_eq!(s.acces.load(SeqCst), 0);
    let issue = ipc::identifier_phy();
    let acces = s.acces.load(SeqCst);
    let progres = s.progres.load(SeqCst);
    let depots = s.depots.load(SeqCst);
    let (cmd, lectures) = (s.commandes.load(SeqCst), s.lectures.load(SeqCst));
    let attendu = match cas {
        SansBranche | SansTitre | PageEtrangere | AgentsInconnus | FinInitialeInconnue
        | MoteurOccupe | MoteurEmprunte | PortAbsent | PortOccupe | DepotOmis | DepotPerdu
        | PrisePerdue | ReposPerdu => (0, 0),
        SansFin => (1, 4),
        RetourOmis => (1, 1),
        RetourAncien | EchoDiscordant | Erreur | FinPrecedenteDiscordante | Rupture => (1, 2),
        Nominal | IdentiteVide | FermetureRetour => (2, 4),
    };
    assert_eq!((cmd, lectures), attendu, "{alx} {cas:?} {issue:?}");
    assert_eq!(progres, lectures + usize::from(cas == RetourOmis));
    assert_eq!(depots, cmd + usize::from(cas == DepotPerdu));
    let demandes = match cas {
        SansBranche | SansTitre | PageEtrangere | AgentsInconnus | FinInitialeInconnue
        | MoteurEmprunte => 0,
        PortAbsent | PortOccupe | MoteurOccupe => 1,
        PrisePerdue | ReposPerdu | DepotOmis | DepotPerdu => 2,
        RetourOmis | RetourAncien | EchoDiscordant | Erreur | Rupture => 4,
        FinPrecedenteDiscordante => 5,
        SansFin => 6,
        Nominal | IdentiteVide | FermetureRetour => 8,
    };
    assert_eq!(acces, demandes, "{alx} {cas:?} {issue:?}");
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
    assert_eq!(s.acces.load(SeqCst), acces);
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
        "PHY alx={alx} cas={cas:?} issue={issue:?} offset={o:#x} largeur=32 depots={depots} lectures={lectures} demandes={acces} consommes={cmd} progres={progres} pages={n} tables=5 rendu=0 voisin=ok"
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
            MoteurEmprunte,
            PortAbsent,
            PortOccupe,
            DepotOmis,
            DepotPerdu,
            RetourOmis,
            PrisePerdue,
            ReposPerdu,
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
