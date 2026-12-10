import urllib.parse

from ..core.config import MOTS_CLES
from ..core.constantes import LOCALISATION

# Paramètres HelloWork (relevés dans l'URL de recherche du site) : c = type de contrat, st = tri
# (relevance / date), ray = rayon en km autour de la localité (ou « all »).
SOURCES_TEMPLATES = [
    {
        "nom": "HelloWork - Nancy & Alentours",
        "url_template": "https://www.hellowork.com/fr-fr/emploi/recherche.html?k={mot}&l={loc}&ray=20&c=Alternance&st=date",
        "aimant_css": 'a[href*="/emplois/"]',
        "domaine": "https://www.hellowork.com",
    },
    {
        "nom": "HelloWork - Full Remote",
        "url_template": "https://www.hellowork.com/fr-fr/emploi/recherche.html?k={mot}&ray=all&mode_travail=full_remote&c=Alternance&st=date",
        "aimant_css": 'a[href*="/emplois/"]',
        "domaine": "https://www.hellowork.com",
    },
    {
        "nom": "HelloWork - France entière",
        "url_template": "https://www.hellowork.com/fr-fr/emploi/recherche.html?k={mot}&ray=all&c=Alternance&st=date",
        "aimant_css": 'a[href*="/emplois/"]',
        "domaine": "https://www.hellowork.com",
    },
]

SOURCES_TEMPLATES_STAGE = [
    {
        "nom": "HelloWork Stage - Nancy & Alentours",
        "url_template": "https://www.hellowork.com/fr-fr/emploi/recherche.html?k={mot}&l={loc}&ray=20&c=Stage&st=date",
        "aimant_css": 'a[href*="/emplois/"]',
        "domaine": "https://www.hellowork.com",
    },
    {
        "nom": "HelloWork Stage - Full Remote",
        "url_template": "https://www.hellowork.com/fr-fr/emploi/recherche.html?k={mot}&ray=all&mode_travail=full_remote&c=Stage&st=date",
        "aimant_css": 'a[href*="/emplois/"]',
        "domaine": "https://www.hellowork.com",
    },
    {
        "nom": "HelloWork Stage - France entière",
        "url_template": "https://www.hellowork.com/fr-fr/emploi/recherche.html?k={mot}&ray=all&c=Stage&st=date",
        "aimant_css": 'a[href*="/emplois/"]',
        "domaine": "https://www.hellowork.com",
    },
]


def generer_sources_scraping(mots_cles, localisation, templates=SOURCES_TEMPLATES):
    loc_encodee = urllib.parse.quote_plus(localisation)
    sources_finales = []
    for template in templates:
        for mot in mots_cles:
            mot_pour_url = urllib.parse.quote_plus(mot)
            sources_finales.append({
                "nom": f"{template['nom']} - {mot}",
                "site": template["nom"],
                "url": template["url_template"].format(mot=mot_pour_url, loc=loc_encodee),
                "aimant_css": template["aimant_css"],
                "domaine": template["domaine"],
            })
    return sources_finales


SOURCES_RECHERCHE = generer_sources_scraping(MOTS_CLES, LOCALISATION)
SOURCES_RECHERCHE_STAGE = generer_sources_scraping(MOTS_CLES, LOCALISATION, SOURCES_TEMPLATES_STAGE)
