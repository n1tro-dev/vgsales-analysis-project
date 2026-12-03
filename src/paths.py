from pathlib import Path

# Корень проекта (на один уровень выше папки src/)
ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"

REPORTS_DIR = ROOT / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"

RAW_VGSALES_PATH = RAW_DIR / "vgsales.csv"
CLEAN_VGSALES_PATH = PROCESSED_DIR / "vgsales_clean.csv"
QUALITY_REPORT_PATH = PROCESSED_DIR / "quality_report.csv"
PIVOT_PATH = PROCESSED_DIR / "pivot_genre_era.csv"
SUMMARY_MD_PATH = REPORTS_DIR / "summary.md"


def ensure_output_dirs() -> None:
    """Создаёт выходные директории, если они ещё не существуют."""
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)