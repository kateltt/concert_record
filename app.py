import streamlit as st
import pandas as pd
import os
import re
import time
import base64
from datetime import datetime

# 設定網頁標題同版面
st.set_page_config(page_title="追星紀錄", page_icon="🎫", layout="wide")

COLUMNS = ["日期", "演出者", "演唱會名稱", "地點", "票價", "座位", "當日感受", "YouTube連結", "海報檔案"]

# ── 1. 用戶名稱識別區（各自獨立儲存紀錄） ──
st.sidebar.header("👤 用戶空間")
raw_user = st.sidebar.text_input(
    "輸入你嘅專屬名稱 / 代號",
    placeholder="例如：ting 或 friend123",
    help="每個名稱會有自己獨立嘅演唱會紀錄同海報資料夾"
)

if not raw_user.strip():
    st.title("🎫 追星紀錄")
    st.info("👈 請先喺左邊側邊欄輸入你嘅**專屬名稱／代號**，即可開始使用屬於你嘅個人紀錄簿！")
    st.caption("小貼士：唔同名稱嘅紀錄同海報會分開儲存；建議用一個唔易撞名嘅代號（英文、數字或中文都可以）。")
    st.stop()

# 清理檔名，避免特殊符號導致錯誤
safe_user = re.sub(r'[^\w\-]', '_', raw_user.strip().lower())
CSV_FILE = f"concerts_{safe_user}.csv"
POSTER_DIR = f"posters_{safe_user}"
os.makedirs(POSTER_DIR, exist_ok=True)

st.sidebar.success(f"目前空間：**{raw_user.strip()}**")

# ── 2. 個人化設定區（背景圖 ＋ 背景歌） ──
with st.sidebar.expander("🎨 個人化設定（背景圖 / 歌）"):
    bg_file = st.file_uploader("上傳背景圖片", type=["jpg", "jpeg", "png", "webp"], key="bg_uploader")
    if bg_file is not None:
        bg_base64 = base64.b64encode(bg_file.getvalue()).decode()
        st.session_state["custom_bg"] = bg_base64
    if st.button("重設預設背景"):
        st.session_state["custom_bg"] = None

    default_bgm = st.session_state.get("custom_bgm", "")
    bgm_url = st.text_input("YouTube 背景歌連結", value=default_bgm, placeholder="https://www.youtube.com/watch?v=...")
    st.session_state["custom_bgm"] = bgm_url

# 套用自訂背景圖片（加淡白色遮罩等啲字睇得清）
if st.session_state.get("custom_bg"):
    st.markdown(
        f"""
        <style>
        .stApp {{
            background-image: linear-gradient(rgba(255, 255, 255, 0.80), rgba(255, 255, 255, 0.80)),
                              url("data:image/png;base64,{st.session_state['custom_bg']}");
            background-size: cover;
            background-attachment: fixed;
            background-position: center;
        }}
        </style>
        """,
        unsafe_allow_html=True
    )

# 如果有填寫 YouTube 背景歌，喺側邊欄顯示播放器
if st.session_state.get("custom_bgm") and "http" in st.session_state["custom_bgm"]:
    with st.sidebar:
        st.caption("🎵 背景音樂")
        st.video(st.session_state["custom_bgm"])

# ── 3. 讀寫資料函式 ──
def load_data():
    if os.path.exists(CSV_FILE):
        df = pd.read_csv(CSV_FILE)
        for col in COLUMNS:
            if col not in df.columns:
                df[col] = ""
        return df
    else:
        return pd.DataFrame(columns=COLUMNS)

def save_data(df):
    df.to_csv(CSV_FILE, index=False, encoding="utf-8-sig")

def save_poster(uploaded_file, date_str):
    ext = os.path.splitext(uploaded_file.name)[1]
    filename = f"{date_str}_{int(time.time())}{ext}"
    poster_path = os.path.join(POSTER_DIR, filename)
    with open(poster_path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    return poster_path

df = load_data()

st.title(f"🎫 {raw_user.strip()} 的追星紀錄")

# ── 4. 側邊欄：新增演唱會紀錄表單 ──
st.sidebar.divider()
st.sidebar.header("➕ 新增紀錄")
with st.sidebar.form("add_form", clear_on_submit=True):
    date = st.date_input("日期")
    artist = st.text_input("演出者", placeholder="例如：KYUHYUN")
    title = st.text_input("演唱會名稱", placeholder="例如：COLORS")
    venue = st.text_input("地點", placeholder="例如：Jangchung Arena, Seoul")
    price = st.number_input("票價 (HK$)", min_value=0, step=10)
    seat = st.text_input("座位", placeholder="例如：5th row")
    poster_file = st.file_uploader("上傳海報圖片 (選填)", type=["jpg", "jpeg", "png", "webp"])
    notes = st.text_area("當日感受 / 後記", placeholder="記錄嗰日最難忘嘅畫面...")
    youtube = st.text_input("YouTube 影片連結 (選填)", placeholder="https://www.youtube.com/watch?v=...")
    
    submitted = st.form_submit_button("儲存紀錄")
    if submitted:
        if artist and title:
            poster_path = save_poster(poster_file, str(date)) if poster_file is not None else ""
            new_row = pd.DataFrame([{
                "日期": str(date),
                "演出者": artist,
                "演唱會名稱": title,
                "地點": venue,
                "票價": price,
                "座位": seat,
                "當日感受": notes,
                "YouTube連結": youtube,
                "海報檔案": poster_path
            }])
            df = pd.concat([df, new_row], ignore_index=True)
            save_data(df)
            st.sidebar.success("成功新增紀錄！")
            st.rerun()
        else:
            st.sidebar.error("請最少填寫「演出者」同「演唱會名稱」")

# ── 5. 主畫面：數據統計 ──
col1, col2 = st.columns(2)
with col1:
    st.metric("總觀看場數", f"{len(df)} 場")
with col2:
    total_spent = df["票價"].sum() if not df.empty else 0
    st.metric("總花費", f"HK$ {total_spent:,.0f}")

st.divider()

# ── 6. 分頁：海報牆 / 紀錄明細 / 統計排行 / 原始表格 ──
tab1, tab2, tab3, tab4 = st.tabs(["🖼️ 海報牆", "📝 紀錄明細 (可修改/刪除)", "📊 統計排行", "🗂️ 原始表格"])

with tab1:
    if df.empty:
        st.info("暫時未有紀錄，喺左邊新增第一場演唱會啦！")
    else:
        sorted_df = df.sort_values(by="日期", ascending=False).reset_index(drop=True)
        cols = st.columns(4)
        for i, row in sorted_df.iterrows():
            with cols[i % 4]:
                poster_path = str(row["海報檔案"]) if pd.notna(row["海報檔案"]) else ""
                if poster_path and os.path.exists(poster_path):
                    st.image(poster_path, use_container_width=True)
                else:
                    st.info("🎫 暫無海報")
                st.markdown(f"**{row['演出者']}**")
                st.caption(f"{row['演唱會名稱']}\n\n📅 {row['日期']} ｜ HK$ {row['票價']:,.0f}")

with tab2:
    if df.empty:
        st.info("暫時未有紀錄，喺左邊新增第一場演唱會啦！")
    else:
        for idx, row in df.sort_values(by="日期", ascending=False).iterrows():
            with st.expander(f"📅 {row['日期']} ｜ {row['演出者']} - {row['演唱會名稱']} (HK$ {row['票價']:,.0f})"):
                c1, c2 = st.columns([1, 2])
                with c1:
                    poster_path = str(row["海報檔案"]) if pd.notna(row["海報檔案"]) else ""
                    if poster_path and os.path.exists(poster_path):
                        st.image(poster_path, use_container_width=True)
                    else:
                        st.caption("（未上傳海報）")
                with c2:
                    st.write(f"**地點：** {row['地點']}")
                    st.write(f"**座位：** {row['座位']}")
                    if pd.notna(row['當日感受']) and str(row['當日感受']).strip() != "":
                        st.write(f"**當日感受：**\n{row['當日感受']}")
                    if pd.notna(row['YouTube連結']) and "http" in str(row['YouTube連結']):
                        st.video(str(row['YouTube連結']))

                st.divider()
                if st.checkbox("✏️ 編輯或刪除此紀錄", key=f"toggle_edit_{idx}"):
                    with st.form(f"edit_form_{idx}"):
                        try:
                            default_date = datetime.strptime(str(row["日期"]), "%Y-%m-%d").date()
                        except Exception:
                            default_date = datetime.today().date()
                        
                        new_date = st.date_input("日期", value=default_date)
                        new_artist = st.text_input("演出者", value=str(row["演出者"]) if pd.notna(row["演出者"]) else "")
                        new_title = st.text_input("演唱會名稱", value=str(row["演唱會名稱"]) if pd.notna(row["演唱會名稱"]) else "")
                        new_venue = st.text_input("地點", value=str(row["地點"]) if pd.notna(row["地點"]) else "")
                        new_price = st.number_input("票價 (HK$)", min_value=0, step=10, value=int(row["票價"]) if pd.notna(row["票價"]) else 0)
                        new_seat = st.text_input("座位", value=str(row["座位"]) if pd.notna(row["座位"]) else "")
                        new_notes = st.text_area("當日感受 / 後記", value=str(row["當日感受"]) if pd.notna(row["當日感受"]) else "")
                        new_youtube = st.text_input("YouTube 影片連結", value=str(row["YouTube連結"]) if pd.notna(row["YouTube連結"]) else "")
                        new_poster = st.file_uploader("更換海報圖片 (唔揀就保留原圖)", type=["jpg", "jpeg", "png", "webp"], key=f"poster_{idx}")

                        btn_col1, btn_col2 = st.columns(2)
                        with btn_col1:
                            save_edit = st.form_submit_button("💾 儲存修改", use_container_width=True)
                        with btn_col2:
                            delete_rec = st.form_submit_button("🗑️ 刪除此紀錄", use_container_width=True)

                        if save_edit:
                            updated_poster = save_poster(new_poster, str(new_date)) if new_poster is not None else (str(row["海報檔案"]) if pd.notna(row["海報檔案"]) else "")
                            df.loc[idx, "日期"] = str(new_date)
                            df.loc[idx, "演出者"] = new_artist
                            df.loc[idx, "演唱會名稱"] = new_title
                            df.loc[idx, "地點"] = new_venue
                            df.loc[idx, "票價"] = new_price
                            df.loc[idx, "座位"] = new_seat
                            df.loc[idx, "當日感受"] = new_notes
                            df.loc[idx, "YouTube連結"] = new_youtube
                            df.loc[idx, "海報檔案"] = updated_poster
                            save_data(df)
                            st.success("已更新紀錄！")
                            st.rerun()

                        if delete_rec:
                            df = df.drop(idx).reset_index(drop=True)
                            save_data(df)
                            st.warning("已刪除紀錄！")
                            st.rerun()

with tab3:
    if not df.empty:
        st.subheader("演出者觀看場數")
        artist_counts = df["演出者"].value_counts()
        st.bar_chart(artist_counts)
    else:
        st.info("有紀錄之後就會顯示圖表。")

with tab4:
    st.dataframe(df, use_container_width=True)
