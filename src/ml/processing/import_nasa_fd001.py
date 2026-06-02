import pandas as pd

columns = (
    ["unit_number", "cycle_number"]
    + [f"operational_setting_{i}" for i in range(1, 4)]
    + [f"sensor_{i}" for i in range(1, 22)]
)

train_path = "data/raw/train_FD001.txt"
test_path = "data/raw/test_FD001.txt"
rul_path = "data/raw/RUL_FD001.txt"


def load_fd001_file(path: str) -> pd.DataFrame:
    return pd.read_csv(
        path,
        sep=r"\s+",
        header=None,
        names=columns,
    )


def load_rul_file(path: str) -> pd.DataFrame:
    rul_df = pd.read_csv(path, header=None, names=["last_cycle_rul"])
    rul_df["unit_number"] = range(1, len(rul_df) + 1)
    return rul_df


def prepare_train_df(train_df: pd.DataFrame) -> pd.DataFrame:
    prepared_df = train_df.copy()
    max_cycles = prepared_df.groupby("unit_number")["cycle_number"].transform("max")
    prepared_df["target_rul"] = max_cycles - prepared_df["cycle_number"]
    prepared_df["dataset_partition"] = "train"
    prepared_df["source_dataset"] = "FD001"
    return prepared_df


def prepare_test_df(test_df: pd.DataFrame, rul_df: pd.DataFrame) -> pd.DataFrame:
    prepared_df = test_df.copy()
    prepared_df["last_observed_cycle"] = prepared_df.groupby("unit_number")["cycle_number"].transform("max")
    prepared_df = prepared_df.merge(rul_df, on="unit_number", how="left")
    prepared_df["target_rul"] = (
        prepared_df["last_cycle_rul"] + prepared_df["last_observed_cycle"] - prepared_df["cycle_number"]
    )
    prepared_df = prepared_df.drop(columns=["last_observed_cycle", "last_cycle_rul"])
    prepared_df["dataset_partition"] = "test"
    prepared_df["source_dataset"] = "FD001"
    return prepared_df


def load_fd001_dataset() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    train_df = load_fd001_file(train_path)
    test_df = load_fd001_file(test_path)
    rul_df = load_rul_file(rul_path)

    prepared_train_df = prepare_train_df(train_df)
    prepared_test_df = prepare_test_df(test_df, rul_df)
    full_df = pd.concat([prepared_train_df, prepared_test_df], ignore_index=True)

    return prepared_train_df, prepared_test_df, full_df

# ВАЖНО: тут пока unit_number не заменён на aggregate_id.
# Если в telemetry_records нужен aggregate_id, надо сначала создать агрегаты-двигатели
# и связать NASA unit_number с aggregates.source_unit_number.


if __name__ == "__main__":
    _, _, full_df = load_fd001_dataset()
    print(full_df.head())
    print(full_df.shape)
