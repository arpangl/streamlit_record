import streamlit as st
import pandas as pd
from datetime import datetime, timedelta, date

from src.database import Database, COLUMNS
from src.auth import get_authenticator

authenticator = get_authenticator()

# 頁面配置
st.set_page_config(
    page_title="Body Weight Tracker",
    page_icon="⚖️",
    layout="wide"
)

# 初始化資料庫
@st.cache_resource
def init_database():
    return Database()

db = init_database()

if 'authentication_status' not in st.session_state or st.session_state['authentication_status'] is None:
    authenticator.login("main")
    st.stop()



# 側邊欄導航
st.sidebar.title("📊 體重記錄系統")
page = st.sidebar.selectbox("選擇頁面", ["📈 查看記錄", "📝 新增記錄"])
authenticator.logout("登出", "sidebar")

if page == "📝 新增記錄":
    st.title("📝 新增體重記錄")
    
    # 記錄表單
    with st.form("record_form"):
        col1, col2 = st.columns(2)
        
        with col1:
            record_date = st.date_input("日期", value=date.today())
            record_time = st.time_input("時間", value=datetime.now().time())
            weight = st.number_input("體重 (kg)", min_value=20.0, max_value=300.0, value=70.0, step=0.1)
            gender = st.selectbox("性別", ["Male", "Female", "其他"], index=0)
            age = st.number_input("年齡", min_value=1, max_value=150, value=25)
            height = st.number_input("身高 (cm)", min_value=50.0, max_value=250.0, value=185.0, step=0.1)
            
        
        with col2:
            body_fat = st.number_input("體脂率 (%)", min_value=0.0, max_value=50.0, value=0.0, step=0.1)
            visceral_fat = st.number_input("內臟脂肪", min_value=0.0, max_value=30.0, value=0.0, step=0.1)
            bone_mass = st.number_input("骨量 (kg)", min_value=0.0, max_value=10.0, value=0.0, step=0.1)
            muscle_mass = st.number_input("肌肉量 (kg)", min_value=0.0, max_value=100.0, value=0.0, step=0.1)
            bmr = st.number_input("基礎代謝率 (kcal)", min_value=0, max_value=3000, value=0)
            metabolic_age = st.number_input("代謝年齡", min_value=0, max_value=80, value=0)
            intake_calories = st.number_input("攝取熱量 (kcal)", min_value=0, max_value=5000, value=0)

        submit = st.form_submit_button("📝 新增記錄", width='content')
        
        if submit:
            # 計算 BMI
            if height > 0:
                BMI = weight / ((height / 100) ** 2)
            else:
                BMI = 0.0
            
            # 合併日期和時間
            record_datetime = datetime.combine(record_date, record_time)
                
            record = {
                "datetime": record_datetime.strftime("%Y-%m-%d %H:%M:%S"),
                "gender": gender,
                "age": round(age, 0),
                "height": round(height, 1),
                "weight": round(weight, 2),
                "BMI": round(BMI, 2),
                "body_fat": round(body_fat, 2),
                "visceral_fat": round(visceral_fat, 2),
                "bone_mass": round(bone_mass, 2),
                "muscle_mass": round(muscle_mass, 2),
                "bmr": round(bmr, 2),
                "metabolic_age": round(metabolic_age, 0),
                "intake_calories": round(intake_calories, 0)
            }
            
            try:
                db.add_record(record)
                st.success("✅ 記錄新增成功！")
                st.balloons()
            except Exception as e:
                st.error(f"❌ 新增失敗：{str(e)}")

elif page == "📈 查看記錄":
    st.title("📈 查看體重記錄")
    
    # 側邊欄設定
    st.sidebar.subheader("📊 圖表設定")
    
    # 日期範圍選擇
    date_option = st.sidebar.radio(
        "選擇日期範圍",
        ["最近天數", "自訂日期範圍"]
    )
    
    if date_option == "最近天數":
        days_back = st.sidebar.slider("天數", min_value=1, max_value=365, value=30)
        data = db.get_records_by_date_range(days_back=days_back)
        start_date = None
        end_date = None
    else:
        days_back = None
        col1, col2 = st.sidebar.columns(2)
        with col1:
            start_date = st.date_input("開始日期", value=date.today() - timedelta(days=30))
        with col2:
            end_date = st.date_input("結束日期", value=date.today())
        
        if start_date <= end_date:
            data = db.get_records_by_date_range(
                start_date=start_date.strftime("%Y-%m-%d"),
                end_date=end_date.strftime("%Y-%m-%d")
            )
        else:
            st.sidebar.error("開始日期必須早於結束日期")
            data = pd.DataFrame()
    
    # 欄位選擇
    numeric_columns = [col for col in COLUMNS if col not in ["datetime", "gender"]]
    
    # 建立欄位中文翻譯對應表
    column_translation = {
        "age": "年齡",
        "height": "身高 (cm)",
        "weight": "體重 (kg)",
        "BMI": "BMI",
        "body_fat": "體脂率 (%)",
        "visceral_fat": "內臟脂肪",
        "bone_mass": "骨量 (kg)",
        "muscle_mass": "肌肉量 (kg)",
        "bmr": "基礎代謝率 (kcal)",
        "metabolic_age": "代謝年齡",
        "intake_calories": "攝取熱量 (kcal)"
    }
    
    # 顯示中文名稱供選擇
    chinese_options = [column_translation.get(col, col) for col in numeric_columns]
    selected_chinese = st.sidebar.multiselect(
        "選擇要顯示的欄位",
        chinese_options,
        default=["體重 (kg)"]
    )
    
    # 將中文選項轉換回英文欄位名
    reverse_translation = {v: k for k, v in column_translation.items()}
    selected_columns = [reverse_translation.get(chinese, chinese) for chinese in selected_chinese]
    
    if not data.empty and selected_columns:
        # 準備繪圖資料
        plot_data = db.get_records_with_columns(
            columns=selected_columns,
            days_back=days_back if date_option == "最近天數" else None,
            start_date=start_date.strftime("%Y-%m-%d") if date_option == "自訂日期範圍" else None,
            end_date=end_date.strftime("%Y-%m-%d") if date_option == "自訂日期範圍" else None
        )
        
        if not plot_data.empty:
            # 準備圖表資料
            chart_data = plot_data.set_index('datetime')[selected_columns]
            
            # 創建折線圖 - 使用 Streamlit 內建圖表
            st.subheader("📈 趨勢圖")
            st.line_chart(chart_data)
            
            # 顯示資料表 - 翻譯欄位名稱
            st.subheader("📋 詳細資料")
            
            # 建立完整的翻譯對應表（包含 datetime）
            full_translation = {
                "datetime": "記錄時間",
                "gender": "性別",
                **column_translation
            }
            
            # 重新命名欄位為中文
            display_data = plot_data.copy()
            display_data = display_data.rename(columns=full_translation)
            
            st.dataframe(display_data, use_container_width=True)
            
            # 統計資訊
            if len(selected_columns) == 1:
                col = selected_columns[0]
                if col in plot_data.columns and not plot_data[col].empty:
                    col1, col2, col3, col4 = st.columns(4)
                    with col1:
                        st.metric("最新數值", f"{plot_data[col].iloc[-1]:.1f}")
                    with col2:
                        st.metric("平均值", f"{plot_data[col].mean():.1f}")
                    with col3:
                        st.metric("最大值", f"{plot_data[col].max():.1f}")
                    with col4:
                        st.metric("最小值", f"{plot_data[col].min():.1f}")
        else:
            st.info("在選定的日期範圍內沒有找到記錄")
    else:
        if data.empty:
            st.info("沒有找到任何記錄，請先新增一些資料")
        else:
            st.info("請選擇至少一個欄位來顯示")