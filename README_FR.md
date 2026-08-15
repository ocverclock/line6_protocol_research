# Line 6 Protocol Research

[English version](README.md)

Recherche et documentation indépendantes sur les protocoles de contrôle Line 6, les interfaces matérielles et la communication avec les pédaliers, avec un premier focus sur la famille FBV.

> Ce projet n'est ni affilié à Line 6 ou Yamaha, ni approuvé par eux. Les noms de produits et marques appartiennent à leurs propriétaires respectifs.

## Objectif

Les informations concernant les protocoles de contrôle Line 6 sont dispersées entre anciens projets, codes sources, forums, documents techniques et expériences matérielles.

Ce dépôt a pour objectif de rassembler ces informations tout en séparant clairement :

- les faits directement confirmés ;
- les informations recoupées par plusieurs implémentations ;
- les comportements propres à certaines générations de matériel ;
- les déductions techniques solides ;
- les informations contradictoires ;
- les questions encore ouvertes ;
- les résultats reproduits sur du matériel réel.

L'objectif à long terme est de comprendre suffisamment ces protocoles pour permettre de créer :

- des hôtes capables de communiquer avec les pédaliers Line 6 FBV d'origine ;
- de petits pédaliers personnalisés n'émulant que les fonctions réellement nécessaires à un appareil cible ;
- des outils Linux et microcontrôleurs pour capturer, décoder et analyser les communications.

## État actuel des recherches

Les implémentations publiques étudiées jusqu'à présent confirment fortement l'existence d'une famille commune de trames FBV de la forme :

```text
F0 <longueur> <commande> <données...>
```

Plusieurs commandes importantes sont présentes indépendamment dans plusieurs projets :

```text
0x04  état d'une LED
0x05  couleur RGB d'une LED FBV3
0x08  affichage court / numéro de preset
0x10  affichage texte principal
0x20  indicateur bémol / altération
0x81  événement bouton
0x82  pédale d'expression
```

Une trame bouton typique est :

```text
F0 03 81 <id_physique> <état>
```

avec généralement :

```text
01 = appui
00 = relâchement
```

## Débit série

Des implémentations publiques fonctionnelles utilisent actuellement deux valeurs :

```text
31 250 bauds
32 150 bauds
```

Le projet ne considère aucune de ces valeurs comme une simple erreur de frappe.

La valeur réelle peut dépendre de la génération du pédalier, de l'horloge matérielle ou de l'implémentation utilisée. Une mesure directe sur le matériel reste donc préférable.

## FBV3

Les IDs physiques de nombreux contrôles FBV3 sont maintenant documentés à partir de codes sources publics et recoupés lorsque cela est possible.

Parmi eux :

```text
A        0x20
B        0x30
C        0x40
D        0x50

FS1      0x02
FS2      0x12
FS3      0x41
FS4      0x51
FS5      0x21

Tap      0x61
Toe      0x43
Up       0x10
Down     0x00
Function 0x01
```

Les recherches actuelles montrent également que certaines fonctions musicales, comme le **Looper**, sont principalement interprétées par l'appareil Line 6 connecté.

Par conséquent, un ID physique FBV ne doit pas être considéré comme une commande musicale universelle.

Exemple :

```text
0x01 = bouton physique Function
```

et non :

```text
0x01 = Looper universel
```

Son comportement dépend du modèle d'ampli ou de processeur connecté.

## FBV2

Le petit FBV2 à deux boutons est devenu une cible de recherche importante car il représente déjà officiellement un contrôleur Line 6 minimal permettant de parcourir directement les presets.

Son protocole exact et son interface électrique ne sont cependant pas encore décodés.

Des démontages publics anciens rapportent notamment :

```text
P87LPC760BN
SN74HC14N
2 footswitches
RJ45
```

Mais aucune capture brute FBV2 exploitable n'a encore été retrouvée.

Le projet conserve donc volontairement :

```text
protocole FBV2 = TODO
interface électrique FBV2 = TODO
```

jusqu'à mesure sur un véritable exemplaire.

### Piste matérielle intéressante

Si le microcontrôleur P87LPC760BN rapporté est confirmé, le datasheet constructeur donne directement :

```text
pin 3  = masse
pin 8  = RxD
pin 9  = TxD
pin 11 = alimentation
```

Cela permettrait de capturer directement l'UART côté microcontrôleur avant même de comprendre comment le signal est transformé sur le RJ45.

Une configuration simple du P87LPC760 avec son oscillateur interne nominal de 6 MHz permet également d'obtenir exactement :

```text
6 000 000 / 192 = 31 250 bauds
```

Cette observation est classée `INF` tant qu'elle n'a pas été mesurée sur un vrai FBV2.

## Niveaux de preuve

| État | Signification |
|---|---|
| `SC` | Confirmé directement dans une source publique ou un code source |
| `XSC` | Recoupé indépendamment dans au moins deux implémentations |
| `INF` | Déduction technique solide mais pas encore reproduite sur le matériel cible |
| `XR` | Rapporté par une source externe sans reproduction indépendante |
| `CONFLICT` | Sources contradictoires ou comportement probablement dépendant de la génération |
| `TODO` | Inconnu / à capturer ou mesurer |
| `LAB` | Reproduit indépendamment par ce projet sur du matériel réel |

`SC` ne signifie jamais « compatible avec tous les appareils Line 6 ».

Le modèle, la génération et parfois la version du firmware doivent toujours être pris en compte.

## Documentation

### Protocole

- [Structure des trames et débits](docs/FBV_PROTOCOL.md)
- [Démarrage / handshake](docs/HANDSHAKE.md)
- [Commandes et IDs connus](docs/COMMANDS.md)
- [IDs physiques FBV3](docs/FBV3_IDS.md)
- [Affichage et accordeur](docs/DISPLAY.md)

### Matériel

- [Interface matérielle et électrique](docs/HARDWARE.md)
- [Familles électriques](docs/ELECTRICAL_FAMILIES.md)
- [Notes sur le contrôleur minimal FBV2](docs/FBV2.md)
- [Analyse électrique FBV2](docs/FBV2_ELECTRICAL_ANALYSIS.md)
- [Procédure de mesure FBV2](docs/FBV2_MEASUREMENT_PROCEDURE.md)

### Appareils et émulation

- [Mappings selon l'appareil hôte](docs/HOST_MAPPINGS.md)
- [Compatibilité des appareils](docs/COMPATIBILITY.md)
- [Émulation côté pédalier](docs/PEDAL_EMULATION.md)
- [Piste vers un pédalier minimal personnalisé](docs/CUSTOM_PEDAL.md)

### Recherche

- [Recoupement des projets](docs/CROSS_REFERENCE.md)
- [Questions ouvertes et expériences](docs/OPEN_QUESTIONS.md)
- [Sources](sources/SOURCES.md)
- [Historique des versions](CHANGELOG.md)

## Structure du dépôt

```text
.
├── docs/       documentation protocole, matériel et expériences
├── captures/   captures brutes ou annotées
├── tools/      outils de décodage et d'analyse
├── sources/    index des sources et provenance des informations
├── README.md
├── README_FR.md
├── CONTRIBUTING.md
├── CHANGELOG.md
└── LICENSE
```

## Méthode de recherche

Lorsqu'un nouveau matériel est disponible, la méthode privilégiée est :

1. capturer le démarrage et l'état de repos ;
2. effectuer une seule action à la fois, plusieurs fois ;
3. comparer les trames et isoler les octets qui changent ;
4. mesurer la direction, les niveaux électriques, la polarité et le débit ;
5. ne rejouer que des commandes inoffensives et déjà comprises ;
6. documenter le modèle, le firmware, la révision matérielle et le niveau de confiance ;
7. ne passer une découverte en `LAB` qu'après reproduction indépendante sur notre matériel.

La capture passive est toujours privilégiée avant les essais actifs ou le fuzzing.

## Contributions

Les contributions sont bienvenues, en particulier :

- captures originales réalisées sur du matériel Line 6 réel ;
- mesures oscilloscope ou analyseur logique ;
- corrections accompagnées d'une source primaire ;
- comportements spécifiques à un modèle ou firmware ;
- relevés de brochage et observations de PCB ;
- petits outils permettant de décoder ou comparer les captures.

Merci de lire [CONTRIBUTING.md](CONTRIBUTING.md) avant de proposer une nouvelle affirmation sur le protocole.

## Licence

Le contenu original et les outils de ce dépôt sont publiés sous [licence MIT](LICENSE), sauf indication contraire dans un fichier.

Les sources tierces conservent leurs licences et droits d'auteur d'origine. Elles sont référencées plutôt que recopiées lorsque cela est approprié.
