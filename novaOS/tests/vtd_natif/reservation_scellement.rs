// SPDX-License-Identifier: MIT
// Banc hôte uniquement. Un transfert supplémentaire pendant le premier
// TX. Ni recherche de destinataire ni traduction nouvelle à la livraison.
// Les allocations sont celles du test et le veto final reste armé.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
enum CanalAncien {
    Lecture,
    Interruption,
}
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
enum LivraisonAncienne {
    Avant,
    Inconnue,
    Apres,
}

enum Envoi {
    Lecture {
        page: Region,
        position: usize,
        attendu: [u8; 64],
    },
    Interruption {
        cause: u32,
        entree: [u64; 2],
    },
}

struct Vol {
    origine: acquits::Cible,
    moment: LivraisonAncienne,
    envoi: Envoi,
    livre: AtomicBool,
    scelle: AtomicBool,
}

impl Vol {
    fn engager(
        bus: &BusDuLot,
        origine: acquits::Cible,
        canal: CanalAncien,
        moment: LivraisonAncienne,
        cause: u32,
        attendu: [u8; 64],
    ) -> Self {
        // La requête de lecture supplémentaire du même tampon est traduite
        // avant fermeture. La réponse seule est différée. Pour l'IRQ, mettre
        // en file une deuxième émission de la cause observée avant son avis.
        let envoi = match canal {
            CanalAncien::Lecture => {
                let (page, position) = bus.resoudre(TX, attendu.len(), 1).unwrap();
                assert_eq!(position, 0);
                Envoi::Lecture {
                    page,
                    position,
                    attendu,
                }
            }
            CanalAncien::Interruption => {
                let slot = UNITES.lock();
                let u = &slot[0];
                let d = &u.domaines[0];
                assert!(d.token == Some(bus.0) && d.route == Some((origine.vecteur, 1)));
                assert!(
                    d.titulaire == origine.titulaire
                        && d.incarnation == origine.incarnation
                        && d.epoque == origine.epoque
                        && d.sid == origine.sid
                );
                let table = u.service[2].mem;
                let off = usize::from(origine.index) * 16;
                let entree = [table.r64(off), table.r64(off + 8)];
                assert_eq!(
                    entree,
                    [
                        (1 << 40) | (u64::from(origine.vecteur) << 16) | 1,
                        (1 << 18) | u64::from(origine.sid)
                    ]
                );
                assert_eq!(
                    cause,
                    if origine.pci.0 == 0xe0a11969 {
                        0x8000
                    } else {
                        1
                    }
                );
                Envoi::Interruption { cause, entree }
            }
        };
        println!(
            "VOL depart canal={canal:?} fin={moment:?} pid={} inc={} epoque={} sid={} did={} index={} vecteur={} rang=1",
            origine.titulaire,
            origine.incarnation,
            origine.epoque,
            origine.sid,
            origine.did,
            origine.index,
            origine.vecteur
        );
        Self {
            origine,
            moment,
            envoi,
            livre: false.into(),
            scelle: false.into(),
        }
    }

    fn livrer(&self, regie: &Regie) {
        let suivi = &regie.suivi;
        assert!(regie.transport().cible == self.origine);
        assert_eq!(bilan(), regie.initial);
        assert_eq!(suivi.nombre(), 2);
        let apres = suivi.scelle_avec(2);
        assert!(apres || suivi.gele_avec(2));
        assert_eq!(apres, self.moment == LivraisonAncienne::Apres);
        assert!(!self.livre.swap(true, SeqCst));
        match &self.envoi {
            Envoi::Lecture {
                page,
                position,
                attendu,
            } => {
                // Allocation privée toujours retenue. La lecture s'achève
                // ici, sans résoudre à nouveau l'IOVA, même après retrait.
                let retour: [u8; 64] = core::array::from_fn(|i| page.r8(*position + i));
                assert_eq!(&retour, attendu);
                println!(
                    "VOL arrivee DMA inc={} scelle={apres} octets_exacts={}",
                    self.origine.incarnation,
                    retour.len()
                );
            }
            Envoi::Interruption { cause, entree } => {
                suivi.signaler(true);
                assert!(suivi.incident() && suivi.nombre() == 2);
                println!(
                    "VOL arrivee IRQ inc={} scelle={apres} cause={cause:x} irte={entree:x?} incident=true compte=2",
                    self.origine.incarnation
                );
            }
        }
    }

    fn verifier(&self, o: &Observateur, qi: &[u64]) {
        let inconnu = self.moment == LivraisonAncienne::Inconnue;
        let apres = self.moment == LivraisonAncienne::Apres;
        let dma = matches!(self.envoi, Envoi::Lecture { .. });
        assert_eq!(self.livre.load(SeqCst), !inconnu);
        assert_eq!(self.scelle.load(SeqCst), apres || (dma && !inconnu));
        if apres || (dma && !inconnu) {
            assert_eq!(qi, [48, 80, 112, 160, 208]);
        } else {
            assert_eq!(qi, [48, 80]);
        }
        let slot = UNITES.lock();
        let u = &slot[0];
        let d = &u.domaines[0];
        assert!(
            d.quarantaine
                && d.titulaire == self.origine.titulaire
                && d.incarnation == self.origine.incarnation
                && d.epoque == self.origine.epoque
        );
        assert_eq!(o.soldes(), [1; 6]);
        assert_eq!(o.acquittes.load(SeqCst), 2);
        voisin(u);
        println!(
            "VOL decision inc={} livre={} scelle={} cadres={} tables={} rendu=0 voisin=intact",
            self.origine.incarnation,
            self.livre.load(SeqCst),
            self.scelle.load(SeqCst),
            d.pages.len(),
            d.arbre.len()
        );
    }
}

#[test]
fn fins_des_operations_anterieures() {
    for alx in [false, true] {
        for canal in [CanalAncien::Lecture, CanalAncien::Interruption] {
            for borne in [
                LivraisonAncienne::Avant,
                LivraisonAncienne::Inconnue,
                LivraisonAncienne::Apres,
            ] {
                std::thread::spawn(move || exercer_actif(alx, ActCas::Vol(canal, borne)))
                    .join()
                    .unwrap();
            }
        }
    }
}
