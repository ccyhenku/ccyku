import streamlit as st
import requests
from bs4 import BeautifulSoup
import pandas as pd
import random
import time
import os
from collections import Counter
from datetime import datetime

# ================= 1. 核心抓取引擎 (中彩网) =================

def fetch_zhcw_data(pages=2):
    all_data = []
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    }
    try:
        for page in range(1, pages + 1):
            url = f"https://kaijiang.zhcw.com/zhcw/html/ssq/list_{page}.html"
            response = requests.get(url, headers=headers, timeout=10)
            response.encoding = 'utf-8'
            soup = BeautifulSoup(response.text, 'html.parser')
            rows = soup.find_all('tr')
            for row in rows:
                tds = row.find_all('td')
                if len(tds) >= 3:
                    date = tds[0].get_text(strip=True)
                    code = tds[1].get_text(strip=True)
                    balls_em = tds[2].find_all('em')
                    if balls_em:
                        reds = ",".join([b.get_text(strip=True) for b in balls_em[:-1]])
                        blue = balls_em[-1].get_text(strip=True)
                        all_data.append({"期号": code, "日期": date, "红球": reds, "蓝球": blue})
            time.sleep(1)
        new_df = pd.DataFrame(all_data)
        new_df.to_csv("ssq_zhcw_db.csv", index=False, encoding='utf-8-sig')
        return new_df
    except Exception as e:
        if os.path.exists("ssq_zhcw_db.csv"):
            return pd.read_csv("ssq_zhcw_db.csv")
        return None

# ================= 2. 界面样式设计 =================

st.set_page_config(page_title="双色球·决策终端", layout="wide")

st.markdown("""
<style>
    .stApp { background-color: #020617; color: #cbd5e1; }
    .neon-red { color: #f43f5e; text-shadow: 0 0 10px rgba(244, 63, 94, 0.5); font-weight: bold; }
    .ball-red { width: 35px; height: 35px; background: radial-gradient(circle at 30% 30%, #f43f5e, #881337); color: white; display: inline-flex; align-items: center; justify-content: center; border-radius: 50%; font-weight: bold; margin: 3px; font-size: 14px; }
    .ball-blue { width: 35px; height: 35px; background: radial-gradient(circle at 30% 30%, #3b82f6, #1e3a8a); color: white; display: inline-flex; align-items: center; justify-content: center; border-radius: 50%; font-weight: bold; margin: 3px; font-size: 14px; }
    .predict-card { background: #1e293b; padding: 15px; border-radius: 10px; border-left: 4px solid #f43f5e; margin-bottom: 12px; display: flex; align-items: center; }
</style>
""", unsafe_allow_html=True)

# ================= 3. 侧边栏与交互控制 =================

with st.sidebar:
    st.markdown('<h2 class="neon-red">📊 控制面板</h2>', unsafe_allow_html=True)
    depth = st.slider("分析深度 (期数)", 20, 200, 50)
    
    st.markdown("### 🚫 过滤设置")
    kill_red = st.slider("红球强杀数量", 0, 20, 12)
    # ✨ 新增：蓝球强杀功能
    kill_blue = st.slider("蓝球强杀数量", 0, 12, 4) 
    
    st.divider()
    if st.button("🚀 同步数据", use_container_width=True):
        st.session_state.ssq_data = fetch_zhcw_data(3)
        st.rerun()

if 'ssq_data' not in st.session_state:
    st.session_state.ssq_data = fetch_zhcw_data(2)

df = st.session_state.ssq_data

# ================= 4. 业务逻辑计算 =================

if df is not None:
    random.seed(datetime.now().microsecond)
    analysis_df = df.head(depth)
    
    # --- 红球计算 ---
    red_list = []
    for r in analysis_df['红球']:
        red_list.extend([int(x) for x in str(r).split(',')])
    r_counts = Counter(red_list)
    r_scores = {i: r_counts.get(i, 0) + random.random() * 0.1 for i in range(1, 34)}
    r_killed = sorted(r_scores.keys(), key=lambda x: r_scores[x])[:kill_red]
    r_stay = sorted(list(set(range(1, 34)) - set(r_killed)))

    # --- ✨ 新增：蓝球计算 ---
    blue_list = [int(b) for b in analysis_df['蓝球']]
    b_counts = Counter(blue_list)
    # 同样采用频率低+随机微扰的算法杀号
    b_scores = {i: b_counts.get(i, 0) + random.random() * 0.1 for i in range(1, 17)}
    b_killed = sorted(b_scores.keys(), key=lambda x: b_scores[x])[:kill_blue]
    b_stay = sorted(list(set(range(1, 17)) - set(b_killed)))

    # --- UI 渲染 ---
    st.markdown('<h1 class="neon-red">🏮 双色球 AI 数据决策系统</h1>', unsafe_allow_html=True)
    
    # 展示最新开奖
    latest = df.iloc[0]
    st.write(f"**数据源：中彩网** | 最近期号：{latest['期号']} | 日期：{latest['日期']}")
    r_html = "".join([f'<div class="ball-red">{x}</div>' for x in latest['红球'].split(',')])
    b_html = f'<div class="ball-blue">{latest["蓝球"]}</div>'
    st.markdown(f'<div style="background:#0f172a; padding:12px; border-radius:8px; margin-bottom:20px;">{r_html} <span style="margin:0 10px; color:#1e293b">|</span> {b_html}</div>', unsafe_allow_html=True)

    tabs = st.tabs(["✨ 精选建议", "🚫 杀号清单", "📈 趋势分析"])

    with tabs[0]:
        st.write(f"💡 池大小：红球 {len(r_stay)} 码 / 蓝球 {len(b_stay)} 码")
        if st.button("♻️ 重新生成预测方案", use_container_width=True):
            st.rerun()
            
        for i in range(1, 6):
            res_r = sorted(random.sample(r_stay, 6))
            res_b = random.choice(b_stay) # 从过滤后的蓝球池中随机选1个
            
            r_balls = "".join([f'<div class="ball-red">{n:02d}</div>' for n in res_r])
            b_ball = f'<div class="ball-blue">{res_b:02d}</div>'
            
            st.markdown(f"""
                <div class="predict-card">
                    <span style="color:#64748b; font-size:12px; min-width:60px;">方案 {i}</span>
                    <div style="display:flex;">{r_balls} <span style="margin:0 10px; color:#334155;">+</span> {b_ball}</div>
                </div>
            """, unsafe_allow_html=True)

    with tabs[1]:
        col1, col2 = st.columns(2)
        with col1:
            st.error(f"🔴 已过滤红球 ({len(r_killed)}码):")
            st.write(r_killed)
        with col2:
            st.info(f"🔵 已过滤蓝球 ({len(b_killed)}码):")
            st.write(b_killed)

    with tabs[2]:
        st.write("蓝球历史分布（低频号码已被强杀）")
        b_chart = pd.DataFrame({'蓝球': [str(x) for x in range(1,17)], '频次': [b_counts.get(i,0) for i in range(1,17)]})
        st.bar_chart(b_chart.set_index('蓝球'))
        st.dataframe(df, use_container_width=True)
else:
    st.error("数据加载失败。请检查网络。")