# Cartes postales — région parisienne, 1932-1938

Carte interactive de photographies des Archives nationales, avec la transcription des légendes et un filtre par termes.

**👉 [Ouvrir l'application](https://alzorba.github.io/cartes_postales/)**

## Ce que l'on peut faire

- Parcourir les photos sur une carte, regroupées en « piles de tirages » quand on dézoome.
- Ouvrir une photo en carte postale, la retourner pour lire sa transcription, et cliquer un terme pour filtrer la carte.
- Combiner plusieurs termes (le filtre est un ET) ou chercher avec `/`.
- Comparer avec le paysage d'aujourd'hui, l'aérien de 1950 ou la carte d'état-major de 1850, avec une loupe temporelle.
- Lancer une visite guidée (`V`) d'environ 90 secondes.

Raccourcis : `?` affiche l'aide dans l'application.

## Données

| Fichier | Contenu |
|---|---|
| `Photos_region_parisienne_metadonnees.csv` | une ligne par photo : titre, date, lieu, coordonnées, cote, liens |
| `csv_complet_photo.csv` | export de la base d'annotation (Pictoria) : termes repérés sur chaque image |

Les deux fichiers sont reliés par le nom du fichier image. Pour ajouter des photos, complétez les CSV et poussez sur `main` : GitHub Pages republie le site en une à deux minutes.

## Lancer en local

L'application est une page statique, sans serveur ni base de données. Il faut la servir par HTTP (l'ouverture directe du fichier ne permet pas de charger les CSV) :

```bash
python -m http.server
```

puis ouvrir http://localhost:8000. Une connexion internet reste nécessaire pour les images, les fonds de carte et les bibliothèques.

## Sources

- Photographies : Archives nationales, via Wikimedia Commons et le serveur d'images Pictoria (huma-num).
- Fonds de carte : IGN (Géoplateforme).
- Bibliothèques : Leaflet, leaflet.markercluster, PapaParse.
