import json
import random
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import math
from PIL import Image, ImageDraw, ImageFont
import colorsys
# Flux RSS/Atom ouverts généralement stables
SOURCES_RSS = [
    "https://www.nasa.gov/news-release/feed/",
    "https://media.rss.com/geopolitique-profonde/feed.xml",
    "https://www.journaldemontreal.com/rss.xml",
]

# Fragments de repli si aucune source en ligne n'est accessible
FRAGMENTS_SECOURS = [
    "La lumière d'hiver glisse sur le bois mort",
    "Un signal faible traverse l'antenne oubliée",
    "Les archives dorment sous une couche de poussière numérique",
    "Chaque ligne de code laisse une trace silencieuse",
    "Le vent d'est déplace les nuages au-dessus de la rivière",
    "Une mémoire fragmentée cherche son propre rythme",
]


def nettoyer_texte(texte: str) -> str:
    """Nettoie les espaces multiples et les double-tirets LaTeX."""
    texte = texte.replace("--", "–")
    return " ".join(texte.split())


def extraire_titres(url_rss: str, timeout: int = 10) -> list[str]:
    """Récupère les titres d'un flux RSS/Atom en vérifiant le contenu."""
    requete = urllib.request.Request(
        url_rss,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; ScrapismeArtistique/1.0)",
            "Accept": "application/rss+xml, application/xml, text/xml;q=0.9",
        },
    )
    with urllib.request.urlopen(requete, timeout=timeout) as reponse:
        contenu = reponse.read().decode("utf-8", errors="replace").lstrip()

    if not contenu.startswith("<") or contenu.lower().startswith("<!doctype html"):
        raise ValueError("La réponse reçue n'est pas un flux XML valide.")

    racine = ET.fromstring(contenu)
    titres = []

    for element in racine.iter():
        if element.tag.endswith("item") or element.tag.endswith("entry"):
            for enfant in element:
                if enfant.tag.endswith("title") and enfant.text:
                    nettoye = nettoyer_texte(enfant.text)
                    if len(nettoye) > 12:
                        titres.append(nettoye)
                    break
    return titres


def traduire_en_francais(texte: str, timeout: int = 8) -> str:
    """Traduit un court fragment anglais en français sans dépendance externe."""
    params = urllib.parse.urlencode(
        {
            "client": "gtx",
            "sl": "en",
            "tl": "fr",
            "dt": "t",
            "q": texte,
        }
    )
    url = f"https://translate.googleapis.com/translate_a/single?{params}"
    requete = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (compatible; ScrapismeArtistique/1.0)"},
    )
    try:
        with urllib.request.urlopen(requete, timeout=timeout) as reponse:
            donnees = json.loads(reponse.read().decode("utf-8"))
        # Reconstitue les segments traduits renvoyés par la réponse JSON
        traduction = "".join(segment[0] for segment in donnees[0] if segment[0])
        return nettoyer_texte(traduction) if traduction else texte
    except Exception:
        # En cas de blocage ou de coupure, conserve le fragment d'origine
        return texte

nb_vers = 3
def composer_collage(
    titres: list[str],
    nb_vers: int = 6,
    traduire: bool = True,
    afficher_original: bool = False,
) -> str:
    """Sélectionne, coupe proprement et traduit les fragments en poème trouvé."""
    if not titres:
        return "Aucun fragment récupéré."

    pioche = random.sample(titres, k=min(nb_vers, len(titres)))
    vers = []

    for i, fragment in enumerate(pioche):
        mots = fragment.split()
        # Coupe entre deux mots complets pour créer une césure sans tronquer un mot
        if len(mots) > 5 and i % 2 == 1:
            point_coupe = random.randint(2, len(mots) - 2)
            morceau = " ".join(mots[:point_coupe])
        else:
            morceau = fragment

        if traduire:
            morceau_fr = traduire_en_francais(morceau)
            time.sleep(0.6)  # Pause légère entre chaque appel de traduction
            if afficher_original and morceau_fr.lower() != morceau.lower():
                vers.append(f"— {morceau_fr}\n   ({morceau})")
            else:
                vers.append(f"— {morceau_fr}")
        else:
            vers.append(f"— {morceau}")

    return "\n".join(vers)


def lettre_en_rgb(char: str) -> tuple[int, int, int]:
    """Associe à chaque caractère une couleur unique et harmonieuse via HSV.

    Utilise l'angle d'or pour étaler les teintes sur le cercle chromatique.
    """
    if char == " ":
        # Couleur neutre et douce pour les espaces
        return (245, 243, 238)

    code = ord(char)

    # Teinte (Hue) : distribution par le nombre d'or pour éviter les doublons
    h = (code * 137.508) % 360 / 360.0

    # Saturation et Valeur adaptées selon que c'est une majuscule, minuscule ou ponctuation
    if char.isupper():
        s = 0.85
        v = 0.80
    elif char.islower():
        s = 0.75
        v = 0.85
    else:  # Ponctuation, chiffres
        s = 0.50
        v = 0.65

    r, g, b = colorsys.hsv_to_rgb(h, s, v)
    return int(r * 255), int(g * 255), int(b * 255)


def phrase_en_image(
    phrase: str,
    nom_fichier: str = "phrase_couleur.png",
    taille_bloc: int = 60,
    marge: int = 50,
    afficher_lettres: bool = True,
    mode_abstrait: bool = False,
) -> None:
    """Génère une image à partir des couleurs de chaque caractère d'une phrase."""
    nb_caracteres = len(phrase)
    if nb_caracteres == 0:
        phrase = " "
        nb_caracteres = 1

    # Calcul d'une grille équilibrée (proche du carré)
    colonnes = math.ceil(math.sqrt(nb_caracteres))
    lignes = math.ceil(nb_caracteres / colonnes)

    # Dimensions
    largeur_grille = colonnes * taille_bloc
    hauteur_grille = lignes * taille_bloc

    hauteur_legende = 90 if not mode_abstrait else 0
    largeur_totale = largeur_grille + (marge * 2)
    hauteur_totale = hauteur_grille + (marge * 2) + hauteur_legende

    # Création de l'image (fond blanc crème)
    img = Image.new("RGB", (largeur_totale, hauteur_totale), color=(250, 248, 245))
    draw = ImageDraw.Draw(img)

    # Chargement d'une police (système ou par défaut)
    try:
        font_lettre = ImageFont.truetype("arial.ttf", int(taille_bloc * 0.45))
        font_titre = ImageFont.truetype("arial.ttf", 16)
        font_phrase = ImageFont.truetype("arial.ttf", 14)
    except Exception:
        font_lettre = ImageFont.load_default()
        font_titre = ImageFont.load_default()
        font_phrase = ImageFont.load_default()

    # Dessin de la grille de couleurs
    for i, char in enumerate(phrase):
        col = i % colonnes
        lig = i // colonnes

        x1 = marge + col * taille_bloc
        y1 = marge + lig * taille_bloc
        x2 = x1 + taille_bloc
        y2 = y1 + taille_bloc

        couleur = lettre_en_rgb(char)

        # Dessin du bloc
        draw.rectangle([x1, y1, x2, y2], fill=couleur)

        # Incrustation discrète de la lettre
        if afficher_lettres and not mode_abstrait and char != " ":
            # Couleur du texte adaptative (blanc ou sombre selon la clarté du bloc)
            luminance = (
                0.299 * couleur[0] + 0.587 * couleur[1] + 0.114 * couleur[2]
            ) / 255.0
            couleur_texte = (255, 255, 255) if luminance < 0.55 else (30, 30, 30)

            bbox = draw.textbbox((0, 0), char, font=font_lettre)
            w_text = bbox[2] - bbox[0]
            h_text = bbox[3] - bbox[1]
            tx = x1 + (taille_bloc - w_text) / 2
            ty = y1 + (taille_bloc - h_text) / 2 - 2
            draw.text((tx, ty), char, fill=couleur_texte, font=font_lettre)

    # Légende en bas (si non abstrait)
    if not mode_abstrait:
        y_legende = marge + hauteur_grille + 25
        # Titre
        draw.text(
            (marge, y_legende),
            "TRANSCRIPTION CHROMATIQUE",
            fill=(100, 100, 100),
            font=font_titre,
        )
        # Phrase originale
        phrase_tronquee = (
            phrase[:60] + "..." if len(phrase) > 60 else phrase
        )
        draw.text(
            (marge, y_legende + 25),
            f'« {phrase_tronquee} » ({nb_caracteres} caractères)',
            fill=(40, 40, 40),
            font=font_phrase,
        )

    img.save(nom_fichier, "PNG")
    print(f"[OK] Image créée avec succès : {nom_fichier} ({largeur_totale}x{hauteur_totale} px)")

def main() -> None:
    collecte: list[str] = []
    utilise_secours = False

    for index, url in enumerate(SOURCES_RSS):
        try:
            titres = extraire_titres(url)
            print(f"[OK] {len(titres)} fragments lus depuis {url}")
            collecte.extend(titres)
        except Exception as exc:
            print(f"[Avertissement] Source ignorée ({url}) : {exc}")

        if index < len(SOURCES_RSS) - 1:
            time.sleep(1.5)

    if not collecte:
        print("[Info] Utilisation des fragments locaux de secours.")
        collecte = FRAGMENTS_SECOURS
        utilise_secours = True

    print("[Info] Traduction et assemblage du collage en cours...")
    poeme = composer_collage(
        collecte,
        nb_vers=6,
        traduire=not utilise_secours,
        afficher_original=False,
    )

    print("\n=== COLLAGE DE SCRAPISME (FR) ===\n")
    print(poeme)

    # Transforme le collage complet en mosaïque chromatique
    phrase_pour_image = " / ".join(
        ligne.removeprefix("— ").strip() for ligne in poeme.splitlines() if ligne.strip()
    )
    phrase_en_image(
        phrase=phrase_pour_image,
        nom_fichier="scrapisme_typographique.png",
        taille_bloc=56,
        afficher_lettres=True,
        mode_abstrait=False,
    )
    phrase_en_image(
        phrase=phrase_pour_image,
        nom_fichier="scrapisme_abstrait.png",
        taille_bloc=56,
        afficher_lettres=False,
        mode_abstrait=True,
    )


if __name__ == "__main__":
    main()