"""廣告投放與銷售額預測系統之單元測試與 Streamlit 介面測試。"""

import re
import sys
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

PROJECT_DIR = Path(__file__).resolve().parents[1]
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

import model_training  # noqa: E402


# ==================== model_training.py 單元測試 ====================
def test_load_sales_data_success() -> None:
    """驗證預設 advSale.csv 載入筆數、欄位與無遺漏值。"""
    df = model_training.load_sales_data(model_training.DEFAULT_DATA_PATH)
    assert len(df) == 4500
    expected_cols = model_training.FEATURE_COLUMNS + [model_training.TARGET_COLUMN]
    assert list(df.columns) == expected_cols
    assert not df.isna().any().any()


def test_load_sales_data_missing_columns_raises(tmp_path: Path) -> None:
    """驗證缺少必要欄位時應拋出 ValueError。"""
    bad_csv = tmp_path / "bad.csv"
    pd.DataFrame({"電視廣告": [10.0, 20.0], "銷售額": [35.0, 70.0]}).to_csv(
        bad_csv, index=False
    )
    with pytest.raises(ValueError, match="缺少必要欄位"):
        model_training.load_sales_data(bad_csv)


def test_train_and_evaluate_models_quality() -> None:
    """驗證四種迴歸模型皆完成訓練且最佳模型指標達標。"""
    df = model_training.load_sales_data(model_training.DEFAULT_DATA_PATH)
    bundle = model_training.train_and_evaluate_models(df)

    assert len(bundle["models"]) == 4
    assert len(bundle["comparison_df"]) == 4
    best_name = bundle["best_model_name"]
    best_metrics = bundle["models"][best_name]
    assert best_metrics["r2"] > 0.99
    assert best_metrics["mae"] < 3.0


def test_save_and_load_model_bundle_roundtrip(tmp_path: Path) -> None:
    """驗證模型儲存後重新載入，單筆預測結果應完全一致。"""
    df = model_training.load_sales_data(model_training.DEFAULT_DATA_PATH)
    bundle = model_training.train_and_evaluate_models(df)
    best_pipe = bundle["models"][bundle["best_model_name"]]["pipeline"]

    pred_before = model_training.predict_sales(
        best_pipe, 50.0, 15.0, 3.0, "一萬到十萬"
    )
    saved_file = model_training.save_model_bundle(bundle, tmp_path / "test.joblib")
    loaded_bundle = model_training.load_model_bundle(saved_file)
    loaded_pipe = loaded_bundle["models"][loaded_bundle["best_model_name"]]["pipeline"]
    pred_after = model_training.predict_sales(
        loaded_pipe, 50.0, 15.0, 3.0, "一萬到十萬"
    )

    assert pred_before == pytest.approx(pred_after, rel=1e-9)


def test_predict_sales_monotonic_with_tv() -> None:
    """驗證增加電視廣告預算時，預測銷售額應同步上升。"""
    bundle = model_training.load_model_bundle(model_training.DEFAULT_MODEL_PATH)
    pipe = bundle["models"][bundle["best_model_name"]]["pipeline"]

    low_tv_pred = model_training.predict_sales(pipe, 20.0, 15.0, 3.0, "一萬到十萬")
    high_tv_pred = model_training.predict_sales(pipe, 80.0, 15.0, 3.0, "一萬到十萬")
    assert high_tv_pred > low_tv_pred + 150.0


def test_predict_batch_adds_prediction_column_and_validates() -> None:
    """驗證批次預測會新增預測欄位，且缺少欄位時會拋出 ValueError。"""
    bundle = model_training.load_model_bundle(model_training.DEFAULT_MODEL_PATH)
    pipe = bundle["models"][bundle["best_model_name"]]["pipeline"]

    sample_df = pd.DataFrame(
        [
            {
                "電視廣告": 50.0,
                "廣播廣告": 15.0,
                "社群媒體廣告": 3.0,
                "網紅廣告": "一萬到十萬",
            },
            {
                "電視廣告": 90.0,
                "廣播廣告": 25.0,
                "社群媒體廣告": 5.0,
                "網紅廣告": "大於百萬",
            },
        ]
    )
    result_df = model_training.predict_batch(pipe, sample_df)
    assert "預測銷售額" in result_df.columns
    assert len(result_df) == 2
    assert result_df["預測銷售額"].iloc[1] > result_df["預測銷售額"].iloc[0]

    with pytest.raises(ValueError, match="缺少必要欄位"):
        model_training.predict_batch(pipe, sample_df.drop(columns=["電視廣告"]))


# ==================== app.py Streamlit AppTest 測試 ====================
def test_app_initial_render_overview_kpis() -> None:
    """驗證 app.py 初次啟動零例外，且總覽 KPI 數值符合資料統計。"""
    at = AppTest.from_file(str(PROJECT_DIR / "app.py"), default_timeout=20).run()
    assert not at.exception
    assert len(at.metric) == 4
    assert at.metric[0].value == "4,500"
    assert at.metric[1].value == "192.6"
    assert at.metric[2].value == "364.1"
    assert at.metric[3].value == "866,675"


def test_app_sidebar_filter_updates_count() -> None:
    """驗證側邊欄篩選單一網紅等級後，筆數正確更新為 1,118 筆。"""
    at = AppTest.from_file(str(PROJECT_DIR / "app.py"), default_timeout=20).run()
    at.multiselect(key="filter_influencer").set_value(["小於一萬"]).run()
    assert not at.exception
    assert at.metric[0].value == "1,118"


def test_app_predict_tab_updates_prediction() -> None:
    """驗證切換至銷售預測分頁後，調整電視廣告預算會讓預測結果上升。"""
    at = AppTest.from_file(str(PROJECT_DIR / "app.py"), default_timeout=20).run()
    at.session_state["main_tabs"] = ":material/smart_toy: 銷售預測"
    at.run()
    assert not at.exception

    at.number_input(key="input_tv").set_value(20.0).run()
    assert not at.exception
    low_msg = at.success[0].value

    at.number_input(key="input_tv").set_value(80.0).run()
    assert not at.exception
    high_msg = at.success[0].value

    low_match = re.search(r"\*\*([\d,]+\.\d+)\*\*", low_msg)
    high_match = re.search(r"\*\*([\d,]+\.\d+)\*\*", high_msg)
    assert low_match is not None and high_match is not None
    low_val = float(low_match.group(1).replace(",", ""))
    high_val = float(high_match.group(1).replace(",", ""))
    assert high_val > low_val + 150.0
