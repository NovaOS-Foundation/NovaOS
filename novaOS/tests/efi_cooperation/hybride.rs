// SPDX-License-Identifier: MIT
// Profil Q35 privé. Toutes les E/S du stockage restent sur le fil superviseur.
use super::*;
use core::sync::atomic::AtomicU8;
use novaos_vtd_multi::remise_plateforme::partage::voisin::Commande;
pub(super) use novaos_vtd_multi::remise_plateforme::partage::voisin::Lecture;

fn tsc() -> u64 {
    unsafe { core::arch::x86_64::_rdtsc() }
}

pub(super) struct Soumission {
    commande: Commande,
    opcode: u8,
    lba: u64,
    blocs: u32,
    instant: u64,
}
pub(super) fn soumission(p: usize, sq: usize, i: usize) -> Soumission {
    let (commande, opcode, lba, blocs) = if NV {
        let q = sq + 64 * i;
        let w = r(q);
        (
            Commande::Nvme {
                nsid: r(q + 4),
                sqid: 1,
                cid: (w >> 16) as u16,
            },
            w as u8,
            u64::from(r(q + 40)) | u64::from(r(q + 44)) << 32,
            (r(q + 48) & 65535) + 1,
        )
    } else {
        let q = p + 8192;
        (
            Commande::Ahci { port: 0, slot: 0 },
            (r(q) >> 16) as u8,
            u64::from(r(q + 4) & 0xffffff) | u64::from(r(q + 8) & 0xffffff) << 24,
            r(q + 12) & 65535,
        )
    };
    Soumission {
        commande,
        opcode,
        lba,
        blocs,
        instant: tsc(),
    }
}
impl Soumission {
    pub(super) fn completion(self, p: usize, i: usize, cq: usize, etat: u32) -> Lecture {
        // NVMe ne retourne pas le NSID. La SQ identifiée dans le CQE relie ce CID à notre commande.
        // AHCI : emplacement unique CI[0], PRDBC, FIS et ISR ont été relus par lancer().
        let (retour, statut) = if NV {
            (
                Commande::Nvme {
                    nsid: r(p + 8192 + 64 * i + 4),
                    sqid: (r(cq + 8) >> 16) as u16,
                    cid: etat as u16,
                },
                (etat >> 17) as u16,
            )
        } else {
            (
                Commande::Ahci { port: 0, slot: 0 },
                (get(0x120) & 0x89) as u16,
            )
        };
        let donnees = core::array::from_fn(|j| unsafe {
            ((p + 16384 + 512 * (i + 1) + j) as *const u8).read_volatile()
        });
        Lecture {
            commande: self.commande,
            opcode: self.opcode,
            lba: self.lba,
            nombre_blocs: self.blocs,
            soumise: self.instant,
            terminee: tsc(),
            retour,
            statut,
            donnees,
        }
    }
}

// Un exemplaire dans la Trace détenue par le lot et le titulaire épinglé.
// 0 avant référence, 1 publié autorisable, 2 lecture en activité, 3 retrait fermé aux
// nouvelles opérations, 4 observation terminale acquise, 5 veto, 6 veto favorable consommé.
pub(crate) struct Veto {
    pub(crate) identite: [u64; 16],
    phase: AtomicU8,
}
impl Veto {
    pub(crate) fn neuf(identite: [u64; 16]) -> Self {
        Self {
            identite,
            phase: AtomicU8::new(0),
        }
    }
    pub(crate) fn phase(&self) -> u8 {
        self.phase.load(SeqCst)
    }
    pub(crate) fn ouvrir_retrait(&self) -> bool {
        self.avancer(2, 3)
    }
    pub(crate) fn autoriser_rendu(&self) -> bool {
        self.avancer(4, 6)
    }
    fn avancer(&self, avant: u8, apres: u8) -> bool {
        self.phase
            .compare_exchange(avant, apres, SeqCst, SeqCst)
            .is_ok()
    }
}

fn uart(port: u16) -> u8 {
    let x: u8;
    unsafe { core::arch::asm!("in al,dx", in("dx") port, out("al") x) }
    x
}
fn recevoir() -> Option<u8> {
    let debut = tsc();
    while uart(0x5e5) & 1 == 0 {
        if tsc().wrapping_sub(debut) > 5_000_000_000 {
            return None;
        }
        core::hint::spin_loop();
    }
    Some(uart(0x5e0))
}
fn emettre(b: u8) -> Option<()> {
    attente(|| uart(0x5e5) & 32 != 0).then_some(())?;
    unsafe { core::arch::asm!("out dx,al", in("dx") 0x5e0u16, in("al") b) }
    Some(())
}
fn mot_recu() -> Option<u64> {
    let mut b = [0; 8];
    for x in &mut b {
        *x = recevoir()?
    }
    Some(u64::from_le_bytes(b))
}

pub(crate) struct Session {
    bail: Bail,
    serie: Option<super::super::driver_resources::SerieRetenue>,
    verifier: fn() -> bool,
    remise_efi: u64,
    serie_stockage: u64,
    cas: u8,
    bar: u64,
    identite: Option<[u64; 16]>,
    instance: Option<u64>,
    base: Option<[u64; 5]>,
    dernier: u64,
}
impl Session {
    fn identite_stockage(&self) -> bool {
        let c = self.bail.c;
        let base = if NV {
            (u64::from(pci(20)) << 32) | u64::from(pci(16) & !15)
        } else {
            u64::from(pci(36) & !15)
        };
        if base != self.bar
            || pci(8) >> 8 != if NV { 0x010802 } else { 0x010601 }
            || !(self.verifier)()
        {
            return false;
        }
        if NV {
            let table = pci(c + 4) as usize;
            table % 8 == 0
                && (8192..=16384 - 32).contains(&table)
                && (get(table), get(table + 4), get(table + 8)) == (MSG, 0, 0)
        } else {
            (pci(c + 4), pci(c + 8), pci(c + 12) & 65535) == (MSG, 0, 0)
        }
    }
    pub(crate) fn refus_attendu(&self) -> bool {
        self.cas != b'n'
    }
    fn mesurer(&mut self, rang: u8) -> Option<()> {
        let id = self.identite?;
        self.identite_stockage().then_some(())?;
        // Canal UART privé de cette instance. Le réseau n'expose aucun de ces octets à PORTAL.
        let mut demande = [0u64; 30];
        demande[..16].copy_from_slice(&id);
        demande[16..].copy_from_slice(&[
            rang.into(),
            u64::from(NV),
            self.remise_efi,
            self.bar,
            self.instance.unwrap_or(0),
            self.dernier,
            48,
            3,
            self.serie_stockage,
            0xfed90000,
            3,
            227,
            0,
            0,
        ]);
        emettre(b'V')?;
        for mot in demande {
            for x in mot.to_le_bytes() {
                emettre(x)?
            }
        }
        if recevoir()? != b'v' {
            return None;
        }
        for mot in demande {
            if mot_recu()? != mot {
                return None;
            }
        }
        let instance = mot_recu()?;
        if instance == 0 || self.instance.is_some_and(|x| x != instance) {
            return None;
        }
        self.instance = Some(instance);
        // Le superviseur QMP lie ce numéro au nœud ouvert, garde la VM et les deux
        // attachements fixes, et contrôle le second volume séparément à chaque mesure.
        let mut stats = [0; 5];
        for x in &mut stats {
            *x = mot_recu()?
        }
        let bar = mot_recu()?;
        if bar != self.bar || mot_recu()? != if NV { 0x1b360010 } else { 0x80862922 } {
            return None;
        }
        let base = *self.base.get_or_insert(stats);
        let mut attendu = base;
        attendu[0] = base[0].checked_add(u64::from(rang))?;
        attendu[1] = base[1].checked_add(512 * u64::from(rang))?;
        (base == [5, 2560, 0, 0, 0] && stats == attendu).then_some(())?;
        log(format_args!(
            "HYB QMP rang={rang} instance={instance:x} lectures={} octets={} ecritures={} octets_ecrits={} flush={} bar={bar:x}",
            stats[0], stats[1], stats[2], stats[3], stats[4]
        ));
        Some(())
    }
    fn lire(&mut self, rang: u8) -> Option<()> {
        let i = usize::from(rang.checked_sub(1)?);
        if i >= 3 || !self.identite_stockage() || (rang == 3 && self.cas == b'a') {
            return None;
        }
        let lba = if rang == 3 { 14 } else { 13 };
        self.bail.lecture = None;
        let fin = self
            .bail
            .essayer(self.serie.as_mut()?, false, i, lba, false);
        let prp = if NV {
            let sq = self.bail.p + 8192 + 64 * i;
            u64::from(r(sq + 24)) | u64::from(r(sq + 28)) << 32
        } else {
            let prdt = self.bail.p + 8192 + 128;
            if r(prdt + 12) != 511 {
                return None;
            }
            u64::from(r(prdt)) | u64::from(r(prdt + 4)) << 32
        };
        (prp == 0x5000 + 512 * u64::from(rang)).then_some(())?;
        log(format_args!("HYB lecture rang={rang} resultat={fin:?}"));
        (fin == Fin::Lu).then_some(())?;
        let lecture = self.bail.lecture.take()?;
        let commande = if NV {
            Commande::Nvme {
                nsid: 1,
                sqid: 1,
                cid: 0x201 + i as u16,
            }
        } else {
            Commande::Ahci { port: 0, slot: 0 }
        };
        let attendu = core::array::from_fn(|j| (lba as usize * 19 + j * 7) as u8);
        (lecture.soumise > self.dernier && lecture.conforme(commande, lba.into(), tsc(), &attendu))
            .then_some(())?;
        self.dernier = lecture.terminee;
        Some(())
    }
    pub(crate) fn reference(&mut self, v: &Veto) -> Option<()> {
        self.identite.is_none().then_some(())?;
        self.identite = Some(v.identite);
        self.mesurer(0)?;
        self.lire(1)?;
        self.mesurer(1)?;
        v.avancer(0, 1).then_some(())
    }
    pub(crate) fn progresser(&mut self, v: &Veto, arme: bool) {
        let phase = v.phase();
        if self.identite != Some(v.identite) {
            v.phase.store(5, SeqCst);
            return;
        }
        if phase == 1 && arme {
            let bon = self.lire(2).and_then(|_| self.mesurer(2)).is_some();
            assert!(v.avancer(1, if bon { 2 } else { 5 }));
        } else if phase == 3 {
            let apres_borne = self.lire(3).is_some();
            // Plus aucune commande de stockage possible à partir de la consommation de serie.
            let ferme = self.parquer(apres_borne);
            let mesure = apres_borne && ferme && self.mesurer(3).is_some();
            assert!(v.avancer(3, if mesure { 4 } else { 5 }));
            log(format_args!(
                "HYB veto terminal observation={} stockage_retenu=1",
                mesure as u8
            ));
        }
    }
    fn parquer(&mut self, certain: bool) -> bool {
        let Some(serie) = self.serie.take() else {
            return false;
        };
        self.bail.masque();
        let repos = certain && self.bail.fermer();
        mot(4, 0x402);
        mot(
            self.bail.c + 2,
            pci(self.bail.c) >> 16 & if NV { !0x8000 } else { !1 },
        );
        let stable = super::super::voisin_parque()
            && (self.verifier)()
            && !ANOMALIE.load(SeqCst)
            && !ARMEE.load(SeqCst)
            && vide()
            && IRQ.load(SeqCst) == self.bail.n;
        let (emis, finis, parque) = serie.terminer(repos && stable);
        log(format_args!(
            "HYB stockage tentatives={emis} valides={finis} parque={} rendu=0",
            parque as u8
        ));
        parque
    }
}
pub(crate) fn executer(verifier: fn() -> bool, remise_efi: u64) {
    // Le numéro du reçu EFI porte sur la cible éducative. L'ouverture de la série du
    // stockage a sa propre incarnation, allouée par le superviseur de ce démarrage.
    // Le profil terminal admet une unique ouverture. Aucune reprise après échec.
    static GENERATION_STOCKAGE: core::sync::atomic::AtomicU64 =
        core::sync::atomic::AtomicU64::new(0);
    let cas = borne(b'K');
    assert!(
        matches!(cas, b'n' | b'a' | b'c' | b'm' | b'p' | b'f')
            && verifier()
            && crate::smp::count() == 1
            && remise_efi == 17
    );
    let precedent = GENERATION_STOCKAGE
        .compare_exchange(0, 1, SeqCst, SeqCst)
        .expect("série de stockage déjà attribuée");
    let serie_stockage = precedent + 1;
    let c = route();
    let bar = if NV {
        (u64::from(pci(20)) << 32) | u64::from(pci(16) & !15)
    } else {
        u64::from(pci(36) & !15)
    };
    let bail = Bail {
        p: memory::firmware::files_voisin().unwrap(),
        c,
        n: 0,
        lecture: None,
    };
    let mut s = Session {
        bail,
        serie: Some(Default::default()),
        verifier,
        remise_efi,
        serie_stockage,
        cas,
        bar,
        identite: None,
        instance: None,
        base: None,
        dernier: 0,
    };
    unsafe { core::arch::asm!("sti") }
    assert_eq!(s.bail.ouvrir(s.serie.as_mut().unwrap()), Fin::Lu);
    crate::sched::process::ipc::thread_probe::ethernet::campagne_voisin(
        if NV { b"trames-tgp" } else { b"trames-alx" },
        &mut s,
    );
    if s.serie.is_some() {
        s.parquer(false);
    }
}
