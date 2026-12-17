"""Streamlit 首頁：僅供環境驗收，不含交易功能或實驗數據。"""
import streamlit as st

st.set_page_config(page_title="Investor Agent Simulation", page_icon="📈", layout="wide")
st.title("Investor Agent Simulation｜投資者代理模擬")
st.caption("國立中正大學專題 × 生成式 AI 投資行為研究")
st.info("目前是專案初始化頁面。真實資料、LLM Agent、交易引擎與研究實驗尚未完成。")
st.subheader("第一版研究範圍")
st.write("15 位 Agent、3 檔上市標的（2330、0050、0056）、歷史市場情境與投資行為比較。")
st.subheader("接下來")
st.markdown("1. 驗收歷史行情與公司行動資料\n2. 建立交易引擎及單元測試\n3. 串接一位 LLM Agent\n4. 擴充記憶、群體資訊與研究實驗")
st.warning("本系統僅供研究模擬，不連接真實證券帳戶，不提供個人化投資建議。")
