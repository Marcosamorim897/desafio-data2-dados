"""Baixa o dataset oficial do IMLS (fonte primária do Kaggle imls/museum-directory).

O Kaggle exige autenticacao (kaggle.json) para download via API, o que inviabiliza
a reproducibilidade automatica do projeto. O dataset "Museums, Aquariums, and Zoos"
publicado pela organizacao IMLS no Kaggle e uma redistribuicao do "Museum Data Files"
(MDF), disponibilizado publicamente e sem autenticacao pelo proprio orgao federal
(Institute of Museum and Library Services). Por isso, este script busca os dados
diretamente na fonte primaria, garantindo reprodutibilidade total do ambiente.

Fonte oficial: https://www.imls.gov/research-evaluation/data/museum-data-files
"""
import io
import zipfile
from pathlib import Path
from urllib.request import urlopen

RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"
ZIP_URL = "https://www.imls.gov/sites/default/files/2018_csv_museum_data_files.zip"
DOC_URL = "https://www.imls.gov/sites/default/files/museum_data_file_documentation_and_users_guide.pdf"


def download_dataset(force: bool = False) -> Path:
    """Baixa e extrai o Museum Data Files (2018) do IMLS para data/raw/."""
    extract_dir = RAW_DIR / "museum_data_files_2018"
    if extract_dir.exists() and not force:
        print(f"Dataset ja existe em {extract_dir}, pulando download.")
        return extract_dir

    RAW_DIR.mkdir(parents=True, exist_ok=True)

    print(f"Baixando {ZIP_URL} ...")
    with urlopen(ZIP_URL) as response:
        zip_bytes = response.read()

    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
        zf.extractall(extract_dir)
    print(f"Dataset extraido em {extract_dir}")

    doc_path = RAW_DIR / "museum_data_file_documentation.pdf"
    if not doc_path.exists() or force:
        print(f"Baixando documentacao oficial {DOC_URL} ...")
        with urlopen(DOC_URL) as response:
            doc_path.write_bytes(response.read())

    return extract_dir


if __name__ == "__main__":
    download_dataset()
