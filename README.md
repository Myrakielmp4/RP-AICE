# RP-AICE

Suite de spécialistes conversationnels autonomes pour la création, la révision, la correction, la notation, l'optimisation et la conversion de contenus de roleplay destinés aux plateformes existantes. Lire impérativement [AGENTS.md](AGENTS.md) avant toute intervention de développement. Le contrat commun actuel est [V 0.34.0](docs/RP-AICE_COMMON_CONTRACT%20V%200.34.0.2026.12.01.md).

## Utilisation

Charger le ZIP du spécialiste correspondant à la plateforme dans une conversation ou un projet LLM capable de lire ses ressources. Fournir le contenu ou la demande créative. Suivre AGENT.md et les références natives pertinentes. Bridge gère les conversions interplateformes. Aucune application, API, installation, service payant ou annexe de développement n'est nécessaire.

## Dépôt

- `kits/` : 36 spécialistes et Bridge, autonomes.
- `docs/` : contrat commun, référentiel de plateformes et historique de validation.
- `ci/` et `qa/` : contrôles internes du développeur portant directement sur les kits et leur capacité à livrer des ressources natives. Pas des produits à distribuer ni des dépendances de création.
- `archives/kits/` et `candidates/` : références de versions et candidats de spécialistes nécessaires à leur validation, distincts des kits actifs.

[Distribution Google Drive](https://drive.google.com/drive/folders/1V6ywv5PhoRuEfgMZLHxDxfWAzz-1ae9y) · [Contrôles de développement](ci/README.md).

Les tests locaux ou simulés ne prouvent pas le comportement d'un LLM réel, une exécution native, une importation ou l'éligibilité gratuite. Toute affirmation de qualité doit reposer sur le livrable réel et les preuves correspondantes.
