import sys
from pathlib import Path

import pandas as pd
import pytest

SITE = Path(__file__).resolve().parents[1] / "Projet 2" / "Site"
# En fin de liste : « site.py » ne doit pas masquer le module standard « site ».
sys.path.append(str(SITE))


def ligne(tconst, titre, annee="2000", voisins=(), affiche="/a.jpg", resume=None):
    return {
        "tconst": tconst,
        "primaryTitle": titre,
        "startYear": annee,
        "overview": resume or f"Local {tconst}",
        "tconst_neighbors": list(voisins),
        "titre_fr": titre,
        "poster_path": affiche,
    }


@pytest.fixture
def films():
    return pd.DataFrame(
        [
            ligne("tt1", "L'Enfer", "1911", ["tt2", "tt999", "tt5"]),
            ligne("tt2", "L'Enfer", "1994", ["tt1"]),
            ligne("tt3", "Amélie et la Forêt", "2001", ["tt998"]),
            ligne("tt4", "Double", "2010"),
            ligne("tt5", "Double", "2010"),
            ligne("tt6", "<b>Piège</b> *a*", "2011", ["tt3"], resume="<script>x</script>"),
        ]
    )
