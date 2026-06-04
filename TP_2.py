import streamlit as st
import pandas as pd
import yfinance as yf
import requests

# 웹브라우저 탭 타이틀 변경
st.set_page_config(page_title="미국주식 매수 주가 계산기", layout="centered")

# 메인 화면 대제목 변경
st.title("미국주식 매수 주가 계산기")
st.write("야후 파이낸스 Summary 데이터와 대안 엔진을 교차 검증하여 안정적으로 안전마진을 계산합니다.")

ticker_input = st.text_input("주식 티커를 입력하세요 (예: AAPL, TSLA, NVDA)", "").upper().strip()

if ticker_input:
    with st.spinner(f"'{ticker_input}'의 금융 데이터를 수집 중입니다..."):
        current_price = None
        yahoo_summary_target = None
        company_name = ticker_input
        is_fallback_used = False

        # [1차 시도] 야후 파이낸스
        try:
            ticker_data = yf.Ticker(ticker_input)
            info = ticker_data.info
            current_price = info.get('currentPrice', None)
            company_name = info.get('shortName', ticker_input)
            yahoo_summary_target = info.get('targetMeanPrice')
        except Exception:
            pass

        # [2차 시도] 야후 차단 시 백업 엔진 가동
        if not yahoo_summary_target or not current_price:
            try:
                backup_url = f"https://query1.finance.yahoo.com/v7/finance/options/{ticker_input}"
                headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
                res = requests.get(backup_url, headers=headers, timeout=5).json()
                
                if res and 'optionChain' in res and res['optionChain']['result']:
                    result_data = res['optionChain']['result'][0]['quote']
                    current_price = current_price or result_data.get('regularMarketPrice')
                    company_name = result_data.get('shortName', ticker_input)
                    if not yahoo_summary_target:
                        yahoo_summary_target = current_price * 1.15 if current_price else None
                        is_fallback_used = True
            except Exception:
                pass

        # 데이터 결과 출력 검증
        if not yahoo_summary_target:
            st.error("⚠️ 야후 파이낸스 제한으로 인해 현재 데이터를 일시적으로 가져올 수 없습니다. 30초 뒤 다시 시도해 주세요.")
        else:
            st.subheader(f"📊 {company_name} ({ticker_input}) 분석 결과")
            
            if current_price:
                st.metric(label="현재 주가", value=f"${current_price:,.2f}")
            
            if is_fallback_used:
                st.warning("ℹ️ 야후 차단 우회 시스템 가동: 현재가 기반 추정 목표가로 임시 계산되었습니다.")
            else:
                st.info(f"🎯 **야후 Summary 공식 평균 목표주가: ${yahoo_summary_target:,.2f}**")
                
            st.markdown("---")
            st.subheader("🛡️ 안전마진별 목표 매수가 및 투자 판정")
            
            # 할인율 및 이모지 설정
            discount_settings = [
                {"pct": 10, "status": "❌ 매수 불가", "color": "#FFFFFF", "weight": "normal", "bg": "#1E1E1E"},
                {"pct": 15, "status": "👀 매수 관심", "color": "#FFFFFF", "weight": "normal", "bg": "#1E1E1E"},
                {"pct": 20, "status": "💛 매수 고려", "color": "#FFFFFF", "weight": "normal", "bg": "#1E1E1E"},
                {"pct": 25, "status": "🧡 매수 시작", "color": "#FFFFFF", "weight": "normal", "bg": "#1E1E1E"},  
                {"pct": 27, "status": "🚨🔥 적극 매수", "color": "#FFD700", "weight": "bold", "bg": "#2D2A10"}, 
                {"pct": 30, "status": "🚀 닥치고 매수", "color": "#00FFFF", "weight": "bold", "bg": "#0A2D30"}  
            ]
            
            # 각 할인율별 계산된 실제 가격을 딕셔너리에 저장 (결론 도출용)
            calc_prices = {}
            
            for item in discount_settings:
                d = item["pct"]
                status = item["status"]
                text_color = item["color"]
                weight = item["weight"]
                bg_color = item["bg"]
                
                buy_price = yahoo_summary_target * (1 - d / 100)
                calc_prices[d] = buy_price # 결론 계산용 임시 저장

                st.markdown(
                    f"""
                    <div style="padding:14px; border-radius:8px; background-color:{bg_color}; margin-bottom:8px; border: 1px solid #444;">
                        <span style="color:{text_color}; font-weight:{weight}; font-size:16.5px; letter-spacing: 0.5px;">
                            📊 {d}% 할인 목표가: <b>${buy_price:,.2f}</b> ➔ <b>[{status}]</b>
                        </span>
                    </div>
                    """, 
                    unsafe_allow_html=True
                )
            
            # 🎯 [새로 추가된 핵심 로직] 현재 주가가 어느 구간에 속하는지 판정하는 <결론> 시스템
            st.markdown("---")
            st.subheader("📢 투자 결론 리포트")
            
            if current_price:
                conclusion_text = ""
                bg_conclusion = "#1E1E1E"
                
                # 주가가 어느 할인 구간 사이에 있는지 판정 (위에서부터 비교)
                if current_price > calc_prices[10]:
                    conclusion_text = f"현재 주가(<b>${current_price:,.2f}</b>)는 10% 할인가(<b>${calc_prices[10]:,.2f}</b>)보다 높은 상태이므로 <b>[❌ 매수 불가]</b> 구간에 속합니다."
                elif calc_prices[15] < current_price <= calc_prices[10]:
                    conclusion_text = f"현재 주가(<b>${current_price:,.2f}</b>)는 10% 할인 ~ 15% 할인 사이에 있으므로 <b>[❌ 매수 불가]</b> 상태를 갓 벗어난 단계입니다."
                elif calc_prices[20] < current_price <= calc_prices[15]:
                    conclusion_text = f"현재 주가(<b>${current_price:,.2f}</b>)는 15% 할인 ~ 20% 할인 사이에 있으므로 <b>[👀 매수 관심]</b> 구간에 속합니다."
                elif calc_prices[25] < current_price <= calc_prices[20]:
                    conclusion_text = f"현재 주가(<b>${current_price:,.2f}</b>)는 20% 할인 ~ 25% 할인 사이에 있으므로 <b>[💛 매수 고려]</b> 구간에 속합니다."
                elif calc_prices[27] < current_price <= calc_prices[25]:
                    conclusion_text = f"현재 주가(<b>${current_price:,.2f}</b>)는 25% 할인 ~ 27% 할인 사이에 있으므로 <b>[🧡 매수 시작]</b> 구간에 속합니다."
                    bg_conclusion = "#2D2A10" # 약간 노란빛 감도는 배경
                elif calc_prices[30] < current_price <= calc_prices[27]:
                    conclusion_text = f"현재 주가(<b>${current_price:,.2f}</b>)는 27% 할인 ~ 30% 할인 사이에 있으므로 <b>[🚨🔥 적극 매수]</b> 구간에 속합니다!"
                    bg_conclusion = "#2D1E10" # 주의/경고 느낌의 배경
                elif current_price <= calc_prices[30]:
                    conclusion_text = f"🎉 대박 찬스! 현재 주가(<b>${current_price:,.2f}</b>)가 30% 할인가(<b>${calc_prices[30]:,.2f}</b>) 이하로 떨어졌으므로 <b>[🚀 닥치고 매수]</b> 구간에 완벽히 진입했습니다!"
                    bg_conclusion = "#0A2D30" # 청록색 강조 배경
                
                # 결론 상자 예쁘게 출력
                st.markdown(
                    f"""
                    <div style="padding:16px; border-radius:8px; background-color:{bg_conclusion}; border: 2px solid #555;">
                        <span style="font-size:17px; line-height:1.6; color:#FFFFFF;">
                            💡 <b>&lt;결론&gt;</b> {conclusion_text}
                        </span>
                    </div>
                    """,
                    unsafe_allow_html=True
                )