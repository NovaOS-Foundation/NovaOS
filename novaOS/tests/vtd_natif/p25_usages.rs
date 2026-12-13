// SPDX-License-Identifier: MIT
//! Sonde hôte de diagnostic avant réduction. Un processus par source vérifiée.
//! L'empreinte sépare les espaces de noms. Elle ne fournit ni origine de gel,
//! ni référence de couverture, ni date de fin des usages.
#![forbid(unsafe_code)]
use novaos_vtd_multi::remise_plateforme::partage::cooperation::{
    InventaireUsages, OrigineUsages, Protocole, Usage, analyser_usages,
};
use std::io::{self, BufRead, Read};

type Reponse<T> = Result<T, &'static str>;

// Un SHA-256, puis au plus les quatorze champs u64 de l'en-tête
// (un espace et vingt chiffres chacun) et le LF final. Aucun plafond
// sur le nombre de lignes tiré d'une machine ou du dictionnaire EFI v6.
const TAILLE: usize = 64 + 14 * 21 + 1;
struct Flux<R> {
    entree: R,
    source: Option<[u8; 64]>,
    tampon: Vec<u8>,
}
impl<R: BufRead> Flux<R> {
    fn lire<const N: usize>(&mut self) -> Reponse<[u64; N]> {
        self.tampon.clear();
        self.entree
            .by_ref()
            .take(TAILLE as u64)
            .read_until(b'\n', &mut self.tampon)
            .map_err(|_| "lecture")?;
        let ligne = self.tampon.strip_suffix(b"\n").ok_or("taille ou fin")?;
        let mut mots = ligne.split(|b| *b == b' ');
        let cle: [u8; 64] = mots
            .next()
            .and_then(|s| s.try_into().ok())
            .ok_or("origine")?;
        if !cle
            .iter()
            .all(|c| c.is_ascii_hexdigit() && !c.is_ascii_uppercase())
            || *self.source.get_or_insert(cle) != cle
        {
            return Err("origine discordante");
        }
        let mut valeurs = [0; N];
        for v in &mut valeurs {
            let mot = mots.next().ok_or("champ absent")?;
            if mot.is_empty()
                || mot.len() > 20
                || (mot.len() > 1 && mot[0] == b'0')
                || !mot.iter().all(u8::is_ascii_digit)
            {
                return Err("format decimal");
            }
            *v = std::str::from_utf8(mot)
                .map_err(|_| "ascii")?
                .parse()
                .map_err(|_| "u64")?;
        }
        if mots.next().is_some() {
            return Err("champ en trop");
        }
        Ok(valeurs)
    }

    fn liste<T, const N: usize>(
        &mut self,
        n: u64,
        decoder: impl Fn([u64; N]) -> Reponse<T>,
    ) -> Reponse<Vec<T>> {
        let n = usize::try_from(n).map_err(|_| "nombre")?;
        n.checked_mul(size_of::<T>()).ok_or("capacite")?;
        let mut resultat = Vec::new();
        // L'en-tête seul ne déclenche jamais une réservation massive.
        for _ in 0..n {
            let valeur = decoder(self.lire()?)?;
            resultat.try_reserve(1).map_err(|_| "memoire")?;
            resultat.push(valeur);
        }
        Ok(resultat)
    }
}

fn id(n: u64) -> Reponse<u64> {
    (n != 0).then_some(n).ok_or("identifiant nul")
}

fn main() -> Reponse<()> {
    let mut f = Flux {
        entree: io::stdin().lock(),
        source: None,
        tampon: Vec::new(),
    };
    f.tampon.try_reserve_exact(TAILLE).map_err(|_| "memoire")?;
    let [
        racine,
        nic,
        enfant,
        bus,
        ib,
        pilote,
        ip,
        n,
        k,
        s,
        b,
        groupes,
        hors,
        tronque,
    ] = f.lire()?;
    if tronque > 1 || (groupes == 0 && hors != 0) {
        return Err("portee");
    }
    let usages = f.liste(n, |[hote, agent, cible, protocole, attribut, compte]| {
        Ok(Usage {
            hote: id(hote)?,
            agent: id(agent)?,
            controleur: (cible != 0).then_some(cible),
            protocole: match id(protocole)? {
                1 => Protocole::Racine,
                2 => Protocole::Pci,
                valeur => Protocole::Autre(valeur),
            },
            attribut: u32::try_from(id(attribut)?).map_err(|_| "attribut")?,
            compte: u32::try_from(id(compte)?).map_err(|_| "compte")?,
        })
    })?;
    let liaisons = f.liste(k, |[binding, image]| Ok((id(binding)?, id(image)?)))?;
    let stockage = f.liste(s, |[h]| id(h))?;
    let demarrage = f.liste(b, |[h]| id(h))?;
    // Les agrégats de zone recouvrent le détail. Ceux de l'extérieur
    // n'identifient pas les cibles. Ne créer aucune ligne fictive.
    let mut sans_cible = false;
    let mut lignes = hors;
    for _ in 0..groupes {
        let [agent, exterieur, attribut, nombre, total] = f.lire()?;
        id(agent)?;
        u32::try_from(id(attribut)?).map_err(|_| "attribut du groupe")?;
        if exterieur > 1 || nombre == 0 || total < nombre {
            return Err("groupe");
        }
        lignes = lignes.checked_add(nombre).ok_or("total des lignes")?;
        sans_cible |= exterieur == 1;
    }
    if !f
        .entree
        .fill_buf()
        .map_err(|_| "lecture finale")?
        .is_empty()
    {
        return Err("suffixe");
    }
    let vue = InventaireUsages {
        usages: &usages,
        liaisons: &liaisons,
        stockage: &stockage,
        demarrage: &demarrage,
        sans_cible,
        // Aucune des cinq archives ne fournit une borne du gel sous garde.
        origine: OrigineUsages::default(),
        complet: false,
    };
    let a = analyser_usages(
        id(racine)?,
        id(nic)?,
        id(enfant)?,
        (id(bus)?, id(ib)?),
        (id(pilote)?, id(ip)?),
        vue,
        true,
        None,
    );
    println!(
        concat!(
            "{{\"motif\":\"{}\",\"invalide\":{},\"forme\":{},\"consultation\":{},",
            "\"gestion\":{},\"descendant\":{},\"parents_multiples\":{},\"image_partagee\":{},",
            "\"stockage\":{},\"demarrage\":{},\"sans_cible\":{},\"limite\":{},\"incomplet\":{}}}"
        ),
        a.motif(),
        a.invalide,
        a.forme,
        a.consultation,
        a.gestion,
        a.descendant,
        a.parents_multiples,
        a.image_partagee,
        a.stockage,
        a.demarrage,
        a.sans_cible,
        a.limite,
        a.incomplet,
    );
    Ok(())
}
