// SPDX-License-Identifier: MIT
// Profil Q35 fermé. La réponse Limine est abandonnée avant l'entrée dans le
// superviseur. Seules les pièces détenues par valeur traversent cette borne.
use crate::{
    boot_id, hal,
    liaison::{Demande, Import, PieceLiee},
    memory::firmware::remise_oem::importer,
};
#[cfg(not(feature = "ethernet-oem-froid-ram"))]
use core::cell::Cell;
#[path = "constat_agents.rs"]
mod constat_agents;
#[path = "constat_dxe.rs"]
mod constat_dxe;
#[path = "constat_ouvertures.rs"]
mod constat_ouvertures;

#[cfg(not(feature = "ethernet-oem-froid-ram"))]
const MODES: [&str; 39] = [
    "ok",
    "sans",
    "incomplete",
    "autre",
    "generation",
    "carte",
    "usage",
    "domaine",
    "titulaire",
    "retrait-avant",
    "retrait-retour",
    "signal",
    "sans-carte",
    "attribut-temoin",
    "type-temoin",
    "trou-temoin",
    "absent-enfant",
    "producteur",
    "parent",
    "fonction",
    "concurrent",
    "detenteur",
    "attribut",
    "trou",
    "recouvrement",
    "demarrage",
    "generation-enfant",
    "epoque",
    "sortie",
    "boot",
    "agents",
    "memoire",
    "route",
    "rupture",
    "identite",
    "classe",
    "bar",
    "segment",
    "usage-enfant",
];

fn demande(ligne: &[u8]) -> Option<Demande> {
    #[cfg(feature = "ethernet-oem-froid-ram")]
    let prefixe = "ethernet-oem-ram-froid-";
    #[cfg(not(feature = "ethernet-oem-froid-ram"))]
    let prefixe = "ethernet-oem-ram-amont-";
    let (nom, valeur) = core::str::from_utf8(ligne).ok()?
        .strip_prefix(prefixe)?
        .split_once(':')?;
    let (mode, famille) = nom.rsplit_once('-')?;
    if valeur.len() != 64 || !valeur.as_bytes().iter().all(u8::is_ascii_hexdigit) {
        return None;
    }
    let mut octets = [0; 32];
    for (i, b) in octets.iter_mut().enumerate() {
        *b = u8::from_str_radix(&valeur[2 * i..2 * i + 2], 16).ok()?;
    }
    let d = Demande::lire(&octets)?;
    #[cfg(feature = "ethernet-oem-froid-ram")]
    let admis = !d.dxe && !d.ouvertures && !d.agents && d.variante == 0
        && matches!(mode, "ok" | "sans" | "rupture" | "epoque" | "sortie-avant"
            | "retrait-retour" | "rupture-retour");
    #[cfg(not(feature = "ethernet-oem-froid-ram"))]
    let admis = MODES.get(usize::from(d.variante)) == Some(&mode);
    (admis
        && famille == if d.famille == 1 { "tgp" } else { "alx" })
    .then_some(d)
}

pub(crate) struct Passage {
    paire: bool,
    origine: Option<Origine>,
}

struct Origine {
    recu: PieceLiee,
    lancement: Demande,
    courte: [u8; 16],
    longue: [u8; 32],
}

pub(crate) fn initialiser(ligne: &[u8]) -> Option<Passage> {
    let lancement = demande(ligne)?;
    let famille = if lancement.famille == 1 { "tgp" } else { "alx" };
    let courte = boot_id::current();
    let longue = boot_id::retirer_origine_ram().ok();
    let paire = courte.is_some() && longue.is_some();
    let mut import = importer(&lancement);
    // Le profil AGT001 s'arrête au contrôle. Même si la structure du
    // graphe concorde, aucun producteur ne donne les garanties de remise.
    // Ne jamais laisser le dossier synthétique suppléer ces absences.
    if lancement.agents {
        import = import.and_then(|mut recu| {
            let d = recu.retirer_dxe().ok_or("absence-dxe")?;
            let o = recu.retirer_ouvertures().ok_or("absence-ouvertures")?;
            let a = recu.retirer_agents().ok_or("absence-agents")?;
            d.tracer("bsp", lancement.generation, hal::log);
            o.tracer("bsp", lancement.generation, hal::log);
            a.tracer("bsp", lancement.generation, hal::log);
            let constat = constat_agents::examiner(&d, &o, &a);
            constat.tracer(hal::log);
            Err("controle-efi")
        });
    } else if let Ok(recu) = &mut import {
        // Les témoins v4/v5 du disque restent étrangers à la décision réseau.
        if let Some(v) = recu.retirer_dxe() {
            v.tracer("bsp", lancement.generation, hal::log);
            let usages = recu.retirer_ouvertures();
            if let Some(o) = &usages {
                o.tracer("bsp", lancement.generation, hal::log);
            }
            let constat = constat_dxe::examiner(&v);
            hal::log(format_args!(
                "DXE bsp constat={constat} exclusivite=inconnue droit=aucun"
            ));
            // Aucune donnée d'usage n'entre dans la décision réseau.
            if let Some(o) = usages {
                let c = constat_ouvertures::examiner(&v, &o);
                let [a, b, d, e] = c.comptes;
                let [f, g, h, i] = c.observateur;
                let [j, k] = c.delta;
                hal::log(format_args!(
                    "OUV bsp motif={} bus={} utilisateur={} image={} appareil={} comptes={a},{b},{d},{e} observateur={f},{g},{h},{i} delta={j},{k} exclusivite=inconnue droit=aucun",
                    c.motif, c.bus, c.utilisateur, c.image, c.appareil
                ));
            }
        }
    }
    let import = import.and_then(Import::retenir);
    let motif = match &import {
        Ok(_) if paire => "ok",
        Ok(_) => "epoque",
        Err(e) => *e,
    };
    let decision = if motif == "ok" { "oui" } else { "non" };
    hal::log(format_args!(
        "AMONT bsp famille={famille} variante={} generation={} decision={decision} motif={motif}",
        lancement.variante, lancement.generation
    ));
    let origine = match (import, courte, longue) {
        (Ok(recu), Some(courte), Some(longue)) => Some(Origine {
            recu,
            lancement,
            courte,
            longue,
        }),
        _ => None,
    };
    Some(Passage { paire, origine })
}

#[cfg(not(feature = "ethernet-oem-froid-ram"))]
pub(crate) struct Lien {
    origine: Origine,
    unite: u64,
    pid: u64,
    canal: u64,
    utilise: Cell<bool>,
}

// Régression du débordement de pile du superviseur sur le parcours v5.
// Budget de représentation, indépendant du nombre d'agents du relevé.
// La qualification invitée demeure nécessaire pour contrôler les appelants.
const _: () = {
    assert!(core::mem::size_of::<Passage>() <= 512);
    #[cfg(not(feature = "ethernet-oem-froid-ram"))]
    assert!(core::mem::size_of::<Lien>() <= 512);
};

impl Passage {
    #[cfg(feature = "ethernet-oem-froid-ram")]
    pub(crate) fn retirer_froid(&mut self)
        -> Result<(Demande, PieceLiee, [u8; 16], [u8; 32]), &'static str>
    {
        let o = self.origine.take().ok_or("import absent ou consomme")?;
        if !self.paire {
            return Err("paire BSP absente");
        }
        Ok((o.lancement, o.recu, o.courte, o.longue))
    }
    #[cfg(not(feature = "ethernet-oem-froid-ram"))]
    pub(crate) fn paire(&self) -> bool {
        self.paire
    }
    #[cfg(not(feature = "ethernet-oem-froid-ram"))]
    pub(crate) fn rattacher(
        &mut self,
        courte: [u8; 16],
        alx: bool,
        unite: u64,
        titulaire: u64,
        pid: u64,
        canal: u64,
    ) -> Result<Lien, &'static str> {
        let origine = self.origine.take().ok_or("amont")?;
        let d = &origine.lancement;
        if d.agents
            || !origine.recu.correspond(d)
            || origine.courte != courte
            || boot_id::current() != Some(courte)
        {
            return Err("amont");
        }
        // Injections du superviseur au seul raccord aval. La pièce reçue
        // n'est jamais réécrite, y compris si le rapprochement échoue.
        let domaine = if d.variante == 7 {
            unite ^ 0x1000
        } else {
            unite
        };
        let demandeur = if d.variante == 8 { pid ^ 1 } else { pid };
        if domaine != 0xfed9_1000 || domaine != unite || d.famille != if alx { 2 } else { 1 } {
            return Err("domaine");
        }
        if demandeur != titulaire || demandeur != pid || canal == 0 {
            return Err("titulaire");
        }
        Ok(Lien {
            origine,
            unite,
            pid,
            canal,
            utilise: Cell::new(false),
        })
    }
}
#[cfg(not(feature = "ethernet-oem-froid-ram"))]
impl Lien {
    // Références bornées au lien de cette tentative. Seule la pièce importée
    // avant récupération de Limine peut désigner l'enfant du gestionnaire.
    pub(crate) fn enfant(&self) -> &crate::liaison::EnfantEfi {
        self.origine.recu.enfant()
    }
    pub(crate) fn generation(&self) -> u64 {
        self.origine.lancement.generation
    }
    pub(crate) fn variante(&self) -> u8 {
        self.origine.lancement.variante
    }
    pub(crate) fn longue(&self) -> [u8; 32] {
        self.origine.longue
    }
    pub(crate) fn consommer(
        &self,
        courte: [u8; 16],
        longue: [u8; 32],
        pci: (u32, u32),
        unite: u64,
        pid: u64,
        canal: u64,
    ) -> bool {
        let o = &self.origine;
        !self.utilise.replace(true)
            && o.recu.correspond(&o.lancement)
            && self.enfant().defi == o.lancement.defi
            && self.enfant().generation == o.lancement.generation
            && (self.enfant().ident, self.enfant().classe) == pci
            && o.courte == courte
            && o.longue == longue
            && boot_id::current() == Some(courte)
            && self.unite == unite
            && self.pid == pid
            && self.canal == canal
            && pci
                == if o.lancement.famille == 1 {
                    (0x15fc8086, 0x02000020)
                } else {
                    (0xe0a11969, 0x02000010)
                }
    }
    pub(crate) fn consomme(&self) -> bool {
        self.utilise.get()
    }
}
