from pathlib import Path
import pandas as pd

EXPECTED_COLUMNS = [
    "Rank",
    "Name",
    "Platform",
    "Year",
    "Genre",
    "Publisher",
    "NA_Sales",
    "EU_Sales",
    "JP_Sales",
    "Other_Sales",
    "Global_Sales",
]

ALLOWED_GENRES = {
    "Action",
    "Sports",
    "Misc",
    "Role-Playing",
    "Shooter",
    "Adventure",
    "Racing",
    "Platform",
    "Simulation",
    "Fighting",
    "Strategy",
    "Puzzle",
}


def load_raw_vgsales(path: Path) -> pd.DataFrame:
    """Загружает сырой CSV и проверяет базовый контракт столбцов."""
    df = pd.read_csv(path)
    missing_cols = set(EXPECTED_COLUMNS) - set(df.columns)
    assert not missing_cols, f"В исходном файле отсутствуют столбцы: {missing_cols}"
    return df


def clean_vgsales(raw_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Выполняет последовательную очистку каталога видеоигр:
    1. Стандартизация типов и строковых пробелов.
    2. Дедупликация по бизнес-ключу (Name, Platform) с сохранением записи с максимальными продажами.
    3. Флаг пропусков Publisher и заполнение категорией 'Unknown'.
    4. Пометка выбросов продаж по правилу Тьюки (1.5 * IQR) без удаления.
    Возвращает (очищенный DataFrame, отчёт о качестве DataFrame).
    """
    df = raw_df.copy()
    n_raw = len(df)
    missing_pub_raw = int(df["Publisher"].isna().sum())
    exact_dups_raw = int(df.duplicated().sum())
    key_dups_raw = int(df.duplicated(subset=["Name", "Platform"]).sum())

    # 1. Приведение типов и очистка лишних пробелов в строках
    for col in ["Name", "Platform", "Genre", "Publisher"]:
        df[col] = df[col].where(df[col].isna(), df[col].astype(str).str.strip())

    df["Year"] = pd.to_numeric(df["Year"], errors="coerce").astype("Int64")

    # 2. Обработка пропусков в Publisher (до дедупликации сохраняем флаг)
    df["Publisher_missing"] = df["Publisher"].isna().astype(int)
    df["Publisher"] = df["Publisher"].fillna("Unknown")

    # 3. Удаление дубликатов по ключу (Name, Platform) — оставляем релиз с максимальными продажами
    df = df.sort_values(["Global_Sales", "Rank"], ascending=[False, True])
    df = df.drop_duplicates(subset=["Name", "Platform"], keep="first").copy()
    df = df.sort_values("Rank").reset_index(drop=True)

    # 4. Пометка выбросов по правилу Тьюки (1.5 * IQR) для Global_Sales
    q1 = float(df["Global_Sales"].quantile(0.25))
    q3 = float(df["Global_Sales"].quantile(0.75))
    iqr = q3 - q1
    upper_fence = q3 + 1.5 * iqr
    df["Sales_iqr_outlier"] = (df["Global_Sales"] > upper_fence).astype(int)

    # 5. Контрактные проверки (Data Tests из Лекции 12)
    assert df["Publisher"].isna().sum() == 0, "Остались пропуски в Publisher"
    assert df["Year"].isna().sum() == 0, "Остались пропуски в Year"
    assert df.duplicated(subset=["Name", "Platform"]).sum() == 0, "Ключ (Name, Platform) не уникален"
    assert set(df["Genre"].unique()) <= ALLOWED_GENRES, "Обнаружены неожиданные жанры"
    assert (df["Global_Sales"] > 0).all(), "Обнаружены нулевые или отрицательные продажи"

    # Сводная таблица качества данных (до / после)
    quality_rows = [
        {"metric": "rows_raw", "value": n_raw, "note": "Исходное число строк в data/raw/vgsales.csv"},
        {"metric": "rows_clean", "value": len(df), "note": "Число строк после дедупликации по (Name, Platform)"},
        {"metric": "exact_duplicates_raw", "value": exact_dups_raw, "note": "Полные дубликаты строк в сыром файле"},
        {"metric": "key_duplicates_removed", "value": key_dups_raw, "note": "Удалено дубликатов по паре (Name, Platform)"},
        {"metric": "publisher_missing_filled", "value": missing_pub_raw, "note": "Пропуски Publisher заполнены 'Unknown' с флагом"},
        {"metric": "sales_q1_musd", "value": round(q1, 4), "note": "25-й перцентиль Global_Sales (млн копий)"},
        {"metric": "sales_median_musd", "value": round(float(df["Global_Sales"].median()), 4), "note": "Медиана Global_Sales (млн копий)"},
        {"metric": "sales_q3_musd", "value": round(q3, 4), "note": "75-й перцентиль Global_Sales (млн копий)"},
        {"metric": "sales_iqr_upper_fence", "value": round(upper_fence, 4), "note": "Верхняя граница Тьюки Q3 + 1.5*IQR"},
        {"metric": "sales_iqr_outliers_count", "value": int(df["Sales_iqr_outlier"].sum()), "note": "Число игр-выбросов (оставлены в данных)"},
    ]
    quality_df = pd.DataFrame(quality_rows)
    return df, quality_df