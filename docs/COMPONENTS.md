# DeckHTML — contrats des composants

Généré par `python -m deckhtml build-skill` depuis le registre ; ne pas éditer.

| Composant | Famille | P0 | Variantes | Données requises | Chiffré (source requise) |
|---|---|---|---|---|---|
| `bars` | Preuve + insight / barres | oui | horizontal, vertical, diverging | labels, values | oui |
| `compare` | Comparaison modèles | oui | grouped, scorecard | metrics, models | oui |
| `line` | Série temporelle |  | line, area | x, series | oui |
| `waterfall` | Pont / waterfall |  | vertical | start, steps | oui |
| `funnel` | Entonnoir / chaîne d'impact |  | bars, steps | stages | oui |
| `waffle` | Population / waffle | oui | scatter, ordered | total, categories | oui |
| `confusion` | Matrice de confusion | oui | single, side-by-side | — | oui |
| `crossval` | Validation croisée | oui | matrix, pipeline | k | non |
| `flow` | Architecture et flux | oui | system, process, swimlane | nodes | non |
| `erd` | ERD | oui | overview, zoom | entities | non |
| `timeline` | Frise chronologique |  | horizontal, vertical | events | non |
| `matrix2x2` | Matrice 2×2 |  | quadrants | x, y | non |
| `concept` | Schéma conceptuel |  | hub, cycle, layers | items | non |
| `gantt` | Roadmap / Gantt |  | bars | tasks | non |
| `stepper` | Parcours / étapes |  | line | steps | non |
| `kpis` | KPI strip | oui | strip, dominant, compact | items | oui |
| `insight` | Preuve + insight / barres |  | stack | — | oui |
| `cards` | Cartes de synthèse |  | top, plain, flat, dark-last, dark-first | items | non |
| `points` | Argumentation |  | list, dense | items | non |
| `text` | Texte |  | paragraphs, bullets | — | non |
| `quote` | Citation vérifiée |  | large | text, author | non |
| `table` | Tableau analytique | oui | comparative, compact | columns, rows | non |
| `recommendations` | Recommandations | oui | cards, list, roadmap | items | non |
| `device` | Maquette produit |  | phone, browser | screen | non |
| `image` | Image sourcée |  | cover, contain | src, alt, credit | non |
| `svg` | Visuel sur mesure |  | contain | svg, alt | non |

## Détails et exemples

### `bars` — Preuve + insight / barres

Barres à base zéro avec étiquettes directes. `highlight` met en accent la ou les barres qui portent le message.

Limites : {'horizontal': 12, 'vertical': 10, 'labelChars': 40}

```json
{
  "labels": [
    "Sans outil",
    "Avec outil"
  ],
  "values": [
    60,
    42
  ],
  "unit": "min",
  "highlight": 1
}
```

### `compare` — Comparaison modèles

Compare des modèles/options sur des métriques. Chaque métrique déclare `better` (higher|lower) : le meilleur est calculé, jamais supposé. `grouped` exige une unité commune.

Limites : {'models': 4, 'metrics': 6}

```json
{
  "metrics": [
    {
      "name": "Rappel",
      "unit": "%",
      "better": "higher"
    },
    {
      "name": "Précision",
      "unit": "%",
      "better": "higher"
    }
  ],
  "models": [
    {
      "name": "Modèle A",
      "values": [
        85.7,
        86.7
      ],
      "selected": true
    },
    {
      "name": "Modèle B",
      "values": [
        82.5,
        87.1
      ]
    }
  ],
  "decimals": 1
}
```

### `line` — Série temporelle

Séries temporelles avec réalisé/prévision (pointillés), cible horizontale et étiquettes directes. Les valeurs manquantes (null) créent une coupure visible, jamais une interpolation.

Limites : {'points': 24, 'series': 4}

```json
{
  "x": [
    "T1",
    "T2",
    "T3",
    "T4"
  ],
  "series": [
    {
      "name": "CA réalisé",
      "values": [
        2.0,
        2.4,
        2.3,
        2.8
      ]
    }
  ],
  "unit": "M€",
  "decimals": 1,
  "target": {
    "value": 2.5,
    "label": "Objectif trimestriel moyen"
  }
}
```

### `waterfall` — Pont / waterfall

Pont de variance : valeur de départ, variations signées, total calculé (vérifié si fourni).

Limites : —

```json
{
  "start": {
    "label": "Objectif",
    "value": 10.0
  },
  "steps": [
    {
      "label": "Écart T1",
      "value": -0.5
    },
    {
      "label": "Écart T2",
      "value": -0.1
    }
  ],
  "end": {
    "label": "Projection"
  },
  "unit": "M€",
  "decimals": 1
}
```

### `funnel` — Entonnoir / chaîne d'impact

Étapes successives avec taux de passage calculés. `steps` = bandeau de grands nombres reliés par des flèches (idéal pour une chaîne d'impact illustrative, `approx` ajoute ≈).

Limites : —

```json
{
  "stages": [
    {
      "label": "Membres scorés",
      "value": 4000
    },
    {
      "label": "Signalés à risque",
      "value": 1050,
      "approx": true
    },
    {
      "label": "Vrais départs détectés",
      "value": 909
    }
  ],
  "unit": ""
}
```

### `waffle` — Population / waffle

Population en points. Allocation entière exacte par plus forts restes ; si un point représente un nombre non entier d'individus, la légende l'annonce (≈). Idéal en motif d'ouverture/clôture : même population, autre état.

Limites : {'dots': 400, 'categories': 4}

```json
{
  "total": 4000,
  "dots": 200,
  "unitLabel": "membres",
  "categories": [
    {
      "label": "Partis",
      "value": 1061,
      "color": "accent"
    },
    {
      "label": "Restés",
      "value": 2939
    }
  ],
  "headline": {
    "value": 26.5,
    "decimals": 1,
    "unit": "%",
    "label": "des 4 000 membres sont partis en un mois"
  }
}
```

### `confusion` — Matrice de confusion

Matrice 2×2 avec orientation explicite (rows-predicted par défaut) et métriques recalculées (exactitude, précision, rappel, spécificité, F1). Aucune AUC n'est dérivable d'une matrice.

Limites : —

```json
{
  "labels": [
    "Reste",
    "Part"
  ],
  "tn": 90,
  "fp": 20,
  "fn": 10,
  "tp": 80,
  "metrics": [
    "accuracy",
    "precision",
    "recall"
  ]
}
```

### `crossval` — Validation croisée

k-fold standard : à chaque itération un seul pli de test, k−1 plis d'entraînement. Pas de représentation de validation imbriquée (utiliser `flow`).

Limites : —

```json
{
  "k": 10,
  "stratified": true,
  "notes": [
    "Chaque membre est testé exactement une fois"
  ]
}
```

### `flow` — Architecture et flux

Nœuds placés sur une grille logique (col/row facultatifs, sinon disposition en couches), arêtes orthogonales routées pour éviter les nœuds, ports répartis, groupes/frontières. Types : actor, system, core, external, store, task, decision, start, end. Un simple organigramme n'est pas du BPMN.

Limites : {'nodes': 16, 'edges': 22}

```json
{
  "nodes": [
    {
      "id": "u",
      "label": "Utilisateur",
      "kind": "actor",
      "col": 0,
      "row": 1
    },
    {
      "id": "app",
      "label": "Application",
      "sub": "web · mobile",
      "kind": "core",
      "col": 1,
      "row": 1
    },
    {
      "id": "db",
      "label": "Base de données",
      "kind": "store",
      "col": 2,
      "row": 1
    }
  ],
  "edges": [
    {
      "from": "u",
      "to": "app",
      "label": "requête"
    },
    {
      "from": "app",
      "to": "db"
    }
  ]
}
```

### `erd` — ERD

Entités avec champs PK/FK, relations ancrées sur les champs, notation crow's foot uniquement si la cardinalité est fournie (sinon trait simple et mention « non précisée »).

Limites : {'entities': 14, 'fields': 9}

```json
{
  "entities": [
    {
      "name": "Client",
      "fields": [
        {
          "name": "client_id",
          "key": "pk"
        },
        {
          "name": "nom"
        }
      ]
    },
    {
      "name": "Commande",
      "fields": [
        {
          "name": "commande_id",
          "key": "pk"
        },
        {
          "name": "client_id",
          "key": "fk"
        },
        {
          "name": "date"
        }
      ]
    }
  ],
  "relations": [
    {
      "from": "Commande.client_id",
      "to": "Client.client_id",
      "cardinality": "N:1"
    }
  ]
}
```

### `timeline` — Frise chronologique

Frise qualitative : dates, titres, explications ; un événement peut être mis en avant. Idéal pour histoire, droit, éthique, roadmap sans chiffres.

Limites : {'events': 7}

```json
{
  "events": [
    {
      "date": "1978",
      "title": "Loi Informatique et Libertés",
      "text": "Création de la CNIL"
    },
    {
      "date": "2018",
      "title": "RGPD",
      "text": "Application dans l'UE",
      "emphasis": true
    }
  ]
}
```

### `matrix2x2` — Matrice 2×2

Matrice stratégique : deux axes nommés, quatre quadrants, éléments positionnés par quadrant (qualitatif, mention affichée) ou par coordonnées 0–1 si `measured: true`.

Limites : —

```json
{
  "x": {
    "label": "Effort",
    "low": "faible",
    "high": "élevé"
  },
  "y": {
    "label": "Impact",
    "low": "faible",
    "high": "fort"
  },
  "quadrants": [
    {
      "title": "Paris",
      "text": "Fort impact, effort élevé"
    },
    {
      "title": "Gains rapides"
    },
    {
      "title": "À éviter"
    },
    {
      "title": "Compléments"
    }
  ],
  "items": [
    {
      "label": "Option A",
      "quadrant": "tr",
      "emphasis": true
    }
  ]
}
```

### `concept` — Schéma conceptuel

Concepts qualitatifs : `hub` (notion centrale + dimensions), `cycle` (étapes récurrentes), `layers` (couches/niveaux empilés). Aucun chiffre requis.

Limites : {'items': 8}

```json
{
  "center": "Consentement",
  "items": [
    {
      "title": "Libre",
      "text": "sans pression"
    },
    {
      "title": "Éclairé",
      "text": "information claire"
    },
    {
      "title": "Spécifique"
    },
    {
      "title": "Révocable"
    }
  ]
}
```

### `gantt` — Roadmap / Gantt

Plan de déploiement : tâches avec début/fin en unités entières (semaines, mois), jalons, regroupement par phase. Aucune date réelle inventée : unités relatives acceptées.

Limites : {'tasks': 10}

```json
{
  "unit": "S",
  "periods": 12,
  "tasks": [
    {
      "label": "Cadrage",
      "start": 0,
      "end": 4,
      "group": "Phase 1"
    },
    {
      "label": "Pilote",
      "start": 4,
      "end": 8,
      "group": "Phase 2"
    },
    {
      "label": "Déploiement",
      "start": 8,
      "end": 12,
      "group": "Phase 3",
      "emphasis": true
    }
  ]
}
```

### `stepper` — Parcours / étapes

Rappel d'un parcours en étapes numérotées avec mise en avant de certaines étapes (ex. étapes concernées par les recommandations).

Limites : —

```json
{
  "steps": [
    "Connexion",
    "Vérification",
    "Choix",
    "Paiement",
    "Confirmation"
  ],
  "highlight": [
    1,
    3
  ]
}
```

### `kpis` — KPI strip

2–4 mesures alignées sur une ligne de base commune. `kind` distingue réalisé, objectif, prévision, estimation (étiquette visible). Les compteurs finissent exactement sur la valeur formatée.

Limites : {'items': 4}

```json
{
  "items": [
    {
      "value": 26.5,
      "decimals": 1,
      "unit": "%",
      "label": "taux de départ mensuel",
      "tone": "accent"
    },
    {
      "value": 4000,
      "label": "membres, 13 attributs chacun"
    },
    {
      "value": 10,
      "unit": "M€",
      "label": "objectif annuel",
      "kind": "target"
    }
  ]
}
```

### `insight` — Preuve + insight / barres

Grand chiffre + interprétation (souvent dans une carte sombre à côté d'une preuve). Plusieurs items séparés par un filet.

Limites : —

```json
{
  "items": [
    {
      "value": -30,
      "unit": "%",
      "label": "temps de préparation",
      "text": "Écart relatif simulé : (42 − 60) / 60"
    }
  ]
}
```

### `cards` — Cartes de synthèse

Groupes réels d'information (question/méthode/valeur, groupes de variables, options). Pas une grille par défaut : à utiliser quand le contenu est réellement parallèle. Liste, compteur et pied (KPI) facultatifs.

Limites : {'items': 4, 'text': 160, 'list': 7}

```json
{
  "items": [
    {
      "eyebrow": "La question",
      "title": "Qui partira le mois prochain ?",
      "text": "Cibler les relances."
    },
    {
      "eyebrow": "La méthode",
      "title": "Classification supervisée",
      "text": "Résultat connu pour 4 000 membres."
    }
  ]
}
```

### `points` — Argumentation

Liste éditoriale numérotée (01, 02…) avec titre fort et explication ; alternative sobre aux cartes.

Limites : {'items': 5}

```json
{
  "items": [
    {
      "title": "Plus efficace là où ça compte",
      "text": "+3,2 points de rappel"
    },
    {
      "title": "Explicable",
      "text": "Coefficients standardisés"
    }
  ]
}
```

### `text` — Texte

Paragraphe court ou puces. À réserver aux synthèses : une slide analytique doit montrer une preuve visuelle.

Limites : {'chars': 420}

```json
{
  "bullets": [
    "Premier point",
    "Second point"
  ]
}
```

### `quote` — Citation vérifiée

Citation exacte avec auteur ; la slide doit référencer une source (sourceIds). Jamais de citation inventée.

Limites : —

```json
{
  "text": "Le texte exact de la citation.",
  "author": "Nom de l'auteur",
  "role": "Fonction, année"
}
```

### `table` — Tableau analytique

Tableau à en-tête contrasté, colonnes typées (num, delta, strong, muted, mono), unités par colonne, lignes mises en avant/total, numérotation en pastilles. Au-delà de la limite : scinder avec `continued`.

Limites : {'rows': 8, 'columns': 6}

```json
{
  "columns": [
    {
      "label": "Étape"
    },
    {
      "label": "Données collectées"
    },
    {
      "label": "Usage",
      "style": "muted"
    }
  ],
  "rows": [
    [
      "Connexion",
      "Identifiant, horodatage",
      "Authentifier"
    ],
    [
      "Paiement",
      "Montant, moyen",
      "Encaisser"
    ]
  ],
  "numbered": true
}
```

### `recommendations` — Recommandations

Actions avec justification, priorité, indicateur de suivi, responsable/échéance si connus. Aucun impact chiffré inventé : `impact` est un texte qualitatif sauf donnée sourcée.

Limites : {'items': 4}

```json
{
  "items": [
    {
      "action": "Alerte précoce",
      "why": "Les visites chutent avant le départ",
      "metric": "Départs parmi les membres signalés",
      "owner": "CRM",
      "timing": "T1"
    },
    {
      "action": "Réussir les 90 premiers jours",
      "why": "Le 1er mois concentre les départs",
      "metric": "Départs à 1 mois"
    }
  ]
}
```

### `device` — Maquette produit

Maquette téléphone ou navigateur composée de primitives (card, field, row, button, chips, meter, big, kpis, text). Toujours légendée « maquette illustrative » : jamais présentée comme une capture réelle.

Limites : —

```json
{
  "screen": {
    "title": "Panier",
    "meta": "1 article",
    "items": [
      {
        "type": "card",
        "kicker": "Commande",
        "title": "Abonnement Pro",
        "badge": "49 €"
      },
      {
        "type": "row",
        "label": "Total",
        "value": "49 €"
      },
      {
        "type": "button",
        "label": "Payer"
      }
    ]
  }
}
```

### `image` — Image sourcée

Image raster intégrée (data URI png/jpeg/webp/gif ≤ 3 Mo ; le CLI convertit `file:chemin` relatif au brief). Texte alternatif et crédit obligatoires. SVG externe interdit : utiliser `svg`.

Limites : —

```json
{
  "src": "file:assets/photo.jpg",
  "alt": "Description",
  "credit": "Photo : auteur, licence"
}
```

### `svg` — Visuel sur mesure

Liberté créative : SVG fourni par le modèle, assaini (liste blanche de balises/attributs, pas de script, d'événement, de foreignObject ni d'URL externe), ids préfixés, dimensionné par la zone. Utiliser var(--accent), var(--text)… pour rester dans la palette ; classes de mouvement m-* autorisées.

Limites : —

```json
{
  "svg": "<svg viewBox=\"0 0 400 200\"><circle cx=\"100\" cy=\"100\" r=\"60\" fill=\"var(--accent)\"/><text x=\"200\" y=\"110\" font-size=\"28\">Concept</text></svg>",
  "alt": "Schéma conceptuel"
}
```
