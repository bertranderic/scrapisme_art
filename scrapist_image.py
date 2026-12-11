from io import BytesIO
from pathlib import Path
import random
import time
import urllib.parse
import urllib.request
from bs4 import BeautifulSoup
from PIL import Image

URLS_CIBLES = [
    "https://commons.wikimedia.org/wiki/Category:Featured_pictures_on_Wikimedia_Commons",
]

DOSSIER_SORTIE = Path("captures_scrapisme")
FICHIER_COLLAGE = Path("collage_images.jpg")


def recuperer_urls_images(url_page: str, timeout: int = 10) -> list[str]:
    """Extrait les URLs d'images probables depuis une page HTML."""
    requete = urllib.request.Request(
        url_page,
        headers={"User-Agent": "Mozilla/5.0 (compatible; ScrapismeVisuel/1.0)"},
    )
    with urllib.request.urlopen(requete, timeout=timeout) as reponse:
        html = reponse.read().decode("utf-8", errors="replace")

    soupe = BeautifulSoup(html, "html.parser")
    urls: list[str] = []

    for img in soupe.find_all("img"):
        src = img.get("src") or img.get("data-src")
        if not src:
            continue
        url_complete = urllib.parse.urljoin(url_page, src)
        minuscule = url_complete.lower()

        # Écarte les petites icônes, svg ou trackers fréquents
        if minuscule.endswith(".svg") or "icon" in minuscule or "logo" in minuscule:
            continue
        if url_complete not in urls:
            urls.append(url_complete)

    return urls


def telecharger_image(url: str, timeout: int = 10) -> Image.Image | None:
    """Télécharge une image en mémoire et vérifie qu'elle est exploitable."""
    requete = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (compatible; ScrapismeVisuel/1.0)"},
    )
    try:
        with urllib.request.urlopen(requete, timeout=timeout) as reponse:
            data = reponse.read()
        img = Image.open(BytesIO(data)).convert("RGB")
        # Ignore les vignettes minuscules (ex. puces ou boutons)
        if img.width < 120 or img.height < 120:
            return None
        return img
    except Exception:
        return None


def assembler_bande(images: list[Image.Image], hauteur_cible: int = 400) -> Image.Image:
    """Redimensionne les images à la même hauteur et les assemble côte à côte."""
    redimensionnees: list[Image.Image] = []
    for img in images:
        ratio = hauteur_cible / img.height
        nouvelle_largeur = max(1, int(img.width * ratio))
        redimensionnees.append(img.resize((nouvelle_largeur, hauteur_cible)))

    largeur_totale = sum(im.width for im in redimensionnees)
    toile = Image.new("RGB", (largeur_totale, hauteur_cible), color=(245, 242, 235))

    x_courant = 0
    for im in redimensionnees:
        toile.paste(im, (x_courant, 0))
        x_courant += im.width

    return toile


def main() -> None:
    DOSSIER_SORTIE.mkdir(exist_ok=True)
    candidates: list[str] = []

    for url in URLS_CIBLES:
        try:
            trouvees = recuperer_urls_images(url)
            print(f"[OK] {len(trouvees)} URLs candidates sur {url}")
            candidates.extend(trouvees)
        except Exception as exc:
            print(f"[Avertissement] Source ignorée ({url}) : {exc}")

    random.shuffle(candidates)
    images_retenues: list[Image.Image] = []

    for index, url_img in enumerate(candidates):
        if len(images_retenues) >= 4:
            break
        img = telecharger_image(url_img)
        if img is not None:
            nom_fichier = DOSSIER_SORTIE / f"fragment_{len(images_retenues) + 1}.jpg"
            img.save(nom_fichier, quality=90)
            images_retenues.append(img)
            print(f"[Capturé] {nom_fichier} ({img.width}x{img.height})")
        time.sleep(0.8)

    if not images_retenues:
        print("Aucune image exploitable récupérée.")
        return

    collage = assembler_bande(images_retenues, hauteur_cible=400)
    collage.save(FICHIER_COLLAGE, quality=92)
    print(f"\n=== COLLAGE VISUEL ENREGISTRÉ : {FICHIER_COLLAGE} ===")


if __name__ == "__main__":
    main()