import pandas as pd
from sqlalchemy import create_engine


# добавить считывание ошибок pandas
def load_from_csv(file_path: str) -> pd.DataFrame:
    return pd.read_csv(file_path)


def load_from_excel(file_path: str) -> pd.DataFrame:
    return pd.read_excel(file_path)

# это не работает
def load_from_db(query: str, conn_string: str) -> pd.DataFrame:
    engine = create_engine(conn_string)
    with engine.connect() as conn:
        df = pd.read_sql(query, conn)
    return df


def load(file_path: str) -> pd.DataFrame:
    if file_path.endswith(".csv"):
        return load_from_csv(file_path)
    elif file_path.endswith((".xlsx", ".xls")):
        return load_from_excel(file_path)
    else:
        raise ValueError(f"Unsupported file format: {file_path}")
