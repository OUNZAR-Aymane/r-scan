# Renardo R-Scan App

## Présentation

**Renardo R-Scan App** est une application Python modulaire permettant de visualisé les données du capteur R-Scan. Elle se décompose en

* Aquisition bas niveau du signal issue du capteur
* Une interface graphique permettant à l'utilisateur de visualiser et manipuler les données reçus
* Un flux caméra pour comparer les données reçu à la réalité et facilité la détection
* Un module de filtrage et traitement du signal reçu

Cette organisation facilite la maintenance, l’évolution du code et la génération de documentation.

---

## Structure du projet

```text
interface/
└── interface/
    ├── app/
    │   ├── main.py
    │   └── settings.py
    ├── custom_widgets/
    │   └── VideoFrame.py
    ├── util/
    │   └── rcom.py
    └── __init__.py
```

---

## Package principal : `interface`

Le package `interface` est le point central de l’application. Il regroupe tous les sous-packages nécessaires au fonctionnement global.

### Sous-packages

| Sous-package     | Rôle                                   |
| ---------------- | -------------------------------------- |
| `app`            | Logique principale et point d’entrée   |
| `custom_widgets` | Widgets graphiques personnalisés       |
| `util`           | Fonctions utilitaires et communication |

---

## Sous-package `interface.app`

### Description

Contient les modules liés au fonctionnement général de l’application :

* le point d’entrée
* la configuration globale

### `settings.py`

Module de configuration de l’application.

Responsabilités :

* centraliser les constantes
* définir les paramètres globaux
* éviter les valeurs magiques dans le code

Exemple d’utilisation :

```python
from interface.app.settings import Settings
print(Settings.WINDOW_WIDTH)
```

---

### `main.py`

Point d’entrée principal de l’application.

Ce module :

* initialise l’environnement graphique
* instancie les composants principaux
* lance la boucle principale

⚠️ **Important**

Ce module déclenche l’exécution de l’interface graphique. Il ne doit **pas** être importé automatiquement par d’autres modules ou outils de documentation.

Exécution :

```bash
python -m interface.app.main
```

---

## Sous-package `interface.custom_widgets`

### Description

Contient les widgets graphiques personnalisés utilisés par l’application.

---

### `VideoFrame.py`

Widget graphique dédié à l’affichage et à la gestion d’un flux vidéo.

Fonctionnalités possibles :

* affichage vidéo temps réel
* gestion de flux (ex. OpenCV)
* intégration dans une interface graphique

Classe principale :

```python
class VideoFrame(QWidget):
    ...
```

---

## Sous-package `interface.util`

### Description

Regroupe les fonctions utilitaires utilisées par l’application.

---

### `rcom.py`

Module de communication série.

Responsabilités :

* ouverture de connexions série
* envoi et réception de données
* gestion des erreurs de communication

⚠️ **Dépendance externe**

Ce module nécessite le paquet `pyserial`.

---

## ▶️ Lancer l’application

Depuis le dossier parent du package :

```bash
python -m interface.app.main
```

## Licence

À définir Par l'entreprise.

---

## Auteur
    Aymane OUNZAR
    Pablo Bonato Cuellar
    Ydris Roquel
    Youri RIGAUD
    Mohamed Ali EL YAHIAOUI DRISSI
    Jules LOISANCE
    Fabrizio TEPERINO
    Aurélien SOLIVEAU
