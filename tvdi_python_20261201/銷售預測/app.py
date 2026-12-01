"""廣告投放與銷售額分析暨機器學習預測系統（Streamlit 互動介面）。

本應用程式結合探索性資料分析（EDA）與多模型迴歸預測功能，
包含左側全域篩選條件與四大功能分頁：總覽、探索分析、銷售預測、原始資料。
"""

import io

import altair as alt
import pandas as pd
import streamlit as st

from model_training import (
    CATEGORY_COLUMN,
    DEFAULT_DATA_PATH,
    DEFAULT_MODEL_PATH,
    FEATURE_COLUMNS,
    INFLUENCER_ORDER,
    NUMERIC_COLUMNS,
    TARGET_COLUMN,
    load_model_bundle,
    load_sales_data,
    predict_batch,
    predict_sales,
    save_model_bundle,
    train_and_evaluate_models,
)

# 頁面基礎設定
st.set_page_config(
    page_title="廣告投放與銷售額分析",
    page_icon=":material/trending_up:",
    layout="wide",
)

# 數值欄位對應的英文識別碼，用於建立穩定的元件 key
SLIDER_KEYS: dict[str, str] = {
    "電視廣告": "filter_tv",
    "廣播廣告": "filter_radio",
    "社群媒體廣告": "filter_social",
}

TAB_LABELS: list[str] = [
    ":material/bar_chart: 總覽",
    ":material/search: 探索分析",
    ":material/smart_toy: 銷售預測",
    ":material/table_view: 原始資料",
]


@st.cache_data
def load_default_data(data_path_str: str) -> pd.DataFrame:
    """快取載入專案預設 CSV 資料集。"""
    return load_sales_data(data_path_str)


@st.cache_data
def load_uploaded_data(file_bytes: bytes) -> pd.DataFrame:
    """快取載入使用者上傳的 CSV 位元組資料。"""
    return load_sales_data(io.BytesIO(file_bytes))


@st.cache_resource
def get_default_model_bundle(
    model_path_str: str,
    data_path_str: str,
) -> dict:
    """載入預設預訓練模型套件；若檔案不存在則自動訓練並儲存。"""
    from pathlib import Path

    model_path = Path(model_path_str)
    if model_path.exists():
        return load_model_bundle(model_path)

    df_default = load_sales_data(data_path_str)
    bundle = train_and_evaluate_models(df_default)
    save_model_bundle(bundle, model_path)
    return bundle


@st.cache_resource
def train_uploaded_model_bundle(file_bytes: bytes) -> dict:
    """針對使用者上傳的新資料集訓練四種迴歸模型並快取結果。"""
    df_uploaded = load_sales_data(io.BytesIO(file_bytes))
    return train_and_evaluate_models(df_uploaded)


def get_influencer_options(df: pd.DataFrame) -> list[str]:
    """依資料內容取得排序後的網紅廣告等級清單。"""
    raw_categories = [str(val) for val in df[CATEGORY_COLUMN].dropna().unique()]
    ordered = [cat for cat in INFLUENCER_ORDER if cat in raw_categories]
    remaining = sorted(cat for cat in raw_categories if cat not in ordered)
    return ordered + remaining


# ==================== 側邊欄：資料來源與全域篩選條件 ====================
with st.sidebar:
    uploaded_file = st.file_uploader(
        "上傳 CSV（選填）",
        type=["csv"],
        key="upload_csv",
        help="若未上傳檔案，系統將自動載入預設的 advSale.csv。",
    )

    uploaded_bytes: bytes | None = None
    try:
        if uploaded_file is not None:
            uploaded_bytes = uploaded_file.getvalue()
            df_all = load_uploaded_data(uploaded_bytes)
        elif DEFAULT_DATA_PATH.exists():
            df_all = load_default_data(str(DEFAULT_DATA_PATH))
        else:
            st.warning(
                "找不到預設資料檔 advSale.csv，請在上方上傳 CSV 檔案。",
                title="缺少資料來源",
            )
            st.stop()
    except ValueError as err:
        st.error(str(err), title="資料格式錯誤")
        st.stop()

    st.header("篩選條件")
    influencer_options = get_influencer_options(df_all)
    selected_categories = st.multiselect(
        "網紅廣告等級",
        options=influencer_options,
        default=influencer_options,
        key="filter_influencer",
    )

    filtered_df = df_all[df_all[CATEGORY_COLUMN].astype(str).isin(selected_categories)]

    # 依三項數值廣告預算設定範圍篩選滑桿
    for col_name in NUMERIC_COLUMNS:
        min_val = float(df_all[col_name].min())
        max_val = float(df_all[col_name].max())
        if min_val < max_val:
            low_val, high_val = st.slider(
                col_name,
                min_value=min_val,
                max_value=max_val,
                value=(min_val, max_val),
                key=SLIDER_KEYS[col_name],
            )
            filtered_df = filtered_df[filtered_df[col_name].between(low_val, high_val)]

    st.caption(f"符合條件：{len(filtered_df):,} / {len(df_all):,} 筆")


# ==================== 主頁面標題與空資料防呆 ====================
st.title(":material/trending_up: 廣告投放與銷售額分析")

if filtered_df.empty:
    st.info(
        "目前篩選條件下沒有符合的資料，請在左側放寬條件後再試。",
        title="查無符合資料",
    )
    st.stop()

tab_overview, tab_explore, tab_predict, tab_raw = st.tabs(
    TAB_LABELS,
    key="main_tabs",
    on_change="rerun",
)


# ==================== 分頁 1：總覽 ====================
if tab_overview.open:
    with tab_overview:
        kpi_cols = st.columns(4)
        kpi_cols[0].metric(
            "筆數",
            f"{len(filtered_df):,}",
            border=True,
            height="stretch",
        )
        kpi_cols[1].metric(
            "平均銷售額",
            f"{filtered_df[TARGET_COLUMN].mean():,.1f}",
            border=True,
            height="stretch",
        )
        kpi_cols[2].metric(
            "最高銷售額",
            f"{filtered_df[TARGET_COLUMN].max():,.1f}",
            border=True,
            height="stretch",
        )
        kpi_cols[3].metric(
            "總銷售額",
            f"{filtered_df[TARGET_COLUMN].sum():,.0f}",
            border=True,
            height="stretch",
        )

        left_col, right_col = st.columns(2)
        with left_col:
            st.subheader("各網紅等級平均銷售額")
            grouped_df = (
                filtered_df.groupby(CATEGORY_COLUMN, observed=True)[TARGET_COLUMN]
                .mean()
                .reset_index()
            )
            grouped_df[CATEGORY_COLUMN] = grouped_df[CATEGORY_COLUMN].astype(str)
            bar_chart = (
                alt.Chart(grouped_df)
                .mark_bar()
                .encode(
                    x=alt.X(
                        f"{CATEGORY_COLUMN}:N",
                        sort=influencer_options,
                        title=None,
                    ),
                    y=alt.Y(f"{TARGET_COLUMN}:Q", title="平均銷售額"),
                    tooltip=[
                        alt.Tooltip(CATEGORY_COLUMN, title="網紅等級"),
                        alt.Tooltip(
                            f"{TARGET_COLUMN}:Q",
                            title="平均銷售額",
                            format=",.1f",
                        ),
                    ],
                )
            )
            st.altair_chart(
                bar_chart,
                alt="各網紅廣告等級平均銷售額長條圖",
            )

        with right_col:
            st.subheader("銷售額分佈")
            hist_chart = (
                alt.Chart(filtered_df)
                .mark_bar()
                .encode(
                    x=alt.X(
                        f"{TARGET_COLUMN}:Q",
                        bin=alt.Bin(maxbins=40),
                        title="銷售額",
                    ),
                    y=alt.Y("count()", title="筆數"),
                    tooltip=[alt.Tooltip("count()", title="筆數")],
                )
            )
            st.altair_chart(
                hist_chart,
                alt="篩選後銷售額分佈直方圖",
            )

        st.subheader("相關係數")
        corr_df = filtered_df[NUMERIC_COLUMNS + [TARGET_COLUMN]].corr()
        corr_styled = corr_df.style.background_gradient(
            cmap="Blues",
            vmin=0,
            vmax=1,
        )
        corr_config = {
            col: st.column_config.NumberColumn(col, format="%.2f")
            for col in corr_df.columns
        }
        st.dataframe(
            corr_styled,
            column_config=corr_config,
            alt="廣告預算與銷售額相關係數矩陣",
        )


# ==================== 分頁 2：探索分析 ====================
if tab_explore.open:
    with tab_explore:
        ctrl_col1, ctrl_col2 = st.columns([2, 1], vertical_alignment="bottom")
        with ctrl_col1:
            x_axis = (
                st.segmented_control(
                    "X 軸（廣告預算）",
                    options=NUMERIC_COLUMNS,
                    default=NUMERIC_COLUMNS[0],
                    key="explore_x_axis",
                )
                or NUMERIC_COLUMNS[0]
            )
        with ctrl_col2:
            color_by_influencer = st.toggle(
                "依網紅等級上色",
                value=True,
                key="explore_color_by",
            )

        total_filtered = len(filtered_df)
        if total_filtered > 200:
            max_sample = min(4500, total_filtered)
            default_sample = min(1000, max_sample)
            sample_n = st.slider(
                "散佈圖取樣筆數",
                min_value=200,
                max_value=max_sample,
                value=default_sample,
                key="explore_sample_n",
            )
            sample_df = filtered_df.sample(sample_n, random_state=1).copy()
        else:
            sample_df = filtered_df.copy()

        sample_df[CATEGORY_COLUMN] = sample_df[CATEGORY_COLUMN].astype(str)

        scatter_encoding: dict = {
            "x": alt.X(f"{x_axis}:Q", title=x_axis),
            "y": alt.Y(f"{TARGET_COLUMN}:Q", title="銷售額"),
            "tooltip": [
                alt.Tooltip(col, format=",.2f") for col in NUMERIC_COLUMNS
            ]
            + [
                alt.Tooltip(CATEGORY_COLUMN, title="網紅等級"),
                alt.Tooltip(TARGET_COLUMN, title="銷售額", format=",.2f"),
            ],
        }
        if color_by_influencer:
            scatter_encoding["color"] = alt.Color(
                f"{CATEGORY_COLUMN}:N",
                sort=influencer_options,
                title="網紅等級",
            )

        scatter_points = (
            alt.Chart(sample_df)
            .mark_circle(size=42, opacity=0.55)
            .encode(**scatter_encoding)
        )
        regression_line = (
            alt.Chart(sample_df)
            .transform_regression(x_axis, TARGET_COLUMN)
            .mark_line(color="#F97316", strokeWidth=2.5)
            .encode(x=f"{x_axis}:Q", y=f"{TARGET_COLUMN}:Q")
        )
        st.altair_chart(
            (scatter_points + regression_line).interactive(),
            alt=f"{x_axis}與銷售額散佈圖及迴歸趨勢線",
        )

        st.subheader("各網紅等級銷售額分佈（箱形圖）")
        box_df = filtered_df[[CATEGORY_COLUMN, TARGET_COLUMN]].copy()
        box_df[CATEGORY_COLUMN] = box_df[CATEGORY_COLUMN].astype(str)
        boxplot_chart = (
            alt.Chart(box_df)
            .mark_boxplot()
            .encode(
                x=alt.X(
                    f"{CATEGORY_COLUMN}:N",
                    sort=influencer_options,
                    title=None,
                ),
                y=alt.Y(f"{TARGET_COLUMN}:Q", title="銷售額"),
                color=alt.Color(
                    f"{CATEGORY_COLUMN}:N",
                    sort=influencer_options,
                    legend=None,
                ),
            )
        )
        st.altair_chart(
            boxplot_chart,
            alt="各網紅廣告等級銷售額箱形圖",
        )


# ==================== 分頁 3：銷售預測 ====================
if tab_predict.open:
    with tab_predict:
        if uploaded_bytes is not None:
            model_bundle = train_uploaded_model_bundle(uploaded_bytes)
        else:
            model_bundle = get_default_model_bundle(
                str(DEFAULT_MODEL_PATH),
                str(DEFAULT_DATA_PATH),
            )

        available_models = list(model_bundle["models"].keys())
        best_name = model_bundle["best_model_name"]
        selected_model_name = (
            st.segmented_control(
                "選擇預測模型",
                options=available_models,
                default=best_name,
                key="predict_model_name",
            )
            or best_name
        )

        model_info = model_bundle["models"][selected_model_name]
        active_pipeline = model_info["pipeline"]

        # 模型評估 KPI 卡片列
        metric_cols = st.columns(3)
        metric_cols[0].metric(
            "測試集 R²（決定係數）",
            f"{model_info['r2']:.4f}",
            border=True,
            height="stretch",
        )
        metric_cols[1].metric(
            "平均絕對誤差 (MAE)",
            f"{model_info['mae']:.2f}",
            border=True,
            height="stretch",
        )
        metric_cols[2].metric(
            "均方根誤差 (RMSE)",
            f"{model_info['rmse']:.2f}",
            border=True,
            height="stretch",
        )

        st.caption(
            f"資料集共 {model_bundle['dataset_rows']:,} 筆（訓練集 {model_bundle['train_size']:,} 筆／"
            f"測試集 {model_bundle['test_size']:,} 筆），依 RMSE 最低自動推薦最佳模型：**{best_name}**。"
        )

        # 單筆廣告預算即時預測區
        with st.container(border=True):
            st.subheader("單筆廣告預算預測")
            in_col1, in_col2, in_col3, in_col4 = st.columns(
                4,
                vertical_alignment="bottom",
            )
            tv_default = float(df_all["電視廣告"].median())
            radio_default = float(df_all["廣播廣告"].median())
            social_default = float(df_all["社群媒體廣告"].median())

            tv_input = in_col1.number_input(
                "電視廣告預算",
                min_value=0.0,
                max_value=500.0,
                value=tv_default,
                step=1.0,
                key="input_tv",
            )
            radio_input = in_col2.number_input(
                "廣播廣告預算",
                min_value=0.0,
                max_value=200.0,
                value=radio_default,
                step=0.5,
                key="input_radio",
            )
            social_input = in_col3.number_input(
                "社群媒體廣告預算",
                min_value=0.0,
                max_value=100.0,
                value=social_default,
                step=0.5,
                key="input_social",
            )
            default_infl_idx = 1 if len(influencer_options) > 1 else 0
            infl_input = in_col4.selectbox(
                "網紅廣告等級",
                options=influencer_options,
                index=default_infl_idx,
                key="input_influencer",
            )

            predicted_value = predict_sales(
                active_pipeline,
                tv_input,
                radio_input,
                social_input,
                infl_input,
            )
            st.success(
                f"使用 **{selected_model_name}** 推估，預期銷售額約為 **{predicted_value:,.2f}**",
                title="預測結果",
                icon=":material/payments:",
            )
            st.caption(
                "教學洞察：在此資料集中，「電視廣告」與銷售額呈高度線性正相關（相關係數 0.9995），是影響預測結果最主要的變數。"
            )

        # 展開區塊 1：四模型比較與診斷圖表
        diag_expander = st.expander(
            "模型效能比較與診斷圖表",
            key="exp_diagnostics",
            on_change="rerun",
        )
        if diag_expander.open:
            with diag_expander:
                st.markdown("**四種迴歸模型測試表現對照**")
                comparison_df = model_bundle["comparison_df"]
                st.dataframe(
                    comparison_df,
                    hide_index=True,
                    column_config={
                        "測試集 R²": st.column_config.NumberColumn(format="%.4f"),
                        "MAE": st.column_config.NumberColumn(format="%.2f"),
                        "RMSE": st.column_config.NumberColumn(format="%.2f"),
                        "5 折交叉驗證 R²": st.column_config.NumberColumn(
                            format="%.4f"
                        ),
                    },
                    alt="四種機器學習迴歸模型效能比較表",
                )

                diag_df = pd.DataFrame(
                    {
                        "實際銷售額": model_info["y_test"],
                        "預測銷售額": model_info["y_pred"],
                    }
                )
                diag_df["殘差"] = diag_df["實際銷售額"] - diag_df["預測銷售額"]

                d_col1, d_col2 = st.columns(2)
                with d_col1:
                    st.markdown("**實際值 vs. 預測值（測試集）**")
                    min_axis = float(
                        min(diag_df["實際銷售額"].min(), diag_df["預測銷售額"].min())
                    )
                    max_axis = float(
                        max(diag_df["實際銷售額"].max(), diag_df["預測銷售額"].max())
                    )
                    ref_df = pd.DataFrame(
                        {
                            "實際銷售額": [min_axis, max_axis],
                            "預測銷售額": [min_axis, max_axis],
                        }
                    )
                    actual_pred_pts = (
                        alt.Chart(diag_df)
                        .mark_circle(size=35, opacity=0.45)
                        .encode(
                            x=alt.X("實際銷售額:Q", title="實際銷售額"),
                            y=alt.Y("預測銷售額:Q", title="預測銷售額"),
                            tooltip=[
                                alt.Tooltip("實際銷售額:Q", format=",.2f"),
                                alt.Tooltip("預測銷售額:Q", format=",.2f"),
                                alt.Tooltip("殘差:Q", format=",.2f"),
                            ],
                        )
                    )
                    ideal_line = (
                        alt.Chart(ref_df)
                        .mark_line(color="#F97316", strokeDash=[5, 4])
                        .encode(x="實際銷售額:Q", y="預測銷售額:Q")
                    )
                    st.altair_chart(
                        actual_pred_pts + ideal_line,
                        alt="測試集實際銷售額與預測銷售額對照圖",
                    )

                with d_col2:
                    st.markdown("**殘差分佈圖（預測誤差檢查）**")
                    residual_pts = (
                        alt.Chart(diag_df)
                        .mark_circle(size=35, opacity=0.45)
                        .encode(
                            x=alt.X("預測銷售額:Q", title="預測銷售額"),
                            y=alt.Y("殘差:Q", title="殘差（實際 − 預測）"),
                            tooltip=[
                                alt.Tooltip("預測銷售額:Q", format=",.2f"),
                                alt.Tooltip("殘差:Q", format=",.2f"),
                            ],
                        )
                    )
                    zero_rule = (
                        alt.Chart(pd.DataFrame({"y": [0]}))
                        .mark_rule(color="#F97316", strokeDash=[5, 4])
                        .encode(y="y:Q")
                    )
                    st.altair_chart(
                        residual_pts + zero_rule,
                        alt="測試集模型殘差分佈圖",
                    )

                st.markdown("**特徵影響力檢視**")
                feat_df = model_info["feature_table"]
                feat_left, feat_right = st.columns([1, 1.4])
                with feat_left:
                    st.dataframe(
                        feat_df,
                        hide_index=True,
                        column_config={
                            "數值": st.column_config.NumberColumn(format="%.4f")
                        },
                        alt="模型特徵係數與重要度數據表",
                    )
                with feat_right:
                    feat_chart = (
                        alt.Chart(feat_df)
                        .mark_bar()
                        .encode(
                            x=alt.X("數值:Q", title=feat_df["指標類型"].iloc[0]),
                            y=alt.Y("特徵:N", sort="-x", title=None),
                            tooltip=[
                                alt.Tooltip("特徵:N"),
                                alt.Tooltip("數值:Q", format=".4f"),
                            ],
                        )
                    )
                    st.altair_chart(
                        feat_chart,
                        alt="模型特徵影響力長條圖",
                    )

        # 展開區塊 2：批次 CSV 預測
        batch_expander = st.expander(
            "批次 CSV 預測",
            key="exp_batch",
            on_change="rerun",
        )
        if batch_expander.open:
            with batch_expander:
                template_csv = (
                    df_all[FEATURE_COLUMNS]
                    .head(5)
                    .to_csv(index=False)
                    .encode("utf-8-sig")
                )
                st.download_button(
                    "下載批次預測範例範本 (CSV)",
                    data=template_csv,
                    file_name="batch_predict_template.csv",
                    mime="text/csv",
                    icon=":material/download:",
                    key="download_batch_template",
                )

                batch_file = st.file_uploader(
                    "上傳待預測 CSV（須包含電視廣告、廣播廣告、社群媒體廣告、網紅廣告四個欄位）",
                    type=["csv"],
                    key="upload_batch_csv",
                )
                if batch_file is not None:
                    try:
                        batch_input_df = pd.read_csv(io.BytesIO(batch_file.getvalue()))
                        batch_result_df = predict_batch(active_pipeline, batch_input_df)
                        st.dataframe(
                            batch_result_df,
                            hide_index=True,
                            column_config={
                                "預測銷售額": st.column_config.NumberColumn(
                                    format="%.2f"
                                )
                            },
                            alt="批次銷售預測結果資料表",
                        )
                        st.download_button(
                            "下載批次預測結果 (CSV)",
                            data=batch_result_df.to_csv(index=False).encode("utf-8-sig"),
                            file_name="sales_predictions.csv",
                            mime="text/csv",
                            icon=":material/download:",
                            key="download_batch_result",
                        )
                    except (ValueError, pd.errors.EmptyDataError) as err:
                        st.error(str(err), title="批次預測失敗")


# ==================== 分頁 4：原始資料 ====================
if tab_raw.open:
    with tab_raw:
        raw_column_config = {
            "電視廣告": st.column_config.NumberColumn(format="%.1f"),
            "廣播廣告": st.column_config.NumberColumn(format="%.2f"),
            "社群媒體廣告": st.column_config.NumberColumn(format="%.2f"),
            "銷售額": st.column_config.NumberColumn(format="%.2f"),
        }
        st.dataframe(
            filtered_df,
            hide_index=True,
            column_config=raw_column_config,
            alt="篩選後的廣告投放與銷售額原始資料",
        )
        st.download_button(
            "下載篩選後資料 (CSV)",
            data=filtered_df.to_csv(index=False).encode("utf-8-sig"),
            file_name="advSale_filtered.csv",
            mime="text/csv",
            icon=":material/download:",
            key="download_filtered_csv",
        )
