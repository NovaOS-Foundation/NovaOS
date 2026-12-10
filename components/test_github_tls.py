# SPDX-License-Identifier: MIT
"""Tests locaux, configuration fictive et serveur TLS éphémère sur boucle locale."""
import contextlib
import io
import os
from pathlib import Path
import shutil
import socket
import ssl
import subprocess as sp
import tempfile
import threading
import unittest
from unittest.mock import patch

import github_tls as g

REPO = "NovaOS-Foundation/NovaOS"
URL = "https://github.com/" + REPO + ".git"


class Garde(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.r = Path(tmp.name)
        env = dict(PATH=os.environ["PATH"], HOME=str(self.r), XDG_CONFIG_HOME=str(self.r),
                   GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=str(self.r/"config"),
                   GIT_CEILING_DIRECTORIES=str(self.r.parent), LC_ALL="C", NO_PROXY="*",
                   TMPDIR=str(self.r))
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(self.r)
        p = patch.dict(os.environ, env, clear=True)
        p.start()
        self.addCleanup(p.stop)
        sp.run(["git", "init", "-q"], check=True)

    def config(self, key, value):
        sp.run(["git", "config", "--local", key, value], check=True)

    def test_presence_avant_git(self):
        for valeur in ("", "false", "0", "no", "true", "1"):
            with self.subTest(valeur=valeur), patch.dict(os.environ, GIT_SSL_NO_VERIFY=valeur), \
                    patch.object(g.subprocess, "run") as git:
                with self.assertRaises(g.Refus):
                    g.preparer(REPO)
                git.assert_not_called()

    def test_incident_sur_commande_reelle(self):
        # Reproduire le lancement demandé, en interdisant le moindre processus.
        with patch.dict(os.environ, GIT_SSL_NO_VERIFY="false"), \
                patch.object(g.sys, "argv", ["github_tls.py", REPO, "--heads"]), \
                patch.object(g.subprocess, "run") as git, \
                contextlib.redirect_stderr(io.StringIO()) as erreur, \
                self.assertRaises(SystemExit) as sortie:
            g.main()
        self.assertEqual(sortie.exception.code, 1)
        self.assertIn("GIT_SSL_NO_VERIFY", erreur.getvalue())
        git.assert_not_called()

    def test_mode_local_ne_contacte_personne(self):
        appels = []
        executer = sp.run

        def local(cmd, **kw):
            self.assertTrue(cmd[0] == "git" and
                            (cmd[1:3] == ["ls-remote", "--get-url"] or "config" in cmd))
            appels.append(cmd)
            return executer(cmd, **kw)

        with patch.object(g.sys, "argv", ["github_tls.py", REPO]), \
                patch.object(g.subprocess, "run", side_effect=local), \
                contextlib.redirect_stdout(io.StringIO()):
            g.main()
        self.assertTrue(appels)

    def test_portee(self):
        for x in ("autre/NovaOS", REPO+"/..", URL, REPO+"?x", "--upload-pack"):
            with self.assertRaises(g.Refus):
                g.preparer(x)

    def test_route(self):
        self.config("url.https://example.invalid/.insteadOf", "https://github.com/")
        with self.assertRaises(g.Refus):
            g.preparer(REPO)

    def test_global_et_exception(self):
        sp.run(["git", "config", "--global", "http.sslVerify", "false"], check=True)
        with self.assertRaises(g.Refus):
            g.preparer(REPO)
        self.config("http.https://github.com/.sslVerify", "true")
        g.preparer(REPO)
        self.config(f"http.{URL}.sslVerify", "0")
        with self.assertRaises(g.Refus):
            g.preparer(REPO)

    def test_commande(self):
        self.config(f"http.{URL}.followRedirects", "true")
        cmd, env = g.preparer(REPO)
        self.assertEqual(cmd[-3:], ["ls-remote", "--heads", URL])
        self.assertEqual(env["GIT_ALLOW_PROTOCOL"], "https")
        self.assertNotIn("GIT_SSL_NO_VERIFY", env)
        for champ, attendu in (("sslVerify", b"true\n"), ("followRedirects", b"false\n")):
            self.assertEqual(g.lire(cmd[:-3]+["config", "--get-urlmatch", "http."+champ, URL], env), attendu)

    def test_traces_et_interdiction(self):
        for cle in ("GIT_TRACE_CURL", "GIT_CURL_VERBOSE", "GIT_ALLOW_PROTOCOL"):
            with patch.dict(os.environ, {cle:"file"}), self.assertRaises(g.Refus):
                g.preparer(REPO)

    def test_certificat_non_approuve(self):
        # Aucun compte, assistant, DNS public ou transport externe. La clé
        # éphémère du serveur de test est détruite avec le répertoire privé.
        sp.run([shutil.which("openssl"), "req", "-x509", "-newkey", "rsa:2048",
                "-nodes", "-days", "1", "-subj", "/CN=127.0.0.1",
                "-addext", "subjectAltName=IP:127.0.0.1", "-keyout", "key", "-out", "cert"],
               check=True, stdout=sp.DEVNULL, stderr=sp.DEVNULL)
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain("cert", "key")
        observations = []
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            sock.listen(1)
            sock.settimeout(8)
            url = f"https://127.0.0.1:{sock.getsockname()[1]}/test.git"

            def serveur():
                client, _ = sock.accept()
                with client:
                    client.settimeout(6)
                    try:
                        with ctx.wrap_socket(client, server_side=True):
                            observations.append("session établie")
                    except ssl.SSLError:
                        observations.append("échec TLS")

            thread = threading.Thread(target=serveur)
            thread.start()
            try:
                resultat = sp.run(["git", *g.options(url), "ls-remote", "--heads", url],
                                  env=g.environnement(), capture_output=True, timeout=10)
            finally:
                thread.join(10)
            self.assertNotEqual(resultat.returncode, 0)
            self.assertIn(b"certificate", resultat.stderr.lower())
            self.assertEqual(observations, ["échec TLS"])


if __name__ == "__main__":
    unittest.main()
