// SPDX-License-Identifier: MIT
// Uniquement l'appelant manuel du laboratoire. Aucun état d'une invocation
// précédente. Simple Text Input fournit des événements, pas les relâchements.
#if !defined(NOVA_MANUEL) || NOVA_MANUEL != 1
#error Selection manuelle invalide
#endif

struct format {
    SIMPLE_TEXT_OUTPUT_INTERFACE *sortie;
    INT32 mode;
    UINTN colonnes, lignes;
};

static int mesurer(EFI_SYSTEM_TABLE *st, struct format *f) {
    SIMPLE_TEXT_OUTPUT_INTERFACE *s = st->ConOut;
    if (!s || !s->Mode || !s->QueryMode || s->Mode->Mode < 0 ||
        s->Mode->Mode >= s->Mode->MaxMode) return 0;
    *f = (struct format){s,s->Mode->Mode,0,0};
    return !s->QueryMode(s,(UINTN)f->mode,&f->colonnes,&f->lignes) &&
        s->Mode && f->mode == s->Mode->Mode && f->colonnes && f->lignes;
}

static int stable(EFI_SYSTEM_TABLE *st, const struct format *f) {
    struct format g;
    return mesurer(st,&g) && g.sortie == f->sortie && g.mode == f->mode &&
        g.colonnes == f->colonnes && g.lignes == f->lignes;
}

static int origine(SIMPLE_TEXT_OUTPUT_INTERFACE *s) {
    return s->Mode && !s->Mode->CursorRow && !s->Mode->CursorColumn;
}

static int refuser(EFI_SYSTEM_TABLE *st, CHAR16 *message) {
    (void)annoncer(st,message);
    return 0;
}

// Lecture sans attente. Une touche, même correcte, en dehors de son
// invitation annule tout. Un code de balayage ne vaut jamais un caractère.
static int saisir(EFI_SYSTEM_TABLE *st, SIMPLE_INPUT_INTERFACE *entree, CHAR16 lettre) {
    for (unsigned i = 0; i < (lettre ? 480u : 40u); ++i) {
        if (st->ConIn != entree || !entree->ReadKeyStroke)
            return refuser(st,u"REFUS / entree perdue\r\n");
        EFI_INPUT_KEY k = {0,0};
        EFI_STATUS r = entree->ReadKeyStroke(entree,&k);
        if (!r) {
            if (k.ScanCode == SCAN_ESC && !k.UnicodeChar)
                return refuser(st,u"Annulation / aucun diagnostic\r\n");
            if (lettre && i && !k.ScanCode &&
                (k.UnicodeChar == lettre || k.UnicodeChar == lettre - 'a' + 'A')) return 1;
            return refuser(st,u"REFUS / touche inattendue ou repetee\r\n");
        }
        if (r != EFI_NOT_READY || st->BootServices->Stall(25000))
            return refuser(st,u"REFUS / saisie indisponible\r\n");
    }
    return !lettre || refuser(st,u"Expiration / aucun diagnostic\r\n");
}

static int inviter(EFI_SYSTEM_TABLE *st, struct format *f, SIMPLE_INPUT_INTERFACE *entree) {
    if (!mesurer(st,f) || f->sortie->ClearScreen(f->sortie) || !origine(f->sortie)) return 0;
    if (f->colonnes < 80 || f->lignes < 25) {
        if (f->colonnes > 20) annoncer(st,u"REFUS / 80x25 requis");
        else if (f->colonnes > 5) annoncer(st,u"REFUS");
        // Jamais de retour à la ligne sur une console trop petite.
        (void)st->BootServices->Stall(3000000);
        return 0;
    }
    if (!entree || !entree->ReadKeyStroke) return refuser(st,u"REFUS / sans entree EFI\r\n");
#ifdef NOVA_PE_UNIQUE
    if (annoncer(st,u"NovaOS / LAB 6 / DYNABOOK / confirmation manuelle\r\n"
#else
    if (annoncer(st,u"NovaOS / LAB 5 / DYNABOOK / confirmation manuelle\r\n"
#endif
                    u"Relacher les touches. Attendre les invitations. Echap annule.\r\n") ||
        !saisir(st,entree,0)) return 0;
    if (annoncer(st,u"1/2 Appuyer sur D puis relacher (12 s).\r\n") ||
        !saisir(st,entree,'d') || !saisir(st,entree,0)) return 0;
    if (annoncer(st,u"2/2 Appuyer sur V puis relacher pour un diagnostic (12 s).\r\n") ||
        !saisir(st,entree,'v') || !saisir(st,entree,0)) return 0;
    return stable(st,f);
}

// Une touche supplémentaire ou une substitution bloque la suite.
static int pret(EFI_SYSTEM_TABLE *st, const struct format *f, SIMPLE_INPUT_INTERFACE *entree) {
    EFI_INPUT_KEY k = {0,0};
    return stable(st,f) && !f->sortie->ClearScreen(f->sortie) && origine(f->sortie) &&
        st->ConIn == entree && entree->ReadKeyStroke &&
        entree->ReadKeyStroke(entree,&k) == EFI_NOT_READY;
}

static void photo(EFI_SYSTEM_TABLE *st, const struct format *f) {
    if (!stable(st,f)) return;
    SIMPLE_TEXT_OUTPUT_MODE *m = f->sortie->Mode;
    if (m->CursorColumn || m->CursorRow <= 0 || m->CursorRow > 23) return;
#ifdef NOVA_PE_UNIQUE
    if (annoncer(st,u"Photo 15 s puis retour au firmware / EFI_ABORTED.")) return;
#else
    if (annoncer(st,u"Retour au parent / EFI_ABORTED / Photo 15 s puis retour au firmware.")) return;
#endif
    // Le curseur reste sur la ligne du message pendant le délai.
    if (!st->BootServices->Stall(15000000) && stable(st,f) &&
        f->sortie->Mode->CursorRow >= 0 && f->sortie->Mode->CursorRow <= 23)
        (void)annoncer(st,u"\r\nFin photo.");
}
