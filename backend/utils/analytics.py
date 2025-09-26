import pandas as pd


# условно для сравнения двух метрик в датасете, добавить приём списка таблиц, которые нужно сравнить
def compare_datasets(df1: pd.DataFrame, df2: pd.DataFrame, keys: list[str], metrics: list[str]) -> pd.DataFrame:
    merged = df1.merge(df2, on=keys, suffixes=('_left', '_right'))
    diffs = {}
    for m in metrics:
        diffs[f"{m}_diff"] = merged[f"{m}_left"] - merged[f"{m}_right"]
    return pd.concat([merged, pd.DataFrame(diffs)], axis=1)
