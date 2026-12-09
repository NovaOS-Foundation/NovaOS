// SPDX-License-Identifier: MIT
//! Une extrémité du banc en mémoire. Aucun accès aux interfaces de l'hôte.
//! Deux processus distincts possèdent chacun leur port, leur bail et leur bus.
#[path = "../modele.rs"]
mod modele;
#[allow(dead_code)]
#[path = "../support.rs"]
mod support;

use ethernet_pci::{
    port::{Descripteur, Etat, Port},
    registres,
    selection::{Profil, Selection, choisir},
    silicium::{Erreur, Lien, Rx},
};
use ethernet_v1::Binding;
use modele::{Bus, Nic};
use std::io::{self, BufRead, Write};
use support::{LOCAL, PAIR};

type R<T> = Result<T, &'static str>;
type Trame = [u8; 60];

fn profil(nom: &str) -> R<Profil> {
    let (v, d, r) = match nom {
        "tgp" => (0x8086, 0x15fc, 0x20),
        "alx" => (0x1969, 0xe0a1, 0x10),
        "82574" => (0x8086, 0x10d3, 0),
        _ => return Err("profil"),
    };
    match choisir(0x020000, v, d, r) {
        Selection::Modele(p) => Ok(p),
        _ => Err("révision non modélisée"),
    }
}

fn hex(data: &[u8]) -> String {
    data.iter().map(|x| format!("{x:02x}")).collect()
}

fn octets<const N: usize>(s: &str) -> R<[u8; N]> {
    if !s.is_ascii() || s.len() != 2 * N {
        return Err("taille");
    }
    let mut b = [0; N];
    for (i, x) in b.iter_mut().enumerate() {
        *x = u8::from_str_radix(&s[2 * i..2 * i + 2], 16).map_err(|_| "hex")?;
    }
    Ok(b)
}

struct Bout {
    p: Profil,
    b: Binding,
    port: Port,
    nic: Nic,
    bus: Bus,
    rx_pret: Descripteur,
    derniere: Option<Trame>,
    en_attente: Option<Descripteur>,
    // Ce modèle ne publie pas de registre consommateur ALX. Compter les
    // extractions réellement terminées par Nic, indépendamment du producteur.
    sorties: u64,
    tx: u64,
    rx: u64,
    pertes: u64,
    erreurs: u64,
    ferme: bool,
}

impl Bout {
    fn ouvrir(p: Profil, b: Binding, station: bool) -> R<Self> {
        let intel = p != Profil::AlxB0;
        let (local, distant) = if station {
            (LOCAL, PAIR)
        } else {
            (PAIR, LOCAL)
        };
        let mut port = Port::ouvrir(p, b, support::carte(p), local, distant, 0x88b5)
            .map_err(|_| "ouverture")?;
        let mut bus = Bus::nouveau(intel);
        let mut nic = Nic::nouveau(intel);
        let mut i = 0;
        while let Some(w) = port.configuration_anneaux(b, i).map_err(|_| "anneaux")? {
            nic.ecrire(w.offset, w.bits, w.valeur);
            i += 1;
        }
        if !nic.bases_valides() || bus.bme {
            return Err("bases");
        }
        let lien = port
            .lien(b, [0, 0x24], if intel { 0x83 } else { 0xa800 })
            .map_err(|_| "lien")?;
        if !matches!(lien, Lien::Actif { .. }) {
            return Err("lien inactif");
        }
        // Un seul échange par ouverture. Armer RX avant la première émission.
        let rx_pret = port.preter_rx(b).map_err(|_| "crédit RX")?;
        let carte = support::carte(p);
        bus.cpu(
            carte.rx.base,
            &rx_pret.octets[..usize::from(rx_pret.longueur)],
        );
        let w = registres::producteur(p, false, rx_pret.index);
        nic.ecrire(w.offset, w.bits, w.valeur);
        bus.bme = true;
        Ok(Self {
            p,
            b,
            port,
            nic,
            bus,
            rx_pret,
            derniere: None,
            en_attente: None,
            sorties: 0,
            tx: 0,
            rx: 0,
            pertes: 0,
            erreurs: 0,
            ferme: false,
        })
    }

    fn compteurs(&self) -> String {
        format!(
            r#"{{"bail":{},"tx":{},"rx":{},"pertes":{},"erreurs":{}}}"#,
            self.b.epoch, self.tx, self.rx, self.pertes, self.erreurs
        )
    }

    fn actif(&self) -> R<()> {
        if self.ferme
            || self.erreurs != 0
            || self.pertes != 0
            || self.port.etat != Etat::Actif
            || !self.bus.bme
        {
            return Err("bail fermé ou essai invalidé");
        }
        Ok(())
    }

    fn interruption(&mut self, tx: bool) -> R<u32> {
        let cause = self.nic.icr();
        let irq = self.port.irq(self.b, cause).map_err(|_| "cause IRQ")?;
        if let Some(bits) = irq.acquitter {
            self.nic.ecrire(0x1600, 32, bits);
        }
        if irq.lien || irq.tx != tx || irq.rx == tx || self.nic.cause != 0 {
            return Err("IRQ manquante ou ambiguë");
        }
        Ok(cause)
    }

    fn soumettre(&mut self, trame: &Trame) -> R<(Descripteur, Vec<u8>, Vec<u8>)> {
        self.actif()?;
        if self.sorties != 0 {
            return Err("seconde émission");
        }
        let mut tampon = [0; 60];
        let d = self
            .port
            .emettre(self.b, 0, trame, &mut tampon)
            .map_err(|_| "filtre TX")?;
        let c = support::carte(self.p);
        self.derniere = Some(tampon);
        self.bus.cpu(c.donnees_tx.base, &tampon);
        self.bus.cpu(c.tx.base, &d.octets);
        let w = registres::producteur(self.p, true, d.index);
        self.nic.ecrire(w.offset, w.bits, w.valeur);
        let copie = self.bus.copie(c.donnees_tx.base, tampon.len());
        let fil = self.nic.transmettre(&mut self.bus);
        self.sorties += 1; // au plus une extraction, y compris si le crédit manque
        Ok((d, copie, fil))
    }

    fn achever(&mut self, d: Descripteur) -> R<String> {
        let cause = self.interruption(true)?;
        let (credit, preuve) = if self.nic.intel {
            let brut = self.bus.copie(support::carte(self.p).tx.base, 16);
            let dd = brut.as_slice().try_into().map_err(|_| "taille DD")?;
            (
                self.port.dd_intel(self.b, d.index, d.serie, dd),
                format!(r#""dd":"{}""#, hex(&brut)),
            )
        } else {
            // Le compteur vient du côté consommateur du modèle. La série de
            // l'offre ne sert pas à fabriquer un acquittement.
            (
                self.port
                    .cons_alx(self.b, self.sorties as u16, self.sorties),
                format!(r#""consommations_modele":{}"#, self.sorties),
            )
        };
        let credit = credit.map_err(|_| "complétion TX")?;
        if credit != 1 {
            return Err("crédit TX absent");
        }
        self.tx += 1;
        Ok(format!(r#""irq_tx":{cause},"credit":{credit},{preuve}"#))
    }

    fn recevoir(&mut self, fil: &Trame) -> R<String> {
        self.actif()?;
        if self.rx != 0 {
            return Err("seconde réception");
        }
        let d = self.rx_pret;
        self.nic.injecter(&mut self.bus, fil);
        let cause = self.interruption(false)?;
        let c = support::carte(self.p);
        let brut = self.bus.copie(c.retours.unwrap_or(c.rx).base, 16);
        let desc = brut.as_slice().try_into().map_err(|_| "taille RX")?;
        let copie = self.bus.copie(c.donnees_rx.base, 60);
        match self.port.recevoir(self.b, d.index, d.serie, desc, &copie) {
            Ok(Rx::Trame(60)) => self.rx += 1,
            Ok(Rx::Rejet) => {
                self.pertes += 1;
                return Err("rejet RX");
            }
            _ => return Err("complétion RX"),
        }
        Ok(format!(
            r#""rx":"{}","irq_rx":{cause},"retour":"{}""#,
            hex(&copie),
            hex(&brut)
        ))
    }

    fn retirer(&mut self, drainage: bool, invalidation: bool) -> R<()> {
        if self.ferme {
            return Err("double retrait");
        }
        self.ferme = true;
        let arrete = self.port.retirer(self.b) == Ok(Etat::Retire);
        let repos = arrete && drainage && self.nic.cause == 0;
        if !self.bus.retirer(repos, invalidation) {
            return Err("quarantaine");
        }
        Ok(())
    }

    fn silence(&mut self) -> R<()> {
        if !self.ferme
            || self.port.etat != Etat::Retire
            || self.bus.bme
            || self.bus.quarantaine != 0
            || self.bus.en_vol != 0
            || self.nic.cause != 0
            || self.bus.interne != [0xd6; 512]
        {
            return Err("retrait incertain");
        }
        let c = support::carte(self.p);
        let ancienne = self.derniere.ok_or("aucune émission à rejouer")?;
        if self.port.preter_rx(self.b) != Err(Erreur::Etat)
            || self.port.emettre(self.b, 0, &ancienne, &mut [0; 60]) != Err(Erreur::Etat)
            || self.port.irq(self.b, 1) != Err(Erreur::Etat)
            || self.bus.dma(c.donnees_tx.base, 1, 1)
            || self.bus.dma(c.donnees_rx.base, 1, 2)
        {
            return Err("accès après retrait");
        }
        Ok(())
    }

    fn refuser(&mut self, motif: &'static str) -> R<()> {
        self.erreurs += 1;
        if !self.ferme {
            let _ = self.retirer(true, true);
        }
        println!(
            r#"{{"refus":"{motif}","bme":{},"quarantaine":{},"compteurs":{}}}"#,
            self.bus.bme,
            self.bus.quarantaine,
            self.compteurs()
        );
        Err(motif)
    }

    fn commande(&mut self, s: &str) -> R<String> {
        if let Some(t) = s.strip_prefix("tx ") {
            let (d, copie, fil) = self.soumettre(&octets(t)?)?;
            self.en_attente = Some(d);
            Ok(format!(r#""tx":"{}","fil":"{}""#, hex(&copie), hex(&fil)))
        } else if s == "completion" {
            self.actif()?;
            let d = self.en_attente.take().ok_or("aucune offre TX en attente")?;
            self.achever(d)
        } else if let Some(t) = s.strip_prefix("rx ") {
            self.recevoir(&octets(t)?)
        } else if s == "retrait" {
            // Le bus du modèle est synchrone. Les contre-épreuves injectent
            // séparément une transaction en vol ou une invalidation manquante.
            self.retirer(true, true)?;
            Ok(format!(
                r#""acquits":{},"quarantaine":{}"#,
                self.nic.acquits, self.bus.quarantaine
            ))
        } else if s == "silence" {
            self.silence()?;
            Ok(r#""sondes_refusees":true"#.into())
        } else {
            Err("commande")
        }
    }
}

fn main() -> R<()> {
    let a: Vec<_> = std::env::args().skip(1).collect();
    if a.len() != 4 || !matches!(a[1].as_str(), "station" | "pair") {
        return Err("profil rôle démarrage_hex époque");
    }
    let mut b = support::bail();
    b.boot = octets(&a[2])?;
    b.epoch = a[3].parse().map_err(|_| "époque")?;
    let mut bout = Bout::ouvrir(profil(&a[0])?, b, a[1] == "station")?;
    println!(
        r#"{{"profil":"{}","role":"{}","demarrage":"{}","compteurs":{}}}"#,
        a[0],
        a[1],
        hex(&b.boot),
        bout.compteurs()
    );
    io::stdout().flush().map_err(|_| "sortie")?;
    for ligne in io::stdin().lock().lines() {
        let Ok(s) = ligne else {
            return bout.refuser("entrée");
        };
        match bout.commande(&s) {
            Ok(detail) => println!(r#"{{{detail},"compteurs":{}}}"#, bout.compteurs()),
            Err(motif) => return bout.refuser(motif),
        }
        io::stdout().flush().map_err(|_| "sortie")?;
        if s == "silence" {
            return Ok(());
        }
    }
    bout.refuser("fin avant contrôle de fermeture")
}

#[cfg(test)]
mod tests {
    use super::*;
    fn neuf(p: Profil) -> Bout {
        Bout::ouvrir(p, support::bail(), true).unwrap()
    }
    fn trame(tx: bool) -> Trame {
        support::trame(tx, 60, 1).try_into().unwrap()
    }
    const PROFILS: [Profil; 3] = [Profil::I219Tgp, Profil::AlxB0, Profil::I82574L];

    #[test]
    fn pas_de_credit_sur_simple_soumission_ou_irq_absente() {
        for p in PROFILS {
            let mut b = neuf(p);
            let (d, _, _) = b.soumettre(&trame(true)).unwrap();
            assert_eq!(b.tx, 0);
            b.nic.cause = 0;
            assert!(b.achever(d).is_err());
            assert_eq!(b.tx, 0);
            assert!(b.retirer(true, true).is_err());
            assert!(b.bus.quarantaine > 0 && !b.bus.bme);
        }
    }

    #[test]
    fn irq_sans_consommation_ou_dd_ne_rend_aucun_credit() {
        for p in PROFILS {
            let mut b = neuf(p);
            let (d, _, _) = b.soumettre(&trame(true)).unwrap();
            if b.nic.intel {
                b.bus.cpu(support::carte(p).tx.base + 12, &[0]);
            } else {
                b.sorties = 0;
            }
            assert!(b.achever(d).is_err());
            assert_eq!(b.tx, 0);
            assert!(b.retirer(true, true).is_err());
            assert!(b.bus.quarantaine > 0);
        }
    }

    #[test]
    fn empreinte_de_bail_et_filtre() {
        for p in PROFILS {
            let mut b = neuf(p);
            let mut autre = b.b;
            autre.epoch += 1;
            assert_eq!(b.port.irq(autre, 1), Err(Erreur::Liaison));
            assert_eq!(b.port.retirer(autre), Err(Erreur::Liaison));
            assert!(b.soumettre(&trame(false)).is_err());
            assert_eq!(b.sorties, 0);
            assert_eq!(b.recevoir(&trame(true)), Err("rejet RX"));
            assert_eq!((b.rx, b.pertes), (0, 1));
            assert!(b.soumettre(&trame(true)).is_err());
        }
    }

    #[test]
    fn retrait_incomplet_ne_recycle_pas() {
        for p in PROFILS {
            for panne in 0..5 {
                let mut b = neuf(p);
                let (d, _, _) = b.soumettre(&trame(true)).unwrap();
                b.achever(d).unwrap();
                if panne != 0 {
                    b.recevoir(&trame(false)).unwrap();
                }
                if panne == 1 {
                    b.bus.en_vol = 1;
                }
                if panne == 2 {
                    b.nic.cause = 1;
                }
                assert_eq!(b.retirer(panne != 3, panne != 4), Err("quarantaine"));
                assert!(!b.bus.bme && b.bus.quarantaine > 0);
                assert!(b.retirer(true, true).is_err());
                assert!(b.silence().is_err());
            }
        }
    }

    #[test]
    fn sortie_sur_le_fil_sans_retour_du_credit() {
        for p in PROFILS {
            let mut b = neuf(p);
            let tx = hex(&trame(true));
            let sortie = b.commande(&format!("tx {tx}")).unwrap();
            assert!(sortie.contains(&tx));
            assert_eq!(b.tx, 0);
            assert!(b.retirer(true, true).is_err());
            assert!(b.bus.quarantaine > 0);
            assert!(b.commande("completion").is_err());
            assert_eq!(b.tx, 0);
        }
    }

    #[test]
    fn credit_unique_et_retrait_definitif() {
        for p in PROFILS {
            let mut b = neuf(p);
            let tx = format!("tx {}", hex(&trame(true)));
            b.commande(&tx).unwrap();
            b.commande("completion").unwrap();
            assert!(b.commande("completion").is_err());
            assert!(b.commande(&tx).is_err());
            b.recevoir(&trame(false)).unwrap();
            assert!(b.recevoir(&trame(false)).is_err());
            b.retirer(true, true).unwrap();
            assert!(b.commande(&tx).is_err());
            assert!(b.commande("completion").is_err());
            assert!(b.recevoir(&trame(false)).is_err());
            assert_eq!((b.tx, b.rx, b.sorties), (1, 1, 1));
        }
    }

    #[test]
    fn notification_tardive_invalide_le_silence() {
        for p in PROFILS {
            let mut b = neuf(p);
            let (d, _, _) = b.soumettre(&trame(true)).unwrap();
            b.achever(d).unwrap();
            b.recevoir(&trame(false)).unwrap();
            b.retirer(true, true).unwrap();
            b.silence().unwrap();
            b.nic.cause = 1;
            assert!(b.silence().is_err());
        }
    }
}
