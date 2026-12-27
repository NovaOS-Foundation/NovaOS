// SPDX-License-Identifier: MIT
//! Tâche planifiée servie à côté de la session, avec les droits de son propriétaire.
//!
//! Le noyau annonce la tâche et atteste son identité. À chaque demande, ses droits, ses clés
//! et son écriture en préparation prennent la place de ceux de la session, puis les lui
//! rendent. Rien n'attend ici : une tâche lente ne bloque pas la session, ni l'inverse.
use super::{delegated::Suite, scellement::fil, *};

#[derive(Default)]
pub(super) struct Etat {
    numero: u64,
    journal: u64,
    tache: Option<Tache>,
}
struct Tache {
    autre: droits::Autre,
    /// Son propriétaire est connecté : la clé de ses fichiers est celle de la session.
    cle: bool,
    client: Client,
    ports: (u64, u64),
    vu: u64,
    admission: delegated::Ports,
    enfant: Option<(delegated::Grant, u64)>,
    pending: Option<Pending>,
    chez_soi: Option<u64>,
}

fn mot(i: usize) -> u64 {
    rt::identite(i - 32)
}

impl Session<'_, '_> {
    /// Attente d'une demande de la session, en millisecondes.
    pub(super) fn attente(&self) -> u64 {
        if self.taches.tache.is_some() { 1 } else { 8 }
    }

    pub(super) fn servir_tache(&mut self) -> rt::Result<bool> {
        if self.droits.is_none() {
            return Ok(false);
        }
        self.noter_taches();
        let numero = mot(fil::C_TACHE);
        if numero != self.taches.numero {
            if let Some(t) = self.taches.tache.take() {
                self.retirer(t)?;
            }
            let ports = (mot(fil::C_TACHE + 1), mot(fil::C_TACHE + 2));
            if mot(fil::C_TACHE) != numero {
                return Ok(true);
            }
            self.taches.numero = numero;
            if ports.0 != 0 && self.failed.is_none() {
                self.taches.tache = self.accueillir(ports);
            }
        }
        let Some(mut t) = self.taches.tache.take() else { return Ok(false) };
        t.echanger(self);
        let r = t.avancer(self);
        t.echanger(self);
        match r? {
            Suite::Fini => {
                self.retirer(t)?;
                Ok(true)
            }
            suite => {
                self.taches.tache = Some(t);
                Ok(matches!(suite, Suite::Servi))
            }
        }
    }

    fn accueillir(&mut self, ports: (u64, u64)) -> Option<Tache> {
        let mut b = Vec::new();
        b.resize(fil::PAGE, 0u8);
        let r = self.scellement.appel(fil::F_TACHE, 0, b.as_mut_ptr() as u64).ok()?;
        b.truncate(r as u32 as usize);
        let qui = droits::Identite::lire(|i| b.get(8 * i..8 * i + 8).map_or(0, |o| u64::from_le_bytes(o.try_into().unwrap())))?;
        // Une tâche n'a jamais les droits d'un administrateur, quoi que dise l'annonce.
        let qui = droits::Identite { administrateur: false, ..qui };
        let mut t = Tache {
            autre: droits::Autre { qui, cles: droits::Cles::sans(scellement::alea).ok()? },
            cle: r & fil::TACHE_CLE != 0,
            client: Client::new(2, w::DIR_ALL),
            ports,
            vu: 0,
            admission: Default::default(),
            enfant: None,
            pending: None,
            chez_soi: None,
        };
        t.echanger(self);
        let dossier = self.droits.as_ref().zip(self.fs.as_ref()).and_then(|(d, fs)| d.dossier(fs).ok());
        t.echanger(self);
        // Sans son dossier, la tâche ne peut pas démarrer : `MOUNT` le lui dira.
        t.chez_soi = dossier;
        Some(t)
    }

    /// La tâche est finie, ou le noyau l'a arrêtée : ce qu'elle préparait est abandonné.
    fn retirer(&mut self, mut t: Tache) -> rt::Result<()> {
        t.echanger(self);
        self.pending = None;
        let r = t.enfant.take().map_or(Ok(()), |(mut g, _)| g.retire(self));
        t.echanger(self);
        for port in [t.ports.0, t.ports.1] {
            rt::call(rt::IPC_CLOSE, port, 0, 0);
        }
        // Un reste de copie illisible est déjà signalé par `failed`.
        if self.failed.is_some() { Ok(()) } else { r.or(Ok(())) }
    }

    /// Écrit ce que cron a noté pour chaque compte.
    fn noter_taches(&mut self) {
        let numero = mot(fil::C_JOURNAL);
        // Pas entre la préparation d'une écriture et sa publication : sa place est comptée.
        if numero == self.taches.journal || self.pending.is_some() || self.temporary.any_pending() || self.failed.is_some() {
            return;
        }
        self.taches.journal = numero;
        let mut b = Vec::new();
        b.resize(fil::JOURNAL_MAX, 0u8);
        while let Ok(n @ 1..) = self.scellement.appel(fil::F_JOURNAL, 0, b.as_mut_ptr() as u64) {
            let r = self.noter(&b[..n as usize]);
            if self.scellement.appel(fil::F_ECRIT, 0, 0).is_err() {
                return;
            }
            if let Err(e @ (w::UNCERTAIN | w::IO | w::CORRUPT)) = r {
                self.failed = Some(e);
                return;
            }
        }
    }
    fn noter(&mut self, ajout: &[u8]) -> rt::Result<()> {
        let (qui, texte) = ajout.split_at_checked(fil::PERSONNE).ok_or(rt::BAD_ARGUMENT)?;
        let nom = qui[16..].split(|&o| o == 0).next().unwrap();
        let qui = droits::Personne::neuve(qui[..16].try_into().unwrap(), nom).ok_or(rt::BAD_ARGUMENT)?;
        self.clock.sample()?;
        let (Some(d), Some(fs)) = (self.droits.as_mut(), self.fs.as_mut()) else { return Err(rt::CLOSED) };
        d.journal_cron(fs, qui, texte).map_err(error)
    }

    /// La session se ferme. Le noyau a déjà arrêté la tâche : il reste à noter sa fin.
    pub(super) fn finir_taches(&mut self) {
        if let Some(t) = self.taches.tache.take() {
            let _ = self.retirer(t);
        }
        self.pending = None;
        self.noter_taches();
    }
}

impl Tache {
    fn echanger(&mut self, s: &mut Session) {
        let Some(d) = s.droits.as_mut() else { return };
        d.echanger(&mut self.autre);
        if self.cle {
            // La clé ne quitte jamais ce processus : elle suit celui qui est servi.
            d.cles.echanger(&mut self.autre.cles);
        }
        core::mem::swap(&mut s.pending, &mut self.pending);
        core::mem::swap(&mut s.chez_soi, &mut self.chez_soi);
    }

    fn avancer(&mut self, s: &mut Session) -> rt::Result<Suite> {
        if let Some((g, vu)) = &mut self.enfant {
            let suite = g.avancer(s, &self.client, vu)?;
            if matches!(suite, Suite::Fini) {
                let (mut g, _) = self.enfant.take().unwrap();
                let _ = g.retire(s);
                return Ok(Suite::Servi);
            }
            return Ok(suite);
        }
        let m = match rt::receive_options(self.ports.0, 0, 1) {
            Err(rt::TIMED_OUT | rt::WOULD_BLOCK) => return Ok(Suite::Rien),
            Err(rt::CLOSED | rt::REVOKED | rt::DENIED) => return Ok(Suite::Fini),
            m => m?,
        };
        match m.kind {
            2 => return Ok(Suite::Rien),
            3 => {
                self.admission.accept(m);
                return Ok(Suite::Servi);
            }
            _ => (),
        }
        let q = &m.payload;
        let mut a = w::frame(q[1], 0, 0);
        let r = if m.kind != 1 || m.len != 128 || m.tag <= self.vu {
            Err(rt::BAD_ARGUMENT)
        } else {
            self.vu = m.tag;
            match q[1] {
                // Personne n'est là pour donner son accord.
                w::SEAL => Err(rt::DENIED),
                w::MOUNT if s.chez_soi.is_none() => Err(w::NOT_FOUND),
                w::DELEGATE => delegated::prepare(s, &mut self.client, q, &mut self.admission).map(|g| self.enfant = Some((g, 0))),
                w::STAGE => selected::stage(s, &mut self.client, q),
                w::MOUNT => {
                    let mut q = *q;
                    q[2] = 0;
                    s.dispatch(&mut self.client, None, &q, &mut a)
                }
                w::CLOSE if w::word(q, 16) == 0 => {
                    // Le volume reste ouvert pour la session.
                    self.client.handles.clear();
                    self.client.closed = true;
                    Ok(())
                }
                _ if self.client.closed => Err(rt::CLOSED),
                _ => s.dispatch(&mut self.client, None, q, &mut a),
            }
        };
        if let Err(e) = r {
            if q[1] == w::DELEGATE {
                self.admission = Default::default();
            }
            a = w::frame(q[1], 0, 0);
            a[3] = e as u8;
            if matches!(e, w::UNCERTAIN | w::IO | w::CORRUPT) {
                s.failed = Some(e);
            }
        }
        match rt::send_frame(self.ports.1, m.tag, &a, 0, false) {
            Ok(()) => Ok(Suite::Servi),
            Err(rt::WOULD_BLOCK | rt::TIMED_OUT | rt::CLOSED | rt::REVOKED | rt::DENIED) => Ok(Suite::Fini),
            Err(e) => Err(e),
        }
    }
}
