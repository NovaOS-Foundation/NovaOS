//! Vérifie les données compilées et le parseur réel hors de la VM.
extern crate alloc;
extern crate self as nova_cli;
#[path = "../../components/shell/doc_options.rs"]
mod doc_options;
pub mod tty {
    pub const OUTPUT: u64 = 1;
    pub const ERROR: u64 = 2;
}
pub mod console {
    use std::cell::RefCell;
    thread_local! { pub static LOG: RefCell<String> = RefCell::new(String::new()); }
    pub fn write(_: u64, s: &str) -> crate::runtime::Result<()> {
        LOG.with(|log| log.borrow_mut().push_str(s));
        Ok(())
    }
    pub use write as printable;
}
#[allow(dead_code)]
#[path = "../../components/libraries/command.rs"]
mod command;
#[path = "../../components/libraries/documentation.rs"]
mod documentation;
#[allow(dead_code)]
#[path = "../../components/libraries/options.rs"]
mod options;
mod runtime {
    pub const BAD_ARGUMENT: u64 = 3;
    pub type Result<T> = core::result::Result<T, u64>;
}

fn texte(lignes: &[documentation::Line]) -> String {
    lignes.iter().map(|l| l.text.clone() + "\n").collect()
}

/// Présentation : titres collés à gauche et en gras, texte en retrait, rien hors de l'écran.
fn verifier(page: &documentation::Page, path: &[&str], lang: documentation::Language, width: usize) {
    let lignes = page.manual(path, lang, width).unwrap();
    for l in &lignes {
        assert!(l.text.chars().count() <= width, "{} {width} : {}", page.name, l.text);
        assert!(!l.text.ends_with(' '), "{} {width} : espace final {:?}", page.name, l.text);
        assert_eq!(l.runs().map(|(_, t)| t).collect::<String>(), l.text);
        assert!(l.runs().all(|(s, t)| s != documentation::UNDERLINE || !t.contains(' ')), "{}", l.text);
    }
    assert!(lignes.windows(2).all(|l| !(l[0].text.is_empty() && l[1].text.is_empty())), "{} : deux lignes vides", page.name);
    if width >= 79 {
        for l in &lignes[1..lignes.len() - 1] {
            let titre = l.runs().count() == 1 && l.runs().all(|(s, _)| s == documentation::BOLD);
            assert!(l.text.is_empty() || titre || l.text.starts_with("     "), "{} : {}", page.name, l.text);
        }
    }
}

#[test]
fn catalogue_et_rendu() {
    for lang in [
        documentation::Language::English,
        documentation::Language::French,
    ] {
        let mut names = std::collections::BTreeSet::new();
        for page in documentation::PAGES {
            assert!(names.insert(page.name));
            let help = page.help(&[], lang).unwrap();
            for width in [20, 40, 79, 210] {
                verifier(page, &[], lang, width);
            }
            let manual = texte(&page.manual(&[], lang, 210).unwrap());
            for titre in [["NAME", "RIGHTS", "EXIT STATUS", "EXAMPLES"], ["NOM", "DROITS NÉCESSAIRES", "CODE DE RETOUR", "EXEMPLES"]]
                [usize::from(lang == documentation::Language::French)]
            {
                assert!(manual.contains(&format!("\n\n{titre}\n     ")), "{} {titre}", page.name);
            }
            assert!(help.starts_with(&format!("{} — ", page.name)) && help.ends_with(&format!(" man {}\n", page.name)));
            // Toute phrase existe dans les deux langues, et aucune marque ne reste ouverte.
            for field in page.synopsis.get(lang).lines().chain([page.summary.get(lang), page.rights.get(lang)]) {
                assert!(!field.is_empty(), "{}", page.name);
            }
            for sortie in [&help, &manual] {
                assert!(!sortie.contains(['‹', '›', '⟨', '⟩']), "{}", page.name);
            }
            for (tag, _) in page.topics {
                let path: Vec<_> = tag.get(documentation::Language::English).split_whitespace()
                    .take_while(|w| !w.contains('⟨') && !w.starts_with('['))
                    .map(|w| w.trim_matches(['‹', '›'])).collect();
                verifier(page, &path, lang, 79);
                assert!(page.help(&path, lang).unwrap().starts_with(&format!("{} {}", page.name, path.join(" "))));
            }
            assert!(page.manual(&["inconnue"], lang, 79).is_none() && page.help(&["inconnue"], lang).is_none());
        }
        assert_eq!(names.len(), 49);
    }
}

#[test]
fn sections() {
    let nom = |args: &[&'static str]| documentation::search(args).map(|(p, suite)| (p.name, suite.len()));
    assert_eq!(nom(&["crontab"]), Some(("crontab", 0)));
    assert_eq!(nom(&["1", "crontab"]), Some(("crontab", 0)));
    assert_eq!(nom(&["5", "crontab"]), Some(("crontab.5", 0)));
    assert_eq!(nom(&["cron"]), Some(("cron.8", 0)));
    assert_eq!(nom(&["8", "crond"]), Some(("cron.8", 0)));
    assert_eq!(nom(&["service", "list"]), Some(("service", 1)));
    for absente in [&["5", "cp"][..], &["8", "crontab"], &["5"], &[]] {
        assert_eq!(nom(absente), None);
    }
}

#[test]
fn grammaire_des_utilitaires() {
    for lang in [
        documentation::Language::English,
        documentation::Language::French,
    ] {
        for page in documentation::PAGES {
            let name = page.name;
            let Some(p) = command::Program::named(name, false) else {
                continue;
            };
            for x in page
                .help(&[], lang)
                .unwrap()
                .lines()
                .filter(|l| l.starts_with("  -"))
                .collect::<String>()
                .split(|c: char| !(c.is_ascii_alphanumeric() || c == '-'))
                .filter(|x| x.starts_with("--") && x.len() > 2)
            {
                let extra = if x == "--width"
                    || matches!(name, "head" | "tail") && matches!(x, "--lines" | "--bytes")
                {
                    vec![x, "8"]
                } else {
                    vec![x]
                };
                assert!(options::parse(p, &extra).is_ok(), "{name} {x}");
            }
            assert!(options::parse(p, &["--inconnue"]).is_err());
            let o = options::parse(p, &["--", "--help", "--version", "--inconnue"]).unwrap();
            assert_eq!(o.files, ["--help", "--version", "--inconnue"]);
            assert!(!o.help && !o.version);
        }
    }
}

#[test]
fn aiguillage_sans_aucune_interface_metier() {
    for lang in [
        documentation::Language::English,
        documentation::Language::French,
    ] {
        for page in documentation::PAGES {
            for (option, output) in [
                ("--help", page.help(&[], lang).unwrap()),
                ("--version", page.version(lang)),
            ] {
                console::LOG.with(|log| log.borrow_mut().clear());
                assert_eq!(doc_options::answer(page.name, &[option], lang, false), Ok(Some(0)));
                console::LOG.with(|log| assert_eq!(*log.borrow(), output));
            }
            assert_eq!(
                doc_options::answer(page.name, &["--inconnue"], lang, false),
                Ok(Some(3))
            );
            assert_eq!(
                doc_options::answer(page.name, &["--", "--inconnue"], lang, false),
                Ok(None)
            );
        }
    }
}

#[test]
fn etiquettes_bcp47() {
    use documentation::Language::{self, English, French};
    for tag in [
        "fr",
        "FR",
        "fr-FR",
        "fr-CA",
        "fr-BE",
        "fr-CH",
        "fr-zzzz",
        "fr-Zzzz",
        "fr-1694acad",
        "Fr-Latn-419",
        "fr-1996",
        "fr-u-ca-gregory",
        "fr-x-a",
        "fr-Latn-CA-1996-x-demo",
    ] {
        assert_eq!(Language::from_tag(Some(tag)), French, "{tag}");
    }
    for tag in [
        "",
        "frr",
        "français",
        "en-FR",
        "en-US",
        "de-DE",
        "es-ES",
        "zz",
        "fr--CA",
        "fr-zzzzz",
        "fr-Latn-CA-Zzzzz",
        "fr-Abcd",
        "fr-999",
        "fr-abc",
        "fr_CA",
        "fr.UTF-8",
        "fr-",
        "fr-x",
        "fr-x-",
        "fr-CA-FR",
        "fr-a",
        "fr-1996-1996",
        "fr-a-test-A-text",
        "fr-abcdefghij",
        "fr-ÇÀ",
        " fr",
    ] {
        assert_eq!(Language::from_tag(Some(tag)), English, "{tag}");
    }
    assert_eq!(Language::from_tag(None), English);
}

#[path = "../kernel/src/sched/process/ipc/document_launch.rs"]
mod document_launch;
#[allow(dead_code)]
#[path = "../abi/terminal.rs"]
mod terminal;

#[test]
fn admission_documentaire_stricte() {
    fn argv(args: &[&str]) -> Vec<u8> {
        let mut data = vec![args.len() as u8];
        for arg in args {
            data.extend_from_slice(&(arg.len() as u16).to_le_bytes());
            data.extend_from_slice(arg.as_bytes());
        }
        data
    }
    let ports = u64::from(terminal::OUTPUT | terminal::ERROR);
    let allowed = |bytes: &[u8]| document_launch::eligible(true, (0, 0), ports, 0, bytes);
    for option in ["--help", "--version"] {
        assert!(allowed(&argv(&[option])));
        for tag in ["nsh-doc=fr", "nsh-doc=en"] {
            let args = [option, "--", tag];
            let wire = argv(&args);
            assert!(allowed(&wire));
            assert_eq!(
                documentation::child_language(&args),
                documentation::Language::from_tag(tag.strip_prefix("nsh-doc="))
            );
            for n in 0..wire.len() {
                assert!(!allowed(&wire[..n]));
            }
            let mut extra = wire.clone();
            extra.push(0);
            assert!(!allowed(&extra));
            for (catalogued, handles, streams, prep) in [
                (false, (0, 0), ports, 0),
                (true, (1, 2), ports, 0),
                (true, (0, 0), ports | 1, 0),
                (true, (0, 0), ports, 5),
            ] {
                assert!(!document_launch::eligible(
                    catalogued, handles, streams, prep, &wire
                ));
            }
        }
    }
    for bad in [
        vec!["--", "--help"],
        vec!["--help", "--", "path"],
        vec!["-f", "--", "nsh-doc=fr"],
        vec!["--help", "--", "nsh-doc=fr", "/voisin"],
    ] {
        assert!(!allowed(&argv(&bad)));
    }
}
