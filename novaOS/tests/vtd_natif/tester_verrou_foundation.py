# SPDX-License-Identifier: MIT
"""Régressions de la chaîne de démarrage sur données fictives, sans VM ni firmware."""
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import foundation_q35 as f


class AvantOuverture(Exception):
    pass


class Verrou(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        with patch.object(f, "ADAPT", Path(cls.tmp.name)/"adapt"), patch.object(f, "espace"):
            cls.banc = f.charger(True)

    def test_parent_sans_fichier(self):
        # La copie n'existe même pas. Simuler seulement le retour de deux enfants.
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ):
            root = Path(tmp).resolve()
            modes = ("msix", "delai")
            def enfant(argv, **kwargs):
                mode = argv[-1]
                (root/mode).mkdir()
                d = dict(ovmf=dict(apres=dict(fichier="journal-"+mode)))
                (root/mode/"controle.json").write_text(json.dumps(d))

            with patch.multiple(f, R=root, BANQUE=root/"inactif/admission.fd", CAS=modes,
                                relire=lambda p: {}), patch.object(f.subprocess, "run", enfant), redirect_stdout(io.StringIO()):
                f.enchainer(self.banc, dict.fromkeys(modes, "image"))
            accords = {f.lire(p)["entrees"]["essai"]: f.lire(p)["entrees"]["fichier"]
                       for p in (root/"accords").glob("*.json")}
            self.assertEqual(accords, {str(root/"msix"): self.banc.OFF,
                                       str(root/"delai"): "journal-msix"})

    def verifier_enfant(self, contenu, erreur):
        from mmio import accord
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ):
            root = Path(tmp).resolve()
            run = root/"msix"
            run.mkdir()
            image = run/"demarrage.img"
            image.write_bytes(b"fixture")
            ident = dict(image=f.empreinte(image.read_bytes()), profil="msix")
            (run/"entrees.json").write_text(json.dumps(ident))
            banque = root/"inactif/admission.fd"
            banque.parent.mkdir()
            banque.write_bytes(contenu)
            fw = root/"code.fictif"
            fw.write_bytes(b"fixture")
            accord(root, "initialisation-ovmf-a8", fichier=f.empreinte(b"intact"),
                   firmware=ident["image"], image=ident["image"], essai=str(run))
            marque = root/".qualification-utilitaires-exclusive.lock/owner.json"
            lectures = []
            ouvrir = Path.open
            def surveiller(p, *args, **kwargs):
                if p == banque:
                    self.assertEqual(f.lire(marque)["pid"], os.getpid())
                    lectures.append(p)
                return ouvrir(p, *args, **kwargs)

            def variables(brut):
                return {(n, b"guid"): (b"meta", b"autre" if n == "PK" and brut == b"PK" else b"base")
                        for n in ("PK", "KEK", "db", "dbx", "SecureBootEnable", "CustomMode")}

            os.environ.pop("NOVA_CONFINER_BANC", None)
            # Vrais verrou local de fixture, comparaison de bases et accord à usage unique.
            # Intercepter l'ouverture inscriptible même pour le témoin positif.
            with patch.multiple(self.banc, PARTAGE=root, FW=fw, FW_SHA=ident["image"],
                                original_inactif=lambda: {"inactif": b"intact"}, records=variables,
                                verifier_journal=lambda *_: {}), patch.object(Path, "open", surveiller), \
                    patch.object(self.banc, "utilisation", side_effect=AvantOuverture) as ouverture:
                with self.assertRaises(erreur) as refus:
                    self.banc.executer(root, run, "msix")
                self.assertEqual(ouverture.called, erreur is AvantOuverture)
            self.assertEqual(lectures, [banque])
            self.assertFalse(marque.exists())
            if erreur is FileNotFoundError:
                # L'accord calculé avec le SHA altéré n'est pas celui du journal.
                attendu, = (root/"accords").glob("*.json")
                demande = f.lire(attendu)
                del demande["expire_unix"]
                demande["entrees"]["fichier"] = f.empreinte(contenu)
                identifiant = f.empreinte(json.dumps(demande, sort_keys=True, separators=(",", ":")).encode())
                self.assertEqual(Path(refus.exception.filename), attendu.with_name(identifiant+".json"))
            elif erreur is ValueError:
                self.assertIn("Politique UEFI modifiée pour PK", str(refus.exception))

    def test_sha_different(self):
        self.verifier_enfant(b"autres octets", FileNotFoundError)

    def test_base_differente(self):
        self.verifier_enfant(b"PK", ValueError)

    def test_temoin_avant_ouverture(self):
        self.verifier_enfant(b"intact", AvantOuverture)


if __name__ == "__main__":
    unittest.main()
