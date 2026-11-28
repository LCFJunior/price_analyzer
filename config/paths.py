import os
import sys
from pathlib import Path


def get_application_directory() -> Path:
    """Diretório do executável ou da raiz do projeto."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[1]


def get_user_data_directory() -> Path:
    """Diretório persistente e gravável para banco e perfil do navegador."""
    base = os.getenv("LOCALAPPDATA")
    if base:
        directory = Path(base) / "PriceMonitor"
    else:
        directory = Path.home() / ".pricemonitor"
    directory.mkdir(parents=True, exist_ok=True)
    return directory
