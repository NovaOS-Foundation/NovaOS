// SPDX-License-Identifier: MIT
// Profil Q35 fermé. Le superviseur garde les désignations et la période.
// Seul Domain.oem détient le reçu après confier_oem.
use super::*;
use crate::hardware::physical_dma::continuite::{
    Periode,
    invitee::{self, Source},
};

#[derive(PartialEq)]
struct Etat {
    service: [u64; 5],
    registres: [u64; 8],
    voisin: (u64, u64),
    tables: [u64; 5],
}

fn relever(u: &Unite, c: C) -> Option<Etat> {
    let [d, v] = u.domaines.as_slice() else {
        return None;
    };
    let [nic] = d.identites.as_slice() else {
        return None;
    };
    let carte = if c.pci == (ALX[0].1, ALX[2].1) {
        ALX
    } else {
        TGP
    };
    let [page] = v.pages.as_slice() else {
        return None;
    };
    let [f] = v.feuilles.as_slice() else {
        return None;
    };
    let mut tables = [0; 5];
    if d.arbre.len() != tables.len() {
        return None;
    }
    for (pa, t) in tables.iter_mut().zip(&d.arbre) {
        *pa = t.pa;
    }
    (u.laboratoire.is_some()
        && u.disponible.get()
        && u.base == c.unite
        && u.boot == c.boot
        && u.segment == c.segment
        && u.sequence == 0
        && u.queue == 0
        && d.sid == 8
        && d.sid == c.sid
        && d.did == 1
        && d.did == c.did
        && d.titulaire == c.titulaire
        && d.epoque == c.epoque
        && d.incarnation == c.incarnation
        && d.irq == Some((usize::from(c.index), c.vecteur))
        && !d.did_present
        && d.route.is_none()
        && !d.emprunt
        && !d.moteurs
        && d.destination_privee == Some(1)
        && d.alias.as_slice() == [c.sid]
        && nic.commande == 0x402
        && carte.iter().all(|&(i, x)| nic.vue.r32(usize::from(i)) == x)
        && u.service[1].mem.r64(8 * 16) == 0
        && u.service[1].mem.r64(8 * 16 + 8) == 0
        && u.service[2].mem.r64(6 * 16) == 0
        && u.service[2].mem.r64(6 * 16 + 8) == 0
        && v.sid == 24
        && v.did == 3
        && v.titulaire == 24
        && v.alias.as_slice() == [24]
        && v.did_present
        && v.moteurs
        && v.route == Some((0x51, 3))
        && !v.quarantaine
        && v.irq == Some((5, 0x51))
        && v.identites.first()?.id == 0x29228086
        && page.mem.r64(0) == 0xabc123
        && f.cadre == page.pa
        && f.iova == TX
        && f.droits == 1
        && u.service[1].mem.r64(24 * 16) == v.arbre.first()?.pa | 1
        && u.service[1].mem.r64(24 * 16 + 8) == (3 << 8) | 2
        && u.service[2].mem.r64(80) == (3 << 40) | (0x51 << 16) | 1
        && u.service[2].mem.r64(88) == (1 << 18) | 24)
        .then_some(())?;
    u.verifier().ok()?;
    Some(Etat {
        service: u.service.map(|f| f.pa),
        registres: [0, 8, 16, 24, 32, 48, 0x90, 0xb8].map(|i| u.registres.r64(i)),
        voisin: (f.iova, page.pa),
        tables,
    })
}

pub(crate) struct SuiviFerme {
    etat: Etat,
    pages: Vec<u64>,
    periode: Periode,
    cible: C,
    canal: u64,
    alx: bool,
    mesures: Cell<[usize; 3]>,
}

pub(crate) fn preparer(pid: u64, canal: u64, alx: bool) -> Option<(Recu, SuiviFerme)> {
    let n = 258 + usize::from(alx);
    let mut pages = Vec::new();
    pages.try_reserve_exact(n).ok()?;
    let periode = Periode::laboratoire();
    let token = installer(pid, alx, false).ok()?;
    // Sûreté : le modèle ne raccorde aucun bus à sa table. L'unité,
    // ses pages et la désignation du voisin restent réservées jusqu'à l'arrêt.
    let recu = unsafe { reserver(token, bases(alx), TX, RX, 1) }.ok()?;
    let c = recu.cible;
    let etat = {
        let slot = UNITES.lock();
        let [u] = slot.as_slice() else { return None };
        let etat = relever(u, c)?;
        let d = &u.domaines[0];
        (d.token == Some(token)
            && d.pages.len() == n
            && c.titulaire == pid
            && c.index == 6
            && c.vecteur == 0x56
            && c.incarnation == 1
            && c.epoque == 1
            && c.pci
                == if alx {
                    (ALX[0].1, ALX[2].1)
                } else {
                    (TGP[0].1, TGP[2].1)
                })
        .then_some(())?;
        for p in &d.pages {
            pages.push(p.pa);
        }
        etat
    };
    hal::log(format_args!(
        "OEM reserve pid={pid} canal={canal} unite={:x} incarnation={} epoque={} did={} index={} pages={} tables={} premier={:x} dernier={:x}",
        c.unite,
        c.incarnation,
        c.epoque,
        c.did,
        c.index,
        n,
        etat.tables.len(),
        pages[0],
        pages[n - 1]
    ));
    Some((
        recu,
        SuiviFerme {
            etat,
            pages,
            periode,
            cible: c,
            canal,
            alx,
            mesures: Cell::new([0; 3]),
        },
    ))
}

impl SuiviFerme {
    fn stable(&self) -> bool {
        let slot = UNITES.lock();
        let [u] = slot.as_slice() else { return false };
        if relever(u, self.cible).as_ref() != Some(&self.etat) {
            return false;
        }
        let d = &u.domaines[0];
        d.token.is_some() && d.pages.iter().map(|p| p.pa).eq(self.pages.iter().copied())
    }

    #[cfg(feature = "ethernet-oem-amont-ram")]
    pub(crate) fn rattacher(
        &self, recu: &Recu, origine: &mut crate::amont::Passage, pid: u64, canal: u64,
    ) -> core::result::Result<crate::amont::Lien, &'static str> {
        let c = recu.cible;
        if self.cible != c || self.canal != canal || !self.stable() {
            return Err("domaine");
        }
        origine.rattacher(c.boot, self.alx, c.unite, c.titulaire, pid, canal)
    }

    pub(crate) fn verifier(
        &self,
        recu: &Recu,
        cas: u8,
        longue: [u8; 32],
        #[cfg(feature = "ethernet-oem-amont-ram")]
        amont: &crate::amont::Lien,
    ) -> core::result::Result<(), &'static str> {
        let source = Source {
            cas,
            alx: self.alx,
            courte: crate::boot_id::current().ok_or("epoque absente")?,
            longue,
            pid: self.cible.titulaire,
            canal: self.canal,
            unite: self.cible.unite,
            registres: self.etat.registres,
            service: self.etat.service,
            voisin: self.etat.voisin,
            pages: &self.pages,
            stable: &|| self.stable(),
            bilan: &self.mesures,
            periode: &self.periode,
            #[cfg(feature = "ethernet-oem-amont-ram")]
            amont,
        };
        let mut regie = Examen {
            garde: self,
            suivi: Suivi::neuf(),
            consulte: Cell::new(false),
        };
        let mut lot = LotExamine(self.cible);
        invitee::verifier(
            source,
            recu.token,
            recu,
            self.canal,
            &self.canal,
            &mut regie,
            &mut lot,
        )?;
        if !regie.consulte.get() || !self.continue_jusque_ici() {
            return Err("absence de confirmation au retour");
        }
        Ok(())
    }

    pub(crate) fn continue_jusque_ici(&self) -> bool {
        self.periode.continue_jusque_ici() && self.stable()
    }

    pub(crate) fn piece_emise(&self) -> bool {
        self.periode.piece_emise()
    }

    pub(crate) fn mesures(&self) -> [usize; 3] {
        self.mesures.get()
    }

    pub(crate) fn bilan(&self) {
        assert!(self.stable());
        let slot = UNITES.lock();
        let u = &slot[0];
        let d = &u.domaines[0];
        let depots = DEPOTS_RESEAU.load(SeqCst);
        assert_eq!(depots, 0);
        hal::log(format_args!(
            "FERME bilan pid={} unite={:x} pages={} tables={} index={:?} contexte={} route={} seq={} voisin=true depots={depots} rendu={} premier={:x} dernier={:x}",
            d.titulaire,
            u.base,
            d.pages.len(),
            d.arbre.len(),
            d.irq,
            d.did_present,
            d.route.is_some(),
            u.sequence,
            d.token.is_none(),
            d.pages[0].pa,
            d.pages.last().unwrap().pa
        ));
    }
}

// Régie limitée à l'examen de l'étape Avant. Aucun droit de suite.
// Les méthodes de retrait de l'interface commune sont toutes indisponibles.
struct LotExamine(C);
struct Examen<'a> {
    garde: &'a SuiviFerme,
    suivi: Suivi,
    consulte: Cell<bool>,
}
impl sceau::Exclusif for Examen<'_> {}
impl Publication<u64> for Examen<'_> {
    fn verifier_publication(
        &self,
        k: &u64,
        l: &LotExamine,
        canal: u64,
        c: C,
        dest: u32,
        m: &[Mapping],
        phase: Phase,
    ) -> Option<(u64, usize)> {
        let g = self.garde;
        (phase == Phase::Avant
            && !self.consulte.replace(true)
            && canal == g.canal
            && c == self.cible(k, l)?
            && dest == 1
            && m.iter()
                .map(|x| x.traduction.ram.debut)
                .eq(g.pages.iter().copied()))
        .then_some(BAR)
    }
    fn verifier_retrait_non_arme(
        &self,
        _: &u64,
        _: &LotExamine,
        _: u64,
        _: C,
        _: u32,
        _: &[Mapping],
        _: (u64, usize),
        _: BorneRetrait,
    ) -> Option<()> {
        None
    }
}
struct FileFermee;
impl acquits::File for FileFermee {
    fn vue(&self) -> Option<acquits::Vue<'_>> {
        None
    }
    fn enlever_route(&mut self) -> Option<()> {
        None
    }
    fn enlever_contextes(&mut self) -> Option<()> {
        None
    }
    fn soumettre(&mut self, _: &[u64]) -> Option<acquits::Recu> {
        None
    }
}
impl Autorite<u64> for Examen<'_> {
    type Lot = LotExamine;
    type Alias = [u16; 1];
    type Constat = ();
    fn alias(&self, k: &u64, l: &LotExamine) -> Option<Self::Alias> {
        Some([self.cible(k, l)?.sid])
    }
    fn cible(&self, k: &u64, l: &LotExamine) -> Option<C> {
        let g = self.garde;
        (*k == g.canal
            && l.0 == g.cible
            && g.periode.continue_jusque_ici()
            && crate::boot_id::current() == Some(l.0.boot))
        .then_some(l.0)
    }
    fn garde(&self, k: &u64, l: &LotExamine, pci: (u32, u32), bar: (u64, usize)) -> Option<()> {
        (self.cible(k, l)?.pci == pci && bar == BAR).then_some(())
    }
    fn irq(&self) -> &Suivi {
        &self.suivi
    }
    fn revoquer(&mut self, _: &u64) -> Option<()> {
        None
    }
    fn masquer_irq(&mut self, _: &u64) -> Option<()> {
        None
    }
    fn apres_ordre(&mut self, _: &u64, _: usize) -> Option<()> {
        None
    }
    fn drainer(&mut self, _: &u64) -> Option<()> {
        None
    }
    fn purger_irq(&mut self, _: &u64) -> Option<()> {
        None
    }
    fn unite(&mut self) -> impl acquits::File + '_ {
        FileFermee
    }
    fn corroborer(&self, _: &u64) -> Option<()> {
        None
    }
    fn fermer_sources(&mut self, _: &u64) -> Option<()> {
        None
    }
    fn solder_prets(&mut self, _: &u64, _: &(), _: &acquits::Fin<Self::Alias>) -> Option<()> {
        None
    }
    fn confirme_scellement(&self, _: &u64, _: &()) -> Option<()> {
        None
    }
    fn isoler(&mut self, _: &u64) {
        self.garde.periode.rompre()
    }
}
