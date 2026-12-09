# SPDX-License-Identifier: MIT
"""Régressions sur deux processus réels du modèle et leurs observations."""
import io
import json
from zipfile import ZipFile
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import echange_nv25 as banc
from premier_echange import lire_paire

EXE = None


class Archives(unittest.TestCase):
    def test_deux_captures_q35_ne_prouvent_pas_le_meme_retrait(self):
        # Objets du rapport abd6ed06. Aucun démarrage et aucune conversion en NV25.
        archive = Path("novaOS/docs/validation/v025-courtier-ethernet/ethernet.zip")
        self.assertEqual(banc.empreinte(archive.read_bytes()),
                         "f881aeabb023104f2178a330a944ad0cfa91ea17d2df8452e869bdfa34244fd4")
        with ZipFile(archive) as z:
            for nom in ("msix", "piloteperdu"):
                brut = z.read(nom + "/ethernet.pcap")
                preuve = banc.lire_json(z.read(nom + "/controle.json"))["ovmf"]
                (tx, rx), _, _ = lire_paire(io.BytesIO(brut))
                self.assertEqual([tx.hex(), rx.hex()], preuve["pair"])
                self.assertEqual(tx[12:18], b"\x88\xb5NVT1")
                self.assertEqual(rx, tx[6:12] + tx[:6] + b"\x88\xb5NVR1" + tx[18:])
                self.assertNotEqual(tx[18:34], bytes(16))
                self.assertEqual(tx[34:], bytes(26))
                with self.assertRaises(ValueError):
                    banc.verifier(io.BytesIO(brut), tx[6:12], tx[:6], tx[18:34],
                                  banc.empreinte(tx), banc.empreinte(rx))
                journal = "\n".join(preuve["noyau"])
                if nom == "msix":
                    self.assertIn("DD TX/RX=1/1 octets=60/60", journal)
                    self.assertIn("resultat=Ok(0) retrait=true", journal)
                else:
                    self.assertIn("quarantaine masque=true IEC=true restitution=0", journal)
                    self.assertIn('resultat=Err("faute Ring 3") retrait=false', journal)


class Echange(unittest.TestCase):
    def setUp(self):
        if EXE is None:
            self.skipTest("lancer nv25/qualifier.sh avec le témoin compilé")
        # Garder les deux contre-exemples de transport avec les preuves du lot.
        if self._testMethodName in ("test_perte_du_retour_malgre_deux_trames_capturees",
                                     "test_aucun_bilan_sur_reponse_alteree"):
            self.d = EXE.parent / self._testMethodName
        else:
            tmp = tempfile.TemporaryDirectory()
            self.addCleanup(tmp.cleanup)
            self.d = Path(tmp.name) / "essai"

    def lancer(self):
        banc.executer(EXE, "tgp", "alx", self.d)

    def test_deux_processus_et_oracle_v1(self):
        self.lancer()
        preuve = banc.relire(self.d)
        self.assertTrue(preuve["compteurs_corrobores"])
        self.assertFalse(preuve["confinement_physique_demontre"])
        bilan = json.loads((self.d / "bilan-v1.json").read_bytes())
        cli = Path(banc.__file__).with_name("premier_echange.py")
        args = [sys.executable, "-B", cli, self.d / "pont.pcap", banc.STATION.hex(),
                banc.PAIR.hex(), bilan["defi"], bilan["station"]["tx"], bilan["station"]["rx"]]
        self.assertFalse(json.loads(subprocess.check_output(args))["compteurs_corrobores"])
        args.extend(["--bilan", self.d / "bilan-v1.json"])
        self.assertTrue(json.loads(subprocess.check_output(args))["compteurs_corrobores"])
        p = self.d / "bilan-v1.json"
        p.write_text(p.read_text().replace('"pertes": 0', '"pertes": 1, "pertes": 0', 1))
        refus = subprocess.run(args, capture_output=True, text=True)
        self.assertNotEqual(refus.returncode, 0)
        self.assertIn("clé répétée", refus.stderr)
        self.assertEqual(refus.stdout, "")
        with self.assertRaises(FileExistsError):
            self.lancer()

    def test_chaque_source_est_necessaire(self):
        self.lancer()
        for role, etape, cle, mauvais in (
            ("station", 0, "profil", "alx"),
            ("station", 2, "dd", "00" * 16),
            ("station", 1, "fil", "00" * 60),
            ("station", 2, "credit", True),
            ("station", 3, "rx", "00" * 60),
            ("pair", 1, "retour", "00" * 16),
            ("pair", 1, "irq_rx", 0),
            ("pair", 3, "consommations_modele", 0),
            ("pair", 4, "quarantaine", 258),
            ("station", 5, "sondes_refusees", False),
        ):
            with self.subTest(role=role, cle=cle):
                p = self.d / (role + ".jsonl")
                brut = p.read_bytes()
                lignes = list(map(json.loads, brut.splitlines()))
                lignes[etape][cle] = mauvais
                p.write_text("\n".join(map(json.dumps, lignes)))
                with self.assertRaises(ValueError):
                    banc.rapprocher(self.d)
                p.write_bytes(brut)

    def test_perte_drainage_et_silence_reverifies(self):
        self.lancer()
        for role in banc.ROLES:
            p = self.d / (role + ".jsonl")
            brut = p.read_bytes()
            for i, champ in enumerate(("bail", "pertes", "erreurs", "rx", "tx", "pertes")):
                with self.subTest(role=role, etape=i):
                    lignes = list(map(json.loads, brut.splitlines()))
                    lignes[i]["compteurs"][champ] += 1
                    p.write_text("\n".join(map(json.dumps, lignes)))
                    with self.assertRaises(ValueError):
                        banc.rapprocher(self.d)
            p.write_bytes(brut + brut.splitlines()[-1])
            with self.assertRaises(ValueError):
                banc.rapprocher(self.d)
            p.write_bytes(brut)
        p = self.d / "pont.pcap"
        brut = p.read_bytes()
        for faux in (brut[:-1], brut + brut[-76:], brut[:-1] + bytes([brut[-1] ^ 1])):
            p.write_bytes(faux)
            with self.assertRaises(ValueError):
                banc.rapprocher(self.d)

    def test_aucun_bilan_sur_reponse_alteree(self):
        def alterer(demande):
            retour = originale(demande)
            return retour[:-1] + bytes([retour[-1] ^ 1])
        originale = banc.repondre
        with patch.object(banc, "repondre", alterer), self.assertRaisesRegex(ValueError, "réponse"):
            self.lancer()
        self.assertFalse((self.d / "bilan-v1.json").exists())
        self.assertFalse((self.d / "modele.json").exists())

    def test_perte_du_retour_malgre_deux_trames_capturees(self):
        originale = banc.livrer
        def perdre_retour(destination, fil):
            if fil[34] == 2:
                return None
            return originale(destination, fil)

        with patch.object(banc, "livrer", perdre_retour), self.assertRaisesRegex(ValueError, "perte"):
            self.lancer()
        self.assertEqual(json.loads((self.d / "pont.json").read_bytes()),
                         dict(sorties=2, captures=2, livraisons=1, pertes=1))
        self.assertFalse((self.d / "bilan-v1.json").exists())
        self.assertFalse((self.d / "modele.json").exists())
        station = json.loads((self.d / "station.jsonl").read_bytes().splitlines()[-1])
        self.assertFalse(station["bme"])
        self.assertGreater(station["quarantaine"], 0)
        self.assertEqual(station["compteurs"]["rx"], 0)
        pair = json.loads((self.d / "pair.jsonl").read_bytes().splitlines()[-1])
        self.assertEqual(pair["compteurs"]["tx"], 0)  # réponse capturée sans crédit rendu
        self.assertGreater(pair["quarantaine"], 0)
        self.assertFalse(pair["bme"])
        with self.assertRaises(ValueError):
            banc.rapprocher(self.d)

    def test_pair_ne_repond_pas_a_un_artefact(self):
        trame = banc.trame(banc.PAIR, banc.STATION, bytes(range(16)), 1)
        for i in range(len(trame)):
            faux = bytearray(trame)
            faux[i] ^= 1
            with self.subTest(octet=i), self.assertRaises(ValueError):
                banc.repondre(bytes(faux))
        with self.assertRaises(ValueError):
            banc.repondre(banc.trame(banc.PAIR, banc.STATION, bytes(16), 1))

    def test_rejet_port_observe_et_terminal(self):
        inverse = banc.trame(banc.STATION, banc.PAIR, bytes(range(16)), 2)
        r = subprocess.run([EXE, "tgp", "pair", "01"*16, "4"],
                           input="rx " + inverse.hex() + "\n", text=True, capture_output=True)
        self.assertNotEqual(r.returncode, 0)
        refus = json.loads(r.stdout.splitlines()[-1])
        self.assertEqual(refus["refus"], "rejet RX")
        self.assertEqual(refus["compteurs"]["rx"], 0)
        self.assertEqual(refus["compteurs"]["pertes"], 1)

    def test_relecture_ne_se_fie_pas_au_bilan(self):
        self.lancer()
        p = self.d / "bilan-v1.json"
        bilan = json.loads(p.read_bytes())
        bilan["pair"]["ferme"]["tx"] += 1
        p.write_text(json.dumps(bilan))
        with self.assertRaisesRegex(ValueError, "bilan publié"):
            banc.relire(self.d)


if __name__ == "__main__":
    EXE = Path(sys.argv.pop(1)).resolve(strict=True)
    unittest.main()
