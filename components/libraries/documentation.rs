//! Pages publiques du manuel. Les versions suivent le paquet qui construit le binaire.
use alloc::{format, string::String, vec::Vec};
use core::fmt::Write;
use unicode_width::UnicodeWidthChar;

#[path = "documentation_locale.rs"]
mod locale;
#[path = "documentation_pages.rs"]
mod pages;
pub use locale::Language;
pub use pages::PAGES;

#[derive(Clone, Copy)]
pub struct Text(&'static str, &'static str);
impl Text {
    pub fn get(self, lang: Language) -> &'static str {
        lang.select(self.0, self.1)
    }
}

/// Un paragraphe, ou une liste dont les descriptions sont alignées dans une colonne.
pub enum Block {
    P(Text),
    List(&'static [(Text, Text)]),
}
/// Code de retour : la phrase commune, complétée, ou une phrase propre à la commande.
pub enum Status {
    Usual(Text),
    Own(Text),
}

pub struct Page {
    pub name: &'static str,
    pub provider: &'static str,
    pub summary: Text,
    /// Une forme par ligne.
    pub synopsis: Text,
    pub body: &'static [Block],
    /// Sous-commandes, que `man` sait aussi montrer seules.
    pub topics: &'static [(Text, Text)],
    pub rights: Text,
    pub status: Status,
    /// Phrase, puis lignes à taper.
    pub examples: &'static [(Text, Text)],
    pub limits: Text,
}

pub const PLAIN: u8 = 0;
pub const BOLD: u8 = 1;
pub const UNDERLINE: u8 = 2;

/// Ligne prête à afficher : le texte, puis les fins de ses parties et leur forme.
#[derive(Default)]
pub struct Line {
    pub text: String,
    runs: Vec<(usize, u8)>,
}
impl Line {
    fn push(&mut self, text: &str, style: u8) {
        if text.is_empty() {
            return;
        }
        self.text.push_str(text);
        let end = self.text.len();
        match self.runs.last_mut() {
            Some(last) if last.1 == style => last.0 = end,
            _ => self.runs.push((end, style)),
        }
    }
    fn pad(&mut self, column: usize) {
        for _ in self.width()..column {
            self.push(" ", PLAIN);
        }
    }
    fn width(&self) -> usize {
        columns(&self.text)
    }
    pub fn runs(&self) -> impl Iterator<Item = (u8, &str)> {
        let mut start = 0;
        self.runs.iter().map(move |&(end, style)| (style, &self.text[core::mem::replace(&mut start, end)..end]))
    }
}
fn columns(text: &str) -> usize {
    text.chars().map(|c| c.width().unwrap_or(0)).sum()
}

/// Lit les marques. Une option est en gras partout, `name` seulement en début de texte.
fn styled(text: &str, name: &str) -> Vec<(char, u8)> {
    let mut out: Vec<(char, u8)> = Vec::new();
    let mut style = PLAIN;
    // Octets encore en gras : le nom de la commande ou une option.
    let mut bold = 0;
    if text.strip_prefix(name).is_some_and(|rest| rest.is_empty() || rest.starts_with(' ')) {
        bold = name.len();
    }
    for (i, c) in text.char_indices() {
        match c {
            '‹' => style = BOLD,
            '⟨' => style = UNDERLINE,
            '›' | '⟩' => style = PLAIN,
            _ => {
                let free = !out.last().is_some_and(|&(before, _)| before.is_alphanumeric() || matches!(before, '-' | '_' | '/' | '.'));
                if style == PLAIN && bold == 0 && c == '-' && free {
                    let n = text[i..].bytes().take_while(|b| b.is_ascii_alphanumeric() || *b == b'-').count();
                    bold = if n > 1 { n } else { 0 };
                }
                out.push((c, if bold > 0 { BOLD } else { style }));
                bold = bold.saturating_sub(c.len_utf8());
            }
        }
    }
    out
}

/// Le même texte sans ses marques.
fn plain(text: &str) -> String {
    text.chars().filter(|c| !matches!(c, '‹' | '›' | '⟨' | '⟩')).collect()
}

/// Mise en page pour une largeur donnée.
struct Layout {
    lines: Vec<Line>,
    width: usize,
    lang: Language,
}
impl Layout {
    fn blank(&mut self) {
        self.lines.push(Line::default());
    }
    fn section(&mut self, title: &str) {
        self.blank();
        let mut line = Line::default();
        line.push(title, BOLD);
        self.lines.push(line);
    }
    /// Ajoute le texte à `line`, suivi de lignes en retrait. Aucun mot n'est perdu : plus
    /// large que l'écran, il est coupé.
    fn fill(&mut self, mut line: Line, text: &[(char, u8)], indent: usize) {
        let indent = if indent + 20 > self.width { 0 } else { indent };
        let mut fresh = true;
        let mut sentence = false;
        for word in text.split(|&(c, _)| c == ' ').filter(|w| !w.is_empty()) {
            let size: usize = word.iter().map(|(c, _)| c.width().unwrap_or(0)).sum();
            // Usage anglais du manuel : deux espaces entre deux phrases.
            let gap = match () {
                _ if fresh => 0,
                _ if sentence && self.lang == Language::English => 2,
                _ => 1,
            };
            if !fresh && line.width() + gap + size > self.width {
                self.lines.push(core::mem::take(&mut line));
                line.pad(indent);
            } else {
                // Deux mots d'une même forme ne la prolongent pas sur l'espace.
                (0..gap).for_each(|_| line.push(" ", PLAIN));
            }
            for &(c, style) in word {
                if line.width() + c.width().unwrap_or(0) > self.width {
                    self.lines.push(core::mem::take(&mut line));
                }
                line.push(c.encode_utf8(&mut [0; 4]), style);
            }
            fresh = false;
            // Les points de suite d'un synopsis (« ... ») ne ferment pas une phrase.
            sentence = matches!(word.last(), Some(('.' | '?', _))) && word.iter().any(|(c, _)| c.is_alphanumeric());
        }
        self.lines.push(line);
    }
    fn paragraph(&mut self, text: &str, indent: usize) {
        let mut line = Line::default();
        line.pad(indent);
        self.fill(line, &styled(text, "\0"), indent);
    }
    fn synopsis(&mut self, form: &str, name: &str) {
        let mut line = Line::default();
        line.pad(MARGIN);
        self.fill(line, &styled(form, name), MARGIN + columns(name) + 1);
    }
    fn list(&mut self, items: &[(Text, Text)]) {
        let tags = || items.iter().map(|(tag, _)| columns(&plain(tag.get(self.lang))));
        let column = MARGIN + 2 + tags().filter(|&n| n <= TAG_MAX).max().unwrap_or(0).max(4);
        let column = if column + 20 > self.width { MARGIN } else { column };
        for (n, (tag, text)) in items.iter().enumerate() {
            if n > 0 {
                self.blank();
            }
            let mut line = Line::default();
            line.pad(MARGIN);
            let tag = styled(tag.get(self.lang), "\0");
            if MARGIN + tag.len() + 2 > column {
                // Un nom trop long garde sa ligne, comme dans tout manuel.
                self.fill(core::mem::take(&mut line), &tag, MARGIN);
            } else {
                for (c, style) in tag {
                    line.push(c.encode_utf8(&mut [0; 4]), style);
                }
            }
            line.pad(column);
            self.fill(line, &styled(text.get(self.lang), "\0"), column);
        }
    }
    /// Titre courant : à gauche, au centre et à droite.
    fn title(&mut self, left: &str, center: &str, right: &str) {
        let mut line = Line::default();
        line.push(left, PLAIN);
        let middle = (self.width.saturating_sub(columns(center)) / 2).max(line.width() + 1);
        if middle + columns(center) < self.width {
            line.pad(middle);
            line.push(center, PLAIN);
        }
        let end = self.width.saturating_sub(columns(right));
        if end > line.width() {
            line.pad(end);
            line.push(right, PLAIN);
        }
        self.lines.push(line);
    }
}
const MARGIN: usize = 5;
/// Au-delà, une option occupe seule sa ligne.
const TAG_MAX: usize = 28;

pub fn lookup(name: &str) -> Option<&'static Page> {
    search(&[name]).map(|(page, _)| page)
}
/// Page désignée par les arguments de `man`, et la sous-commande qui suit. Un numéro de
/// section peut précéder le nom : « man 5 crontab ».
pub fn search<'a, 'b>(args: &'a [&'b str]) -> Option<(&'static Page, &'a [&'b str])> {
    let (first, rest) = args.split_first()?;
    let section = Some(*first).filter(|s| s.len() == 1 && s.as_bytes()[0].is_ascii_digit());
    let (name, rest) = if section.is_some() { rest.split_first()? } else { (first, rest) };
    let name = if *name == "crond" { "cron" } else { name };
    let page = PAGES.iter().find(|p| match section {
        Some(section) => p.title() == (name, section),
        None => p.name == name || p.title().0 == name,
    })?;
    Some((page, rest))
}

impl Page {
    /// Nom affiché et section. Hors des commandes générales, `name` finit par sa section.
    fn title(&self) -> (&'static str, &'static str) {
        self.name.split_once('.').unwrap_or((self.name, "1"))
    }

    fn component(&self) -> String {
        format!("{} {}", if self.provider == "nova-cli" { "nova-cli" } else { "nsh" }, env!("CARGO_PKG_VERSION"))
    }

    pub fn version(&self, lang: Language) -> String {
        let provider = match self.provider {
            "intégrée à nsh" => lang.select("nsh builtin", "intégrée à nsh"),
            other => other,
        };
        format!("{} ({provider}) — {}\n", self.name, self.component())
    }

    /// Sous-commande désignée par ses mots fixes, écrits en minuscules.
    fn topic(&self, path: &[&str]) -> Option<&'static (Text, Text)> {
        self.topics.iter().find(|(tag, _)| {
            plain(tag.get(Language::English))
                .split_ascii_whitespace()
                .zip(tag.get(Language::English).split_ascii_whitespace())
                .take_while(|(word, marked)| !marked.contains('⟨') && word.bytes().all(|c| c.is_ascii_lowercase()))
                .map(|(word, _)| word)
                .eq(path.iter().copied())
        })
    }

    /// Page de `man`, mise en forme pour `width` colonnes.
    pub fn manual(&self, path: &[&str], lang: Language, width: usize) -> Option<Vec<Line>> {
        let topic = match path {
            [] => None,
            _ => Some(self.topic(path)?),
        };
        let mut page = Layout { lines: Vec::new(), width: width.max(20), lang };
        let (own, section) = self.title();
        let title = format!("{}({section})", own.to_uppercase());
        page.title(&title, match section {
            "5" => lang.select("File Formats Manual", "Manuel des formats de fichiers"),
            "8" => lang.select("System Manager's Manual", "Manuel de l’administrateur"),
            _ => lang.select("General Commands Manual", "Manuel général des commandes"),
        }, &title);

        page.section(lang.select("NAME", "NOM"));
        let (name, summary) = match topic {
            None => (String::from(own), self.summary),
            Some((_, text)) => (format!("{} {}", own, path.join(" ")), *text),
        };
        page.paragraph(&format!("‹{name}› — {}", summary.get(lang)), MARGIN);

        page.section("SYNOPSIS");
        match topic {
            None => self.synopsis.get(lang).lines().for_each(|form| page.synopsis(form, own)),
            Some((tag, _)) => page.synopsis(&format!("{} {}", own, tag.get(lang)), own),
        }

        page.section("DESCRIPTION");
        for (n, block) in self.body.iter().enumerate() {
            if n > 0 {
                page.blank();
            }
            match block {
                Block::P(text) => page.paragraph(text.get(lang), MARGIN),
                Block::List(items) => page.list(items),
            }
        }
        if topic.is_none() && !self.topics.is_empty() {
            page.blank();
            page.paragraph(lang.select("The following commands are available:", "Les commandes suivantes sont disponibles :"), MARGIN);
            page.blank();
            page.list(self.topics);
        }

        page.section(lang.select("RIGHTS", "DROITS NÉCESSAIRES"));
        page.paragraph(self.rights.get(lang), MARGIN);

        page.section(lang.select("EXIT STATUS", "CODE DE RETOUR"));
        let status = match &self.status {
            Status::Own(text) => String::from(text.get(lang)),
            Status::Usual(text) => format!(
                "{} {}",
                match lang {
                    Language::English => format!("The ‹{}› utility exits 0 on success, 3 if an argument is invalid, and >0 if another error occurs.", self.name),
                    Language::French => format!("‹{}› rend 0 en cas de succès, 3 si un argument est invalide et un autre code supérieur à 0 pour toute autre erreur.", self.name),
                },
                text.get(lang)
            ),
        };
        page.paragraph(&status, MARGIN);

        page.section(lang.select("EXAMPLES", "EXEMPLES"));
        for (n, (text, commands)) in self.examples.iter().enumerate() {
            if n > 0 {
                page.blank();
            }
            page.paragraph(text.get(lang), MARGIN);
            page.blank();
            for command in commands.get(lang).lines() {
                let mut line = Line::default();
                line.pad(MARGIN + 6);
                let text: Vec<_> = format!("$ {command}").chars().map(|c| (c, PLAIN)).collect();
                page.fill(line, &text, MARGIN + 8);
            }
        }

        if !self.limits.get(lang).is_empty() {
            page.section(lang.select("CAVEATS", "LIMITES"));
            page.paragraph(self.limits.get(lang), MARGIN);
        }
        page.blank();
        page.title("NovaOS", &self.component(), "NovaOS");
        Some(page.lines)
    }

    /// Aide courte de `--help`, en texte simple : un programme lancé ne peut rien mettre en forme.
    pub fn help(&self, path: &[&str], lang: Language) -> Option<String> {
        let mut text = String::new();
        let usage = lang.select("Usage:", "Syntaxe :");
        let list = |text: &mut String, items: &[(Text, Text)]| {
            for (tag, description) in items {
                let _ = writeln!(text, "  {} — {}", plain(tag.get(lang)), plain(description.get(lang)));
            }
        };
        if path.is_empty() {
            let _ = writeln!(text, "{} — {}", self.name, plain(self.summary.get(lang)));
            for form in self.synopsis.get(lang).lines() {
                let _ = writeln!(text, "{usage} {}", plain(form));
            }
            for block in self.body {
                match block {
                    // Le paragraphe qui annonce une liste la précède aussi dans l'aide.
                    Block::P(p) => {
                        let _ = writeln!(text, "{}", plain(p.get(lang)));
                    }
                    Block::List(items) => list(&mut text, items),
                }
            }
            list(&mut text, self.topics);
        } else {
            let (tag, description) = self.topic(path)?;
            let _ = writeln!(text, "{} {} — {}", self.name, plain(tag.get(lang)), plain(description.get(lang)));
            let _ = writeln!(text, "{usage} {} {}", self.name, plain(tag.get(lang)));
        }
        let _ = writeln!(text, "{}", lang.select("--help: help; --version: version.", "--help : aide ; --version : version."));
        let _ = writeln!(text, "{}", lang.select("Examples:", "Exemples :"));
        for (_, commands) in self.examples {
            for command in commands.get(lang).lines() {
                let _ = writeln!(text, "  {command}");
            }
        }
        let _ = writeln!(text, "{} man {}", lang.select("Manual:", "Manuel :"), self.name);
        Some(text)
    }
}

/// Argument de présentation privé d'un lancement documentaire, sans valeur de capacité.
pub fn child_language(args: &[&str]) -> Language {
    if matches!(args, ["--help" | "--version", "--", "nsh-doc=fr"]) {
        Language::French
    } else {
        Language::English
    }
}
