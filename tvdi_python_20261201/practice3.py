import streamlit as st


st.set_page_config(
    page_title="你的名字｜個人作品集",
    page_icon=":material/person:",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.caption("個人作品集  /  PORTFOLIO")
st.title("把想法，做成有溫度的體驗。")
st.write("你好，我是 **你的名字**。我喜歡觀察生活，並用設計與程式，讓點子慢慢成形。")

intro, details = st.columns([1.7, 1], gap="large")

with intro:
    with st.container(border=True):
        st.subheader("設計 × 開發學習者")
        st.write(
            "這裡是我的作品與練習紀錄。從理解需求、整理資訊，到打造清楚好用的介面，"
            "我享受把複雜事情變簡單的過程。"
        )
        st.caption("目前開放：作品交流・實習機會・合作邀約")

with details:
    with st.container(border=True):
        st.caption("ABOUT THIS PAGE")
        st.markdown("### 用好奇心開始，\n### 用細節完成。")
        st.write("以使用者為中心，持續探索更貼近日常的數位體驗。")

st.space("large")
st.header("精選作品", anchor=False)
st.caption("以下為作品集版型示範，可替換成你自己的專案與成果。")

projects = [
    (
        "01  /  UX・UI",
        "城市散步指南",
        "重新整理城市探索流程，讓人更容易找到喜歡的街區與小店。",
        "使用者研究　·　介面設計　·　原型",
    ),
    (
        "02  /  PRODUCT",
        "日常記帳提案",
        "以更直覺的分類與回饋，陪伴使用者建立輕鬆記帳的習慣。",
        "產品思考　·　資訊架構　·　視覺設計",
    ),
    (
        "03  /  BRAND",
        "山海選物品牌",
        "為在地選物規劃清晰的品牌視覺，呈現商品背後的故事。",
        "品牌識別　·　內容設計　·　網頁概念",
    ),
]

project_columns = st.columns(3, gap="medium")
for column, (category, title, description, skills) in zip(project_columns, projects):
    with column:
        with st.container(border=True):
            st.caption(category)
            st.subheader(title)
            st.write(description)
            st.caption(skills)

st.space("large")
about, contact = st.columns([1.4, 1], gap="large")

with about:
    st.header("關於我", anchor=False)
    st.write(
        "我相信好的作品，來自仔細聆聽與不斷嘗試。"
        "目前持續累積設計與 Python 開發經驗，也樂於和不同領域的人一起解決問題。"
    )
    st.markdown("**關注領域**　產品設計　·　使用者體驗　·　Python")

with contact:
    with st.container(border=True):
        st.subheader("一起做點有趣的事？")
        st.write("歡迎交流想法、分享回饋，或聊聊合作機會。")
        st.link_button("寄信給我", "mailto:hello@example.com")
        st.caption("示範信箱 hello@example.com，請換成你的聯絡信箱。")

st.space("large")
st.caption("© 2026 你的名字　・　用心整理每一次學習與創作")
