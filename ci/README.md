# RP-AICE — Contrôles de développement des spécialistes

Ces outils internes valident les kits et les ressources natives. Ils ne constituent pas une application pour les créateurs. Lire [le périmètre obligatoire](../AGENTS.md) avant toute modification. Aucun nouvel outil de QA autonome ne doit remplacer la correction d'un spécialiste.

Depuis la racine du dépôt, avec Python 3.10+ :

```sh
python -m unittest discover -s ci -v
python ci/run_kits.py --integrity-only
python ci/run_kits.py --only JAICE --only SPAICE
python ci/run_ci.py
```

`KIT_PINS.json` fixe les 37 Git blob SHA-256 actifs. Le contrôleur vérifie l'inventaire exact, les empreintes des archives et les manifestes internes, rejette les chemins ZIP dangereux et exécute les tests existants dans des répertoires temporaires. `run_ci.py` rejoue le cas de production historique de quatre spécialistes avec ses archives source exactes (résolution dans `kits/` puis `archives/kits/` uniquement en l'absence du fichier actif). Il n'exécute plus d'application auxiliaire.

`compare_versions.py` vérifie la conservation des fichiers entre deux versions exactes. Fournir les SHA-256 bruts des ZIP, pas les identifiants Git :

```sh
python ci/compare_versions.py BASELINE.zip CANDIDATE.zip --baseline-sha256 SHA256_BASELINE --candidate-sha256 SHA256_CANDIDATE
```

Les modifications, suppressions et ajouts doivent être explicitement revus. Une revue JSON optionnelle contient `baseline_sha256`, `candidate_sha256`, et `changes` (lignes avec `path`, `before_sha256`, `after_sha256`, `reason` non vide). Passer `--review review.json` uniquement après examen réel des différences. Les manifestes sont vérifiés séparément. Sortie 0 : comparaison conforme à la revue déclarée ; 1 : modification non revue ; 2 : entrée invalide ou erreur d'intégrité. La comparaison ne prouve pas une équivalence sémantique ou native.

Les workflows GitHub Actions restent manuels. Les tests de contrôleurs (48) et les 96 vérifications du cas de production historique ont réussi localement après retrait de l'infrastructure hors périmètre. Aucun lancement hébergé, importation réelle, exécution native ou appel LLM réel n'est attesté. Les 37 kits actifs sont inchangés.
