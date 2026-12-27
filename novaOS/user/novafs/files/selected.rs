//! Le parent prépare des vues par opérande avant la publication de l'enfant.
//! Un emplacement reconnaît exactement un nom dans un parent déjà résolu.
use super::*;

/// Copie en préparation, sous un nom provisoire du dossier de destination.
pub(super) struct Copie {
    pub dossier: u64,
    pub nom: String,
    /// Le même, tel qu'il est sur la clé : il doit pouvoir être retiré sans clé ouverte.
    pub brut: String,
    pub id: u64,
}

pub(super) struct Target {
    scope: u8,
    pub(super) id: u64,
    name: String,
    kind: Kind,
    basename: String,
    /// Ancien fichier épinglé par SELECT_REPLACE, le seul qui puisse perdre son nom.
    replaced: Option<u64>,
}

pub(super) fn stage(s: &Session, c: &mut Client, q: &Frame) -> rt::Result<()> {
    if let Some(e) = s.failed {
        return Err(e);
    }
    let n = w::length(q);
    shape(
        c.mounted
            && !c.closed
            && q[0] == w::VERSION
            && q[3] == 0
            && q[6..8] == [0; 2]
            && w::word(q, 8) == c.id
            && q[16..40] == [0; 24]
            && n <= w::FRAGMENT
            && q[w::PAYLOAD + n..].iter().all(|&b| b == 0),
    )?;
    let scope = q[2];
    if scope == 0 {
        shape(n == 0)?;
        c.targets.clear();
        c.paths = Default::default();
        return Ok(());
    }
    if c.targets.len() >= 32 {
        return Err(rt::LIMIT);
    }
    let name = c.take_path(0, &q[w::PAYLOAD..w::PAYLOAD + n])?;
    let fs = s.fs.as_ref().ok_or(rt::CLOSED)?;
    let droits = s.droits.as_ref();
    let (base, path, rights) = if let Some(p) = name.strip_prefix('/') {
        (fs.root_id(), if p.is_empty() { "." } else { p }, c.rights)
    } else {
        (c.cwd.0, name.as_str(), c.cwd.1)
    };
    let needed = w::TRAVERSE
        | match scope {
            w::SELECT_FILE => w::FILE_READ,
            w::SELECT_LIST | w::SELECT_TREE => w::ENUMERATE,
            w::SELECT_COPY_TREE => w::ENUMERATE | w::FILE_READ,
            w::SELECT_NEW | w::SELECT_TOUCH => w::ADD | w::FILE_WRITE,
            w::SELECT_COPY_DEST => w::ADD | w::FILE_WRITE,
            w::SELECT_REPLACE => w::ADD | w::REMOVE | w::FILE_WRITE,
            w::SELECT_FROM => w::MOVE | w::REMOVE,
            w::SELECT_TO => w::MOVE | w::ADD,
            _ => return Err(rt::BAD_ARGUMENT),
        };
    if rights & needed != needed {
        return Err(rt::DENIED);
    }
    let destination = matches!(scope, w::SELECT_NEW | w::SELECT_COPY_DEST | w::SELECT_TO);
    let directory_dest = if destination {
        match droits::chercher(droits, fs, base, path) {
            Ok(st) if st.kind == Kind::Directory => Some(st.id),
            Ok(_) | Err(Error::NotFound) => None,
            Err(e) => return Err(namespace::error(e)),
        }
    } else {
        None
    };
    let existing_touch = if scope == w::SELECT_TOUCH {
        match droits::chercher(droits, fs, base, path) {
            Ok(st) => Some(st),
            Err(Error::NotFound) => None,
            Err(e) => return Err(namespace::error(e)),
        }
    } else {
        None
    };
    let (id, leaf, kind) = if let Some(st) = existing_touch {
        (st.id, String::new(), st.kind)
    } else if let Some(dir) = directory_dest {
        let source = c.targets.first().ok_or(rt::BAD_ARGUMENT)?;
        shape(!source.basename.is_empty())?;
        if source.name.is_empty() && source.id == dir {
            return Err(rt::BAD_ARGUMENT);
        }
        (dir, source.basename.clone(), Kind::Directory)
    } else if matches!(
        scope,
        w::SELECT_FILE | w::SELECT_LIST | w::SELECT_TREE | w::SELECT_COPY_TREE
    ) {
        let st = droits::chercher(droits, fs, base, path).map_err(namespace::error)?;
        if scope == w::SELECT_FILE && st.kind != Kind::File {
            return Err(w::IS_DIR);
        }
        (st.id, String::new(), st.kind)
    } else {
        let (parent, leaf) = path.rsplit_once('/').unwrap_or((".", path));
        shape(!matches!(leaf, "" | "." | "..") && leaf.len() <= 255 && !parent.is_empty())?;
        let st = droits::chercher(droits, fs, base, parent).map_err(namespace::error)?;
        if st.kind != Kind::Directory {
            return Err(w::NOT_DIR);
        }
        (st.id, String::from(leaf), Kind::Directory)
    };
    // Dit au lanceur qu'il faut un accord, avant que le programme n'échoue. Montrer un fichier
    // dans une liste n'en demande pas.
    if !(scope == w::SELECT_LIST && kind == Kind::File) && droits::ferme(droits, fs, id).map_err(namespace::error)? {
        return Err(w::SEALED);
    }
    let replaced = if scope == w::SELECT_REPLACE {
        let st = droits::chercher(droits, fs, id, &leaf).map_err(namespace::error)?;
        if st.kind != Kind::File {
            return Err(w::IS_DIR);
        }
        Some(st.id)
    } else {
        None
    };
    let basename = if !leaf.is_empty() {
        leaf.clone()
    } else if scope == w::SELECT_FILE || scope == w::SELECT_COPY_TREE {
        let (parent, brut) = fs.parent_name(id).map_err(namespace::error)?;
        droits::nom(droits, fs, parent, brut).map_err(namespace::error)?
    } else {
        String::new()
    };
    c.targets.try_reserve(1).map_err(|_| rt::NO_MEMORY)?;
    c.targets.push(Target {
        scope,
        id,
        name: leaf,
        kind,
        basename,
        replaced,
    });
    Ok(())
}

pub(super) fn admit(c: &mut Client, targets: &[Target]) -> rt::Result<()> {
    c.handles
        .try_reserve(targets.len())
        .map_err(|_| rt::NO_MEMORY)?;
    if let [dest, src] = targets
        && matches!(dest.scope, w::SELECT_NEW | w::SELECT_REPLACE)
        && src.scope == w::SELECT_FILE
    {
        c.copy_source = Some(2);
    }
    for (i, t) in targets.iter().enumerate() {
        let rights = match t.scope {
            w::SELECT_FILE => w::READABLE,
            w::SELECT_TREE | w::SELECT_COPY_TREE if t.kind == Kind::Directory => {
                w::TRAVERSE
                    | w::ENUMERATE
                    | if t.scope == w::SELECT_COPY_TREE {
                        w::FILE_READ
                    } else {
                        0
                    }
            }
            w::SELECT_COPY_TREE => w::READABLE,
            w::SELECT_LIST if t.kind == Kind::Directory => w::TRAVERSE | w::ENUMERATE,
            w::SELECT_LIST => 0,
            _ => continue,
        };
        c.handles.push(File {
            key: 1 + i as u64,
            id: t.id,
            kind: t.kind,
            rights,
        });
    }
    Ok(())
}

fn put_handle(
    c: &mut Client,
    s: &mut Session,
    id: u64,
    kind: Kind,
    rights: u8,
    a: &mut Frame,
) -> rt::Result<()> {
    // Les slots des opérandes occupent la moitié basse. Le bit haut identifie
    // les handles dérivés pendant la commande et évite toute collision.
    s.next = s
        .next
        .checked_add(1)
        .filter(|v| *v < 1u64 << 63)
        .ok_or(rt::LIMIT)?;
    let key = s.next | 1u64 << 63;
    c.handles.push(File {
        key,
        id,
        kind,
        rights,
    });
    w::set(a, 16, key);
    Ok(())
}

pub(super) fn execute(
    s: &mut Session,
    c: &mut Client,
    owner: &Client,
    targets: &[Target],
    q: &Frame,
    a: &mut Frame,
) -> rt::Result<()> {
    let op = q[1];
    let key = w::word(q, 16);
    if op == w::PUBLISH_TEXT {
        if !matches!(rt::config(1), 41 | 42) || s.droits.is_some() {
            return Err(w::UNSUPPORTED);
        }
        #[cfg(feature = "transactions-t3")]
        if s.tx.pending() {
            return Err(w::BUSY);
        }
        let [dest, src] = targets else {
            return Err(rt::DENIED);
        };
        let h = c.handle(c.copy_source.ok_or(rt::DENIED)?)?;
        if key != 1
            || dest.scope != w::SELECT_NEW
            || src.scope != w::SELECT_FILE
            || h.id != src.id
            || h.rights & w::READABLE == 0
            || !s.writable
        {
            return Err(rt::DENIED);
        }
        if c.copy.is_some() || s.pending.is_some() {
            return Err(w::BUSY);
        }
        let n = w::length(q);
        shape(
            q[2] == 0
                && q[3] == 0
                && q[6..8] == [0; 2]
                && n <= 128 - w::EDIT_BODY
                && q[w::EDIT_BODY + n..].iter().all(|&b| b == 0),
        )?;
        let fs = s.fs.as_mut().ok_or(rt::CLOSED)?;
        let st = fs.stat_id(src.id).map_err(error)?;
        if st.id != w::word(q, 24) || st.revision != w::word(q, 32) || st.size != w::word(q, 40) {
            return Err(rt::REVOKED);
        }
        let pos = usize::try_from(w::word(q, 48)).map_err(|_| rt::LIMIT)?;
        let end = usize::try_from(w::word(q, 56)).map_err(|_| rt::LIMIT)?;
        if fs.atime_policy().is_some() {
            s.clock.sample()?;
        }
        s.dev.start_probe();
        fs.publish_text_copy(
            dest.id,
            &dest.name,
            st,
            pos..end,
            &q[w::EDIT_BODY..w::EDIT_BODY + n],
            w::EDIT_CREDIT,
        )
        .map_err(error)?;
        return Ok(());
    }
    if op == w::COPY_RANGE {
        return copy_range(s, c, q, a);
    }
    if op == w::PATH_FRAGMENT {
        return s.dispatch(c, Some(owner), q, a);
    }
    if key == 0 {
        return Err(rt::DENIED);
    }
    let target = key
        .checked_sub(1)
        .and_then(|i| usize::try_from(i).ok())
        .and_then(|i| targets.get(i));
    if matches!(
        op,
        w::CREATE_NEW | w::TOUCH_SELECTED | w::MOVE_SELECTED | w::PUBLISH_COPY
    ) {
        let t = target.ok_or(rt::DENIED)?;
        let body = if op == w::PUBLISH_COPY && t.replaced.is_some() {
            40
        } else {
            24
        };
        shape(q[4..8] == [0; 4] && q[body..].iter().all(|&b| b == 0))?;
        if s.pending.is_some() {
            return Err(w::BUSY);
        }
        let fs = s.fs.as_mut().ok_or(rt::CLOSED)?;
        let droits = s.droits.as_mut();
        let now = if fs.atime_policy().is_some() {
            Some(s.clock.sample()?)
        } else {
            None
        };
        match op {
            w::CREATE_NEW
                if matches!(
                    t.scope,
                    w::SELECT_NEW | w::SELECT_COPY_DEST | w::SELECT_REPLACE
                ) =>
            {
                if c.handles.len() >= 32 {
                    return Err(rt::LIMIT);
                }
                c.handles.try_reserve(1).map_err(|_| rt::NO_MEMORY)?;
                shape(q[2] == 0 || (q[2] == 1 && t.scope == w::SELECT_COPY_DEST))?;
                let dir = q[2] == 1;
                if dir && let Some(src) = targets.first() {
                    let mut parent = t.id;
                    loop {
                        if parent == src.id {
                            return Err(rt::BAD_ARGUMENT);
                        }
                        if parent == fs.root_id() {
                            break;
                        }
                        parent = fs.parent_name(parent).map_err(namespace::error)?.0;
                    }
                }
                let kind = if dir { Kind::Directory } else { Kind::File };
                if c.copy.is_some() {
                    return Err(w::BUSY);
                }
                match droits::trouver(droits.as_deref(), fs, t.id, &t.name) {
                    Err(Error::NotFound) if t.replaced.is_none() => {}
                    Ok(st) if t.replaced == Some(st.id) => {
                        // Rendre d'abord la place des fichiers déjà remplacés ou retirés.
                        while fs.collection_pending().map_err(error)? {
                            fs.collect().map_err(error)?;
                        }
                    }
                    Ok(_) if t.replaced.is_none() => return Err(w::EXISTS),
                    Ok(_) | Err(Error::NotFound) => return Err(rt::REVOKED),
                    Err(e) => return Err(namespace::error(e)),
                }
                let temp = alloc::format!(".nova-copie-{:016x}", fs.generation());
                if t.name == temp {
                    return Err(w::EXISTS);
                }
                // La source est l'opérande qui n'est pas la destination.
                let source = targets.iter().find(|s| matches!(s.scope, w::SELECT_FILE | w::SELECT_COPY_TREE));
                let garde = match source {
                    Some(s) => droits::garde_de_copie(droits.as_deref(), fs, s.id).map_err(namespace::error)?,
                    None => None,
                };
                let garde = match droits.as_deref() {
                    Some(d) if garde.is_none() => d.garde_imposee(fs, t.id).map_err(namespace::error)?,
                    _ => garde,
                };
                let brut = droits::brut(droits.as_deref(), fs, t.id, &temp).map_err(namespace::error)?;
                let st = droits::creer_pour(droits, fs, t.id, &temp, kind, t.replaced, garde).map_err(namespace::error)?;
                c.copy = Some(Copie { dossier: t.id, nom: temp, brut, id: st.id });
                put_handle(
                    c,
                    s,
                    st.id,
                    kind,
                    if dir {
                        w::TRAVERSE | w::ADD | w::FILE_WRITE
                    } else {
                        w::WRITABLE
                    },
                    a,
                )
            }
            w::PUBLISH_COPY if matches!(t.scope, w::SELECT_NEW | w::SELECT_COPY_DEST) => {
                shape(q[2] == 0)?;
                let k = c.copy.as_ref().ok_or(rt::BAD_ARGUMENT)?;
                if k.dossier != t.id || fs.lookup_at(k.dossier, &k.brut).map_err(namespace::error)?.id != k.id {
                    return Err(rt::REVOKED);
                }
                droits::deplacer(droits, fs, k.dossier, &k.nom, t.id, &t.name)
                    .map_err(namespace::error)?;
                c.copy = None;
                Ok(())
            }
            w::PUBLISH_COPY if t.scope == w::SELECT_REPLACE => {
                shape(q[2] == 0)?;
                let k = c.copy.as_ref().ok_or(rt::BAD_ARGUMENT)?;
                let new = fs.lookup_at(k.dossier, &k.brut).map_err(namespace::error)?;
                let old = match droits::trouver(droits.as_deref(), fs, t.id, &t.name) {
                    Err(Error::NotFound) => return Err(rt::REVOKED),
                    r => r.map_err(namespace::error)?,
                };
                if k.dossier != t.id
                    || new.id != k.id
                    || t.replaced != Some(old.id)
                    || old.id != w::word(q, 24)
                    || old.revision != w::word(q, 32)
                {
                    return Err(rt::REVOKED);
                }
                let entry = |name, st: novafs::Stat| novafs::Entry {
                    parent: t.id,
                    name,
                    id: st.id,
                    revision: st.revision,
                };
                droits::remplacable(droits.as_deref(), fs, t.id, &old).map_err(namespace::error)?;
                let ancien = droits::brut(droits.as_deref(), fs, t.id, &t.name).map_err(namespace::error)?;
                fs.replace_file(entry(&k.brut, new), entry(&ancien, old))
                    .map_err(namespace::error)?;
                droits::oublier(droits, old.id);
                c.copy = None;
                Ok(())
            }
            w::TOUCH_SELECTED if t.scope == w::SELECT_TOUCH => {
                shape(q[2] < 8 && q[2] & 3 != 0)?;
                let object = if t.name.is_empty() {
                    fs.stat_id(t.id)
                } else {
                    droits::chercher(droits.as_deref(), fs, t.id, &t.name)
                };
                let st = match object {
                    Err(Error::NotFound) if q[2] & 4 != 0 => return Ok(()),
                    Err(Error::NotFound) => {
                        now.ok_or(w::UNSUPPORTED)?;
                        droits::creer(droits, fs, t.id, &t.name, Kind::File)
                            .map_err(namespace::error)?;
                        return Ok(());
                    }
                    r => r.map_err(namespace::error)?,
                };
                let stamp = now.ok_or(w::UNSUPPORTED)?;
                droits::exiger(droits.as_deref(), fs, st.id, droits::ECRIRE).map_err(namespace::error)?;
                fs.set_times_id(
                    st.id,
                    (q[2] & 1 != 0).then_some(stamp),
                    (q[2] & 2 != 0).then_some(stamp),
                )
                .map_err(namespace::error)
            }
            w::MOVE_SELECTED
                if t.scope == w::SELECT_FROM
                    && targets.len() == 2
                    && targets[1].scope == w::SELECT_TO =>
            {
                shape(q[2] == 0)?;
                let dest = &targets[1];
                droits::deplacer(droits, fs, t.id, &t.name, dest.id, &dest.name)
                    .map_err(namespace::error)
            }
            _ => Err(rt::DENIED),
        }
    } else if op == w::STAT
        && let Some(t) = target
        && !t.name.is_empty()
    {
        shape(q[2..8] == [0; 6] && q[24..] == [0; 104])?;
        let fs = s.fs.as_ref().ok_or(rt::CLOSED)?;
        let d = s.droits.as_ref();
        let st = droits::chercher(d, fs, t.id, &t.name).map_err(namespace::error)?;
        namespace::stat_reply(a, st, fs, d, false)
    } else {
        let h = c.handle(key)?;
        match op {
            w::READ | w::SYNC | w::WRITE | w::CLOSE | w::DIR_CLOSE | w::READDIR | w::STAT => {}
            w::ACCESS if w::length(q) == 0 => {
                shape(q[2..8] == [0; 6] && q[24..] == [0; 104])?;
                let fs = s.fs.as_ref().ok_or(rt::CLOSED)?;
                let st = fs.stat_id(h.id).map_err(namespace::error)?;
                return namespace::access_reply(a, s.droits.as_ref(), &st, fs);
            }
            w::LOOKUP_AT | w::ACCESS | w::DIR_OPEN | w::OPEN_AT | w::MKDIR_AT => {
                if h.kind != Kind::Directory {
                    return Err(w::NOT_DIR);
                }
                if target.is_some_and(|t| t.scope == w::SELECT_LIST) {
                    if !matches!(op, w::LOOKUP_AT | w::ACCESS) {
                        return Err(rt::DENIED);
                    }
                    let n = w::length(q);
                    shape(n <= w::FRAGMENT)?;
                    let name = c.take_path(0, &q[w::PAYLOAD..w::PAYLOAD + n])?;
                    shape(!name.is_empty() && name != "." && !name.contains('/'))?;
                    let fs = s.fs.as_ref().ok_or(rt::CLOSED)?;
                    let d = s.droits.as_ref();
                    let st = droits::chercher(d, fs, c.handle(key)?.id, &name).map_err(namespace::error)?;
                    if op == w::ACCESS {
                        return namespace::access_reply(a, d, &st, fs);
                    }
                    return namespace::stat_reply(a, st, fs, d, false);
                }
                // N'autoriser les créations que dans le nouvel arbre destination.
                if op == w::OPEN_AT && q[2] & w::WRITABLE != 0 {
                    if q[2] != w::WRITABLE | w::CREATE {
                        return Err(rt::DENIED);
                    }
                }
            }
            _ => return Err(rt::DENIED),
        }
        s.dispatch(c, Some(owner), q, a)?;
        // La copie d'un arbre n'emporte pas une donnée surprotégée qu'il contiendrait : elle
        // doit être copiée pour elle-même, et le rester.
        if let (w::OPEN_AT | w::DIR_OPEN, Some(d)) = (op, s.droits.as_ref())
            && let Some(arbre) = targets.iter().find(|t| t.scope == w::SELECT_COPY_TREE)
        {
            let (cle, fs) = (w::word(a, 16), s.fs.as_ref().ok_or(rt::CLOSED)?);
            let garde = d.garde(fs, c.handle(cle)?.id).map_err(error)?;
            let lu = op == w::DIR_OPEN || q[2] & w::WRITABLE == 0;
            if lu && !garde.meme_racine(&d.garde(fs, arbre.id).map_err(error)?) {
                c.handles.retain(|h| h.key != cle);
                return Err(w::MIXED);
            }
        }
        Ok(())
    }
}

/// Le service traite une seule requête et ne quitte jamais le groupe exclusif.
fn copy_range(s: &mut Session, c: &Client, q: &Frame, a: &mut Frame) -> rt::Result<()> {
    let dest = c.handle(w::word(q, 16))?;
    let src = c.handle(c.copy_source.ok_or(rt::DENIED)?)?;
    if dest.rights & w::WRITABLE == 0
        || src.rights & w::READABLE == 0
        || c.copy.as_ref().is_none_or(|k| k.id != dest.id)
        || src.id == dest.id
    {
        return Err(rt::DENIED);
    }
    shape(
        matches!(q[2], 0 | w::TEXT_RANGE) && q[4..8] == [0; 4] && q[56..].iter().all(|x| *x == 0),
    )?;
    if s.pending.is_some() {
        return Err(w::BUSY);
    }
    let source_at = w::word(q, 24);
    let dst_at = w::word(q, 32);
    let expected = w::word(q, 40);
    let len = usize::try_from(w::word(q, 48)).map_err(|_| rt::BAD_ARGUMENT)?;
    shape((1..=w::MAX_WRITE).contains(&len))?;
    let fs = s.fs.as_mut().ok_or(rt::CLOSED)?;
    let d = s.droits.as_ref();
    let taille = |fs: &Engine<&IpcDevice>, id| fs.stat_id(id).and_then(|st| droits::mesurer(d, false, fs, st)).map_err(error);
    let st = taille(fs, src.id)?;
    if st.revision != expected {
        return Err(rt::REVOKED);
    }
    droits::exiger(d, fs, src.id, droits::LIRE).map_err(error)?;
    droits::exiger(d, fs, dest.id, droits::ECRIRE).map_err(error)?;
    let end = source_at.checked_add(len as u64).ok_or(rt::BAD_ARGUMENT)?;
    shape(
        end <= st.size
            && dst_at
                .checked_add(len as u64)
                .is_some_and(|n| n <= i64::MAX as u64),
    )?;
    if taille(fs, dest.id)?.size != dst_at {
        return Err(rt::REVOKED);
    }
    if fs.atime_policy().is_some() {
        s.clock.sample()?;
    }
    let cles = [src.id, dest.id].map(|id| droits::cle(d, false, fs, id));
    let [lecture, ecriture] = cles;
    let (lecture, ecriture) = (lecture.map_err(error)?, ecriture.map_err(error)?);
    let bytes = coffre::lire(fs, lecture.as_ref(), src.id, source_at, len, true).map_err(error)?;
    shape(bytes.len() == len)?;
    let next = fs.stat_id(src.id).map_err(error)?.revision;
    let used = if q[2] == w::TEXT_RANGE {
        text_length(&bytes, end == st.size).ok_or(rt::BAD_ARGUMENT)?
    } else {
        len
    };
    if fs.atime_policy().is_some() {
        s.clock.sample()?;
    }
    s.dev.start_probe();
    coffre::ecrire(fs, ecriture.as_ref(), scellement::alea, dest.id, dst_at, &bytes[..used]).map_err(error)?;
    w::set(a, 24, used as u64);
    w::set(a, 32, next);
    Ok(())
}

/// Une fin UTF-8 ou CRLF incomplète est relue au prochain lot.
fn text_length(data: &[u8], last: bool) -> Option<usize> {
    let text = match core::str::from_utf8(data) {
        Ok(s) => s,
        Err(e) if !last && e.error_len().is_none() => {
            core::str::from_utf8(&data[..e.valid_up_to()]).ok()?
        }
        _ => return None,
    };
    let s = if last {
        text
    } else {
        text.strip_suffix('\r').unwrap_or(text)
    };
    if s.is_empty()
        || s.match_indices('\r')
            .any(|(i, _)| !s[i..].starts_with("\r\n"))
        || s.chars()
            .any(|c| c.is_control() && !matches!(c, '\n' | '\r' | '\t'))
    {
        None
    } else {
        Some(s.len())
    }
}

/// Après révocation, retirer exclusivement la candidate identifiée à la création.
/// Le service est le seul écrivain. La pile de parcours est bornée par la
/// profondeur persistante de P9 et chaque retrait reste transactionnel.
pub(super) fn discard(
    mut d: Option<&mut droits::Droits>,
    fs: &mut Engine<&IpcDevice>,
    parent: u64,
    name: &str,
    id: u64,
) -> novafs::Result<()> {
    let st = fs.lookup_at(parent, name)?;
    if st.id != id {
        return Err(Error::Corrupt("identité de la copie de travail"));
    }
    let mut stack = alloc::vec![(parent, String::from(name), st)];
    while let Some((parent, name, st)) = stack.last() {
        if st.kind == Kind::Directory
            && let Some(next) = fs.inspect_dir(st.id, None, 1)?.pop()
        {
            let child = fs.lookup_at(st.id, &next)?;
            stack.push((st.id, next, child));
        } else {
            fs.unlink_at(*parent, name, st.kind)?;
            droits::oublier(d.as_deref_mut(), st.id);
            stack.pop();
        }
    }
    Ok(())
}
