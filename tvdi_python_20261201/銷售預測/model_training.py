"""廣告投放與銷售額預測之機器學習訓練與推論模組。

本模組負責資料載入與驗證、特徵前處理管線建立、多種迴歸模型訓練與評估、
模型存讀（joblib）以及單筆與批次銷售額預測。
"""

from pathlib import Path
from typing import Any

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

# 特徵與目標欄位常數定義
NUMERIC_COLUMNS: list[str] = ["電視廣告", "廣播廣告", "社群媒體廣告"]
CATEGORY_COLUMN: str = "網紅廣告"
FEATURE_COLUMNS: list[str] = NUMERIC_COLUMNS + [CATEGORY_COLUMN]
TARGET_COLUMN: str = "銷售額"
INFLUENCER_ORDER: list[str] = ["小於一萬", "一萬到十萬", "十萬到百萬", "大於百萬"]

# 預設資料與模型檔案路徑
DEFAULT_DATA_PATH: Path = Path(__file__).parent / "advSale.csv"
DEFAULT_MODEL_PATH: Path = Path(__file__).parent / "models" / "sales_model.joblib"


def load_sales_data(source: Any) -> pd.DataFrame:
    """載入廣告投放與銷售額 CSV 資料並進行欄位驗證。

    參數：
        source: CSV 檔案路徑（str 或 Path）或可讀取的檔案物件（例如 BytesIO）。

    回傳：
        pd.DataFrame: 經過驗證與類別順序設定後的資料表。

    例外：
        ValueError: 當資料為空、缺少必要欄位或含有遺漏值時拋出。
    """
    df = pd.read_csv(source)
    if df.empty:
        raise ValueError("CSV 資料表為空，請確認檔案內容是否正確。")

    required_columns = FEATURE_COLUMNS + [TARGET_COLUMN]
    missing_columns = [col for col in required_columns if col not in df.columns]
    if missing_columns:
        raise ValueError(f"CSV 缺少必要欄位：{', '.join(missing_columns)}")

    if df[required_columns].isna().any().any():
        raise ValueError("資料中含有遺漏值（NaN），請先清理資料後再進行分析與訓練。")

    # 若網紅等級皆屬於預設四個等級，設定有序類別以維持圖表排序
    unique_categories = set(df[CATEGORY_COLUMN].astype(str).unique())
    if unique_categories.issubset(set(INFLUENCER_ORDER)):
        df[CATEGORY_COLUMN] = pd.Categorical(
            df[CATEGORY_COLUMN],
            categories=INFLUENCER_ORDER,
            ordered=True,
        )
    else:
        df[CATEGORY_COLUMN] = df[CATEGORY_COLUMN].astype(str)

    return df


def build_preprocessor() -> ColumnTransformer:
    """建立數值與類別特徵的前處理轉換器。

    數值欄位直接保留原值，類別欄位使用獨熱編碼（OneHotEncoder），
    並於遇到未知類別時安全忽略，避免線上推論發生錯誤。

    回傳：
        ColumnTransformer: 特徵前處理管線元件。
    """
    return ColumnTransformer(
        transformers=[
            ("num", "passthrough", NUMERIC_COLUMNS),
            (
                "cat",
                OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                [CATEGORY_COLUMN],
            ),
        ]
    )


def extract_feature_table(model_pipeline: Pipeline) -> pd.DataFrame:
    """從已訓練的管線中萃取出特徵係數或特徵重要度表格。

    參數：
        model_pipeline (Pipeline): 包含前處理器與迴歸器的 scikit-learn 管線。

    回傳：
        pd.DataFrame: 包含「特徵」、「數值」、「指標類型」三欄的資料表。
    """
    preprocessor = model_pipeline.named_steps["preprocessor"]
    regressor = model_pipeline.named_steps["regressor"]

    raw_names = preprocessor.get_feature_names_out()
    clean_names = [
        name.replace("num__", "").replace("cat__", "") for name in raw_names
    ]

    if hasattr(regressor, "coef_"):
        values = [float(v) for v in regressor.coef_]
        metric_type = "迴歸係數"
    elif hasattr(regressor, "feature_importances_"):
        values = [float(v) for v in regressor.feature_importances_]
        metric_type = "特徵重要度"
    else:
        values = [0.0 for _ in clean_names]
        metric_type = "無"

    feature_df = pd.DataFrame(
        {
            "特徵": clean_names,
            "數值": values,
            "指標類型": metric_type,
        }
    )
    return feature_df.sort_values(by="數值", key=abs, ascending=False).reset_index(
        drop=True
    )


def train_and_evaluate_models(
    df: pd.DataFrame,
    test_size: float = 0.2,
    random_state: int = 42,
) -> dict[str, Any]:
    """訓練多種迴歸模型並評估測試集與交叉驗證表現。

    參數：
        df (pd.DataFrame): 經過驗證的銷售資料集。
        test_size (float): 測試集比例，預設為 0.2（20%）。
        random_state (int): 隨機種子，確保切分與結果可重現。

    回傳：
        dict[str, Any]: 包含各模型結果、最佳模型名稱、效能比較表與資料集資訊的字典。
    """
    features = df[FEATURE_COLUMNS].copy()
    # 將 Categorical 轉為字串，確保交叉驗證與推論時型別一致
    features[CATEGORY_COLUMN] = features[CATEGORY_COLUMN].astype(str)
    target = df[TARGET_COLUMN].astype(float)

    x_train, x_test, y_train, y_test = train_test_split(
        features,
        target,
        test_size=test_size,
        random_state=random_state,
    )

    candidate_estimators = {
        "線性迴歸": LinearRegression(),
        "嶺迴歸": Ridge(alpha=1.0),
        "隨機森林": RandomForestRegressor(
            n_estimators=100,
            random_state=random_state,
            n_jobs=-1,
        ),
        "梯度提升": GradientBoostingRegressor(random_state=random_state),
    }

    trained_models: dict[str, dict[str, Any]] = {}
    comparison_rows: list[dict[str, Any]] = []

    for model_name, estimator in candidate_estimators.items():
        pipeline = Pipeline(
            steps=[
                ("preprocessor", build_preprocessor()),
                ("regressor", estimator),
            ]
        )
        pipeline.fit(x_train, y_train)

        y_pred = pipeline.predict(x_test)
        r2 = float(r2_score(y_test, y_pred))
        mae = float(mean_absolute_error(y_test, y_pred))
        rmse = float(root_mean_squared_error(y_test, y_pred))
        cv_r2 = float(
            cross_val_score(pipeline, x_train, y_train, cv=5, scoring="r2").mean()
        )

        trained_models[model_name] = {
            "pipeline": pipeline,
            "r2": r2,
            "mae": mae,
            "rmse": rmse,
            "cv_r2": cv_r2,
            "y_test": [float(v) for v in y_test.tolist()],
            "y_pred": [float(v) for v in y_pred.tolist()],
            "feature_table": extract_feature_table(pipeline),
        }

        comparison_rows.append(
            {
                "模型": model_name,
                "測試集 R²": r2,
                "MAE": mae,
                "RMSE": rmse,
                "5 折交叉驗證 R²": cv_r2,
            }
        )

    comparison_df = (
        pd.DataFrame(comparison_rows)
        .sort_values(by="RMSE", ascending=True)
        .reset_index(drop=True)
    )
    best_model_name = str(comparison_df.iloc[0]["模型"])

    return {
        "models": trained_models,
        "best_model_name": best_model_name,
        "comparison_df": comparison_df,
        "train_size": len(x_train),
        "test_size": len(x_test),
        "dataset_rows": len(df),
    }


def save_model_bundle(
    bundle: dict[str, Any],
    output_path: Path = DEFAULT_MODEL_PATH,
) -> Path:
    """將訓練完成的多模型套件儲存為 joblib 檔案。

    參數：
        bundle (dict[str, Any]): 由 train_and_evaluate_models 回傳的模型套件。
        output_path (Path): 輸出檔案路徑，預設為 models/sales_model.joblib。

    回傳：
        Path: 實際儲存的檔案路徑。
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, output_path)
    return output_path


def load_model_bundle(model_path: Path = DEFAULT_MODEL_PATH) -> dict[str, Any]:
    """從磁碟載入已儲存的模型套件。

    參數：
        model_path (Path): 模型檔案路徑。

    回傳：
        dict[str, Any]: 模型與評估結果套件。
    """
    return joblib.load(Path(model_path))


def predict_sales(
    model_pipeline: Pipeline,
    tv_budget: float,
    radio_budget: float,
    social_budget: float,
    influencer_level: str,
) -> float:
    """依據單筆廣告預算與網紅等級預測銷售額。

    參數：
        model_pipeline (Pipeline): 已訓練完成的預測管線。
        tv_budget (float): 電視廣告預算。
        radio_budget (float): 廣播廣告預算。
        social_budget (float): 社群媒體廣告預算。
        influencer_level (str): 網紅廣告等級名稱。

    回傳：
        float: 模型預估的銷售額。
    """
    input_df = pd.DataFrame(
        [
            {
                "電視廣告": float(tv_budget),
                "廣播廣告": float(radio_budget),
                "社群媒體廣告": float(social_budget),
                "網紅廣告": str(influencer_level),
            }
        ]
    )
    prediction = model_pipeline.predict(input_df[FEATURE_COLUMNS])
    return float(prediction[0])


def predict_batch(model_pipeline: Pipeline, input_df: pd.DataFrame) -> pd.DataFrame:
    """對多筆廣告預算資料進行批次銷售額預測。

    參數：
        model_pipeline (Pipeline): 已訓練完成的預測管線。
        input_df (pd.DataFrame): 包含四個廣告特徵欄位的資料表。

    回傳：
        pd.DataFrame: 附加「預測銷售額」欄位的新資料表。

    例外：
        ValueError: 當輸入資料為空或缺少必要特徵欄位時拋出。
    """
    if input_df.empty:
        raise ValueError("上傳的預測資料表為空，無法執行批次預測。")

    missing_columns = [col for col in FEATURE_COLUMNS if col not in input_df.columns]
    if missing_columns:
        raise ValueError(f"批次預測資料缺少必要欄位：{', '.join(missing_columns)}")

    features = input_df[FEATURE_COLUMNS].copy()
    if features.isna().any().any():
        raise ValueError("批次預測資料含有遺漏值（NaN），請先填補後再上傳。")

    features[CATEGORY_COLUMN] = features[CATEGORY_COLUMN].astype(str)
    predictions = model_pipeline.predict(features)

    result_df = input_df.copy()
    result_df["預測銷售額"] = [round(float(val), 2) for val in predictions]
    return result_df


def main() -> None:
    """從預設資料集訓練模型、輸出評估摘要並儲存模型套件。"""
    print(f"正在載入訓練資料：{DEFAULT_DATA_PATH}")
    df = load_sales_data(DEFAULT_DATA_PATH)
    print(f"資料載入完成，共 {len(df):,} 筆資料。")

    print("正在訓練並評估 4 種迴歸模型（80/20 切分 + 5 折交叉驗證）...")
    bundle = train_and_evaluate_models(df)

    saved_path = save_model_bundle(bundle, DEFAULT_MODEL_PATH)
    print(f"\n模型已儲存至：{saved_path}")
    print(f"表現最佳模型：{bundle['best_model_name']}\n")
    print("=== 模型效能比較表 ===")
    print(bundle["comparison_df"].to_string(index=False))


if __name__ == "__main__":
    main()
