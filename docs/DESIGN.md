# Design

Tout passe par les variables CSS de :root et par la section SKIN MAQUETTE en fin de style. Ne pas écrire de couleur en dur ailleurs.

## Design v2 (LOT-27, v246 à v255) : en vigueur

La section SKIN V2, placée en dernier dans le style, l'emporte sur tout ce qui suit dans ce document (gardé pour l'historique des skins précédentes).

- Variables --v2-* de :root, en clair et en sombre (prefers-color-scheme, l'app suit l'iPhone). Les anciens tokens (--bg, --accent, --font-*...) sont repointés dessus.
- Verre réservé à ce qui flotte : barre d'onglets, barres de séance et de repos, feuilles, modales, carte posée sur la photo de l'onglet WOD. Listes, cartes et séries opaques, listes groupées à séparateurs fins.
- Héros plein écran avec photo (crédits dans les Réglages), dégradé si la photo manque ; panneau arrondi qui remonte.
- Une seule teinte d'action : orange (--v2-plein en aplat, --v2-teinte pour le texte et les boutons secondaires). Bleu (--v2-chaud) pour l'échauffement et le cycle, orange (--v2-barre) pour la barre, indigo (--v2-wod) pour le WOD.
- Police système (SF Pro sur iPhone, --v2-police et --v2-rond pour les chiffres). Aucune police embarquée depuis v255, aucune requête externe.
- Couleurs, formes et matière seulement dans les skins : aucune hauteur de contrôle (44 px minimum, règles d'origine), aucun changement de casse.

## Couleurs

| Rôle | Variable | Valeur |
|---|---|---|
| Fond de page | --page, --graphite | #111110 |
| Carte | --neutral-100 | #1B1B19 |
| Champ, élément surélevé | --neutral-200 | #252522 |
| Bordure | --neutral-300 | #2E2E2A |
| Texte principal | --chalk, --ink | #F2EFE8 |
| Texte secondaire | --neutral-600, --steel | #A8A59B |
| Action principale, muscu | --rust, --accent-600 | #FF6A2B |
| Orange clair (alerte) | --orange-soft | #FF8A55 |
| Fond orange sombre | --orange-fill | #3A2216 |
| Cycles, haltérophilie | --blue | #8EBBFF |
| Fond bleu sombre | --blue-fill | #1E2A3D |

## Typographie

- Corps : Barlow 400 à 800.
- Titres et grands chiffres : Barlow Condensed 700, en capitales.

## Formes

- Cartes : rayon 16 px. Boutons et champs : 12 px. Pastilles : arrondi complet.
- Zones tactiles : 44 px minimum.
- Barre de navigation : à plat, 5 entrées, bouton Séance au centre en orange (52 px).

## Règles

- Orange = action principale et muscu. Bleu = cycles et haltérophilie.
- Le ton foncé --accent-info-fill sert aux fonds, jamais au texte.
