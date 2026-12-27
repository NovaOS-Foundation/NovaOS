// SPDX-License-Identifier: MIT
//! Codes de PROMPT, sur l'hôte. Depuis un assemblage :
//! `rustup run nightly-2026-12-18 rustc --edition 2024 --test novaOS/tests/invite.rs -o DOSSIER/invite && DOSSIER/invite`
extern crate alloc;

// Le module lu ici importe `nova_cli` : ce banc en tient lieu.
extern crate self as nova_cli;

#[allow(dead_code)]
#[path = "../abi/terminal.rs"]
pub mod tty;
#[allow(dead_code)]
pub mod runtime {
    pub const CLOCK_UTC: u64 = 0;
    pub const DENIED: u64 = 5;
    pub const BAD_ARGUMENT: u64 = 3;
    pub type Result<T> = core::result::Result<T, u64>;
    pub fn call(_: u64, _: u64, _: u64, _: u64) -> u64 { unreachable!() }
    pub fn value(_: u64) -> Result<u64> { unreachable!() }
}
pub mod console {
    use crate::runtime::Result;
    pub use crate::tty::printable as safe;
    pub fn write(_: u8, _: &str) -> Result<()> { unreachable!() }
    pub fn styled(_: u64, _: &str) -> Result<()> { unreachable!() }
}
pub mod fileapi {
    pub struct Client;
    impl Client {
        pub fn has_ports(&self) -> bool { unreachable!() }
    }
}
pub mod directory {
    pub fn cwd(_: &mut crate::fileapi::Client) -> crate::runtime::Result<String> { unreachable!() }
}
mod accounts {
    pub fn who() -> Option<(String, bool)> { unreachable!() }
}
#[allow(dead_code)]
#[path = "../../components/shell/prompt.rs"]
mod prompt;
use prompt::{SCREEN, expand};

const VERT: u64 = 0x0a;
const BLEU: u64 = 0x0c;
const BLANC: u64 = 0x0f;
const GRAS: u64 = 0x10;
/// 26 décembre 2026, 23:37:31.
const HEURE: Option<u64> = Some(1_798_328_251);

fn lire(source: &str, heure: Option<u64>, dossier: &str) -> Vec<Vec<(u64, String)>> {
    expand(source, heure, dossier, ("theo", false))
}
fn texte(source: &str) -> String {
    let lignes = lire(source, HEURE, "/documents");
    lignes.iter().map(|l| l.iter().map(|(_, s)| s.as_str()).collect::<String>()).collect::<Vec<_>>().join("\n")
}
fn t(forme: u64, s: &str) -> (u64, String) {
    (forme, s.into())
}

#[test]
fn invite_de_depart() {
    assert_eq!(lire(SCREEN, HEURE, "/documents"), [
        vec![t(GRAS | VERT, "theo@novaos"), t(VERT, " "), t(GRAS | BLEU, "[23:37:31]"), t(BLEU, " "), t(BLANC, "[/documents]")],
        vec![t(BLEU, "->"), t(GRAS | BLEU, " %"), t(0, " ")],
    ]);
}

#[test]
fn compte() {
    let voir = |compte, admin| expand("%n@%m %#", None, "", (compte, admin))[0][0].1.clone();
    assert_eq!(voir("anonyme", false), "anonyme@novaos %");
    assert_eq!(voir("theo", true), "theo@novaos #");
}

#[test]
fn couleurs_et_gras() {
    assert_eq!(lire("a%Bb%F{green}c%bd%fe%F{2}f%F{default}g", None, ""),
        [vec![t(0, "a"), t(GRAS, "b"), t(GRAS | VERT, "c"), t(VERT, "d"), t(0, "e"), t(VERT, "f"), t(0, "g")]]);
}

#[test]
fn dates() {
    assert_eq!(texte("%D{%Y-%m-%d %H:%M:%S|%F|%T|%X|%R|%y|%%|%q|%}"), "2026-12-26 23:37:31|2026-12-26|23:37:31|23:37:31|23:37|26|%|%q|%");
    for (secondes, date) in [(0, "1970-01-01"), (951_782_400, "2000-02-29"), (951_868_800, "2000-03-01"),
        (4_107_542_400, "2100-03-01"), (1_735_603_200, "2024-12-31")] {
        assert_eq!(lire("%D{%F}", Some(secondes), ""), [vec![t(0, date)]]);
    }
    // Une horloge illisible ne donne jamais une fausse heure.
    assert_eq!(lire("%* %D{%F}", None, ""), [vec![t(0, "--:--:-- ----------")]]);
}

#[test]
fn rien_n_est_execute_ni_relu() {
    // Les codes d'Oh My Zsh, inconnus de nsh, restent visibles.
    for source in ["$(git_prompt_info)", "`ls`", "%{x%}", "%K{red}", "%F{rose}", "%F{8}", "%F{green", "%D{%H", "%D", "%", "é%"] {
        assert_eq!(texte(source), source);
    }
    assert_eq!(texte("100%% %#"), "100% %");
    // Un nom de compte ne se relit pas comme un code.
    assert_eq!(expand("%n", None, "", ("%m", false)), [vec![t(0, "%m")]]);
    // Un nom de dossier peut contenir des codes et des caractères interdits à l'écran.
    assert_eq!(lire("%~\n%B", HEURE, "/%F{red}%n\x1b[2J\u{202e}"), [vec![t(0, "/%F{red}%n?[2J?")], vec![]]);
}

#[test]
fn longueur_bornee() {
    let octets: usize = lire(&"%~".repeat(2048), None, &"d".repeat(8192)).iter().flatten().map(|(_, s)| s.len()).sum();
    assert_eq!(octets, 16 * 1024);
}
