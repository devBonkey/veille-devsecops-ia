import requests

# API publique découverte en observant le trafic réseau du site (pas de clé requise).
URL_API = "https://api.lesjeudis.com/api/v1/offers"
EMPLOYMENT_TYPE_ALTERNANCE = "33333333-0000-0000-0000-000000000004"
EMPLOYMENT_TYPE_STAGE = "33333333-0000-0000-0000-000000000005"
TIMEOUT = 20


def generer_recherches_lesjeudis(mots_cles):
    recherches = []
    for mot in mots_cles:
        recherches.append((f"LesJeudis Alternance - {mot}", mot, EMPLOYMENT_TYPE_ALTERNANCE, "alternance"))
        recherches.append((f"LesJeudis Stage - {mot}", mot, EMPLOYMENT_TYPE_STAGE, "stage"))
    return recherches


def recuperer_offres_lesjeudis(recherches):
    print("🗞️ Interrogation de l'API LesJeudis...")
    offres_uniques = {}
    for nom_recherche, mot, employment_type, type_offre in recherches:
        params = {"keywords": mot, "employment_type": employment_type, "page": 1, "per_page": 30}
        try:
            reponse = requests.get(URL_API, params=params, timeout=TIMEOUT)
        except requests.RequestException as e:
            print(f"   ⚠️ LesJeudis : impossible d'interroger « {nom_recherche} » ({e})")
            continue
        if reponse.status_code != 200:
            continue
        for offre in reponse.json().get("data", []):
            offre["_type_offre"] = type_offre
            offres_uniques[offre.get("id")] = offre
    return list(offres_uniques.values())
