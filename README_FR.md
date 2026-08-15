# Line 6 Protocol Research — résumé français

Ce dépôt rassemble les connaissances publiques sur les protocoles de contrôle Line 6, en commençant par FBV.

## Règle de travail

On ne mélange pas :

| État | Signification |
|---|---|
| `SC` | visible directement dans une source publique |
| `XSC` | recoupé par au moins deux implémentations indépendantes |
| `INF` | fortement déduit du code mais pas encore reproduit sur notre matériel |
| `XR` | rapporté par une source externe |
| `CONFLICT` | sources contradictoires ou probablement dépendantes de la génération |
| `TODO` | inconnu / à mesurer |
| `LAB` | reproduit par nos propres essais |

## Résultat principal de la V0.2

Le protocole FBV est déjà beaucoup plus documenté qu'il n'y paraît, mais les générations ne doivent pas être mélangées.

Points déjà bien recoupés :

- trames commençant par `F0`;
- octet de longueur;
- commandes bouton `0x81` et expression `0x82`;
- LED `0x04`;
- affichage court `0x08`;
- affichage texte `0x10`;
- témoin bémol/accidentel `0x20`;
- de nombreux IDs physiques de switches;
- 31 250 bauds dans plusieurs projets.

Point important : `FBV3Bridge` utilise 32 150 bauds sur son prototype FBV3. On conserve donc cette divergence comme `CONFLICT` jusqu'à mesure réelle.

Le dépôt prépare aussi deux directions différentes :

1. utiliser un vrai FBV avec notre propre hôte;
2. fabriquer un petit pédalier qui se fait passer pour un FBV auprès d'un ampli/appareil Line 6.
