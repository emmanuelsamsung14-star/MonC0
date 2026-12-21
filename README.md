# MonC0 - Validateur d'Archive C0 & Intégration Continue (v4)

Ce dépôt contient le moteur de validation d'archive **C0 (version 4)**, son schéma de validation JSON Schema v2.1, la suite de tests automatisée sous Pytest ainsi que la configuration du workflow d'Intégration Continue (**GitHub Actions**).

---

## 📋 Table des matières
- [Présentation](#-présentation)
- [Structure du projet](#-structure-du-projet)
- [Prérequis](#-prérequis)
- [Installation locale](#-installation-locale)
- [Utilisation](#-utilisation)
  - [1. Exécution de la validation d'une archive](#1-exécution-de-la-validation-dune-archive)
  - [2. Exécution de la suite de tests](#2-exécution-de-la-suite-de-tests)
- [Intégration Continue (CI/CD)](#-intégration-continue-cicd)
- [Auteur](#-auteur)

---

## 📌 Présentation

Le projet **MonC0** permet de valider de manière rigoureuse la conformité des archives et rapports **C0**. La version 4 introduit un contrôle strict de structure (couches d'anomalies, types, règles métier) adossé au schéma JSON Schema v2.1.

---

## 📁 Structure du projet



---

## ⚙️ Prérequis

- **Python 3.12** ou supérieur
- **Git** / **Git Bash**
- Dépendances Python : usage: jsonschema [-h] [-i INSTANCES] [-F ERROR_FORMAT] [-o {plain,pretty}]
                  [-V VALIDATOR] [--base-uri BASE_URI] [--version]
                  schema

JSON Schema Validation CLI

positional arguments:
  schema                the path to a JSON Schema to validate with (i.e.
                        schema.json)

options:
  -h, --help            show this help message and exit
  -i INSTANCES, --instance INSTANCES
                        a path to a JSON instance (i.e. filename.json) to
                        validate (may be specified multiple times). If no
                        instances are provided via this option, one will be
                        expected on standard input.
  -F ERROR_FORMAT, --error-format ERROR_FORMAT
                        the format to use for each validation error message,
                        specified in a form suitable for str.format. This
                        string will be passed one formatted object named
                        'error' for each ValidationError. Only provide this
                        option when using --output=plain, which is the
                        default. If this argument is unprovided and
                        --output=plain is used, a simple default
                        representation will be used.
  -o {plain,pretty}, --output {plain,pretty}
                        an output format to use. 'plain' (default) will
                        produce minimal text with one line for each error,
                        while 'pretty' will produce more detailed human-
                        readable output on multiple lines.
  -V VALIDATOR, --validator VALIDATOR
                        the fully qualified object name of a validator to use,
                        or, for validators that are registered with
                        jsonschema, simply the name of the class.
  --base-uri BASE_URI   a base URI to assign to the provided schema, even if
                        it does not declare one (via e.g. $id). This option
                        can be used if you wish to resolve relative references
                        to a particular URI (or local path)
  --version             show program's version number and exit, 

---

## 💻 Installation locale

1. **Cloner le dépôt** :
   ```bash
   git clone https://github.com/emmanuelsamsung14-star/MonC0.git
   cd MonC0
   ```

2. **Installer les dépendances** :
   ```bash
   pip install jsonschema pytest
   ```

---

## 🚀 Utilisation

### 1. Exécution de la validation d'une archive

Pour valider un fichier d'archive (ex. ) avec le moteur v4 :

```bash
python3 -c "
import sys
from c0_validator_v4 import load_report_strict, load_schema_v2_1, validate_c0_report

report_data = load_report_strict('rapport_c0.json')
schema_data = load_schema_v2_1()
result = validate_c0_report(report_data, schema_data)

print('=== RESULTAT DE VALIDATION C0 v4 ===')
print(f'Statut global: {"PASS" if result.is_valid else "FAIL"}')
print(f'Nombre d'anomalies: {len(result.all_issues)}')

if not result.is_valid:
    for issue in result.all_issues:
        print(f'  [{issue.code}] ({issue.layer}) {issue.path}: {issue.message}')
    sys.exit(1)
"
```

### 2. Exécution de la suite de tests

Pour vérifier le bon fonctionnement du validateur et couvrir les cas nominaux et d'erreur :

```bash
pytest -v test_c0_archive_validator_v4.py
```

---

## 🔄 Intégration Continue (CI/CD)

Le workflow  s'exécute automatiquement sur GitHub Actions à chaque `push` ou `pull_request` sur les branches `main` ou `master`.

**Le pipeline réalise automatiquement :**
1. L'installation de l'environnement Python 3.12 et des dépendances (`jsonschema`, `pytest`).
2. La validation stricte de l'archive exemple `rapport_c0.json`.
3. L'exécution complète de la suite de tests unitaires et d'intégration `test_c0_archive_validator_v4.py`.

---

## ✍️ Auteur

- **Emmanuel Caillebotte** (`emmanuelsamsung14-star`)
