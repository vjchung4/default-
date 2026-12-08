"""청년 금융생활 길잡이 · 체험 시뮬레이터 (정책제안 시연용 프로토타입)

금융교육 → 모의투자 → 소액 실전투자 3단계 프로그램을 압축해서 체험해 보는 앱입니다.
가상 시나리오이며 실제 시장 데이터, 투자 권유, 지원금 지급과 무관합니다.
"""
import random

import altair as alt
import pandas as pd
import streamlit as st

st.set_page_config(page_title="청년 금융생활 길잡이 · 체험", page_icon="🧭", layout="centered")

# ───────────────────────── 시연 설정 ─────────────────────────
PASS_SCORE = 60          # 종합평가 이수 기준(제안서)
MAX_ATTEMPTS = 3         # 응시 횟수 제한(제안서)
START_CASH = 10_000_000  # 모의투자 가상 투자금 1,000만 원(제안서)
LEVERAGE_WARN = 30       # 시연 가정: 모의투자 레버리지 비중 경고선(%)
LEVERAGE_CAP_S3 = 20     # 시연 가정: 3단계 레버리지 한도(지원금 대비 %)

DOMAINS = ["금융과 의사결정", "수입·지출", "저축·투자", "신용·부채", "보험·은퇴", "국제경제·환율", "고위험 상품"]

# 문제은행: 분야별 2문항(정답, 오답 3개 순서). 응시할 때마다 분야당 1문항 + 추가 3문항을 뽑습니다.
BANK = {
    "금융과 의사결정": [
        ("선택하지 않은 대안 중 가장 가치가 큰 것을 포기하면서 생기는 비용을 무엇이라고 하나요?",
         "기회비용", "매몰비용", "고정비용", "한계수익"),
        ("투자에서 '매몰비용 오류'에 해당하는 행동은?",
         "이미 본 손실이 아까워 전망이 나빠진 투자를 계속 들고 있는다",
         "새로운 정보를 반영해 투자 비중을 다시 조정한다",
         "투자 전에 감내할 수 있는 최대 손실을 정해 둔다",
         "여러 자산에 나누어 투자한다"),
    ],
    "수입·지출": [
        ("'선저축 후지출'의 의미로 가장 알맞은 것은?",
         "소득이 들어오면 저축액을 먼저 떼어 두고 나머지로 지출한다",
         "지출을 모두 마친 뒤 남는 돈만 저축한다",
         "저축은 목돈이 생길 때 한꺼번에 몰아서 한다",
         "소득 전부를 투자에 쓰고 저축은 하지 않는다"),
        ("비상금을 두는 곳으로 가장 알맞은 것은?",
         "필요할 때 바로 꺼낼 수 있고 원금 손실 위험이 낮은 곳",
         "수익률이 높다고 알려진 레버리지 ETF",
         "만기가 몇 년 남아 중도 인출이 어려운 상품",
         "개별 종목 한 곳에 몰아서 투자한 계좌"),
    ],
    "저축·투자": [
        ("여러 자산에 나누어 투자하는 이유로 가장 알맞은 것은?",
         "특정 자산의 가격 하락이 전체 자산에 주는 영향을 줄이기 위해",
         "모든 자산이 동시에 오르도록 만들기 위해",
         "투자 손실을 완전히 없애기 위해",
         "거래 수수료를 면제받기 위해"),
        ("'복리'에 대한 설명으로 옳은 것은?",
         "이자에도 이자가 붙어서 기간이 길수록 불어나는 속도가 빨라진다",
         "처음 맡긴 원금에만 이자가 계속 붙는다",
         "이자율이 매년 정부에 의해 똑같이 고정된다",
         "만기가 짧은 상품에만 적용되는 방식이다"),
    ],
    "신용·부채": [
        ("대출 원금과 금리가 같을 때 상환 기간에 대한 설명으로 옳은 것은?",
         "기간이 길수록 매달 갚을 돈은 줄지만 총 이자는 늘어난다",
         "기간이 길수록 매달 갚을 돈도 총 이자도 모두 줄어든다",
         "상환 기간은 총 이자 부담과 아무 관련이 없다",
         "기간이 길수록 총 이자는 줄고 매달 갚을 돈은 늘어난다"),
        ("신용점수 관리에 도움이 되는 행동은?",
         "대출과 카드 대금을 연체 없이 기한 안에 갚는다",
         "급할 때마다 카드론을 자주 이용한다",
         "여러 금융회사에서 한꺼번에 대출을 새로 받는다",
         "연체한 뒤 나중에 한꺼번에 갚는다"),
    ],
    "보험·은퇴": [
        ("보험의 기본 목적으로 가장 알맞은 것은?",
         "예기치 못한 큰 손실에 대비해 위험을 여럿이 나눈다",
         "낸 보험료보다 항상 더 많은 돈을 돌려받는다",
         "투자 수익률을 최대한 높인다",
         "세금을 전혀 내지 않도록 만든다"),
        ("ISA, IRP, 연금저축 같은 계좌를 둔 공통된 취지는?",
         "세제 혜택 등으로 장기 자산형성과 노후 준비를 돕는 것",
         "단기 매매 차익을 최대로 키워 주는 것",
         "신용대출 한도를 자동으로 늘려 주는 것",
         "해외 주식 거래를 막는 것"),
    ],
    "국제경제·환율": [
        ("환헤지를 하지 않은 미국 주식 ETF를 가지고 있습니다. 미국 주가가 그대로일 때 원/달러 환율이 오르면 원화로 환산한 평가금액은?",
         "늘어난다", "줄어든다", "변하지 않는다", "0원이 된다"),
        ("환헤지를 하지 않은 해외지수 ETF의 성과가 환율의 영향을 받는 이유는?",
         "해외 자산 가격이 외화로 매겨져 원화로 바꿔 평가하기 때문이다",
         "해외 거래소가 환율에 따라 수수료를 바꾸기 때문이다",
         "국내 세금이 환율에 따라 달라지기 때문이다",
         "환율은 ETF 성과에 영향을 주지 않는다"),
    ],
    "고위험 상품": [
        ("레버리지 ETF에 대한 설명으로 가장 알맞은 것은?",
         "기초지수의 일간 수익률을 일정 배수로 추종해, 변동이 큰 구간에서 오래 들고 있으면 기초지수의 배수와 성과가 달라질 수 있다",
         "기초지수가 하락해도 원금은 보장되도록 설계되어 있어서 손실 걱정 없이 장기 보유할 수 있다",
         "기초지수의 장기 수익률을 언제나 정확히 배수로 따라가므로 보유 기간과 상관없이 성과가 같다",
         "시장의 변동성이 클수록 투자자에게 항상 유리하도록 설계되어 있어서 급락장에서도 안전하다"),
        ("인버스 ETF에 대한 설명으로 옳은 것은?",
         "기초지수가 내릴 때 수익이 나도록 설계되었지만, 오래 들고 있으면 기초지수 움직임과 성과가 어긋날 수 있다",
         "기초지수가 오르면 보유 기간과 상관없이 항상 수익이 나도록 설계되어 있어서 상승장에 유리하다",
         "투자한 원금은 어떤 경우에도 보장되고 만기가 되면 손실 없이 전액 돌려받을 수 있다",
         "손실이 투자금을 넘지 않도록 정부가 차액을 대신 보전해 주는 안전한 상품이다"),
    ],
}

# ───────────────────────── 모의투자 가상 시나리오(12주) ─────────────────────────
ASSETS = ["현금(예금)", "국내지수 ETF", "해외지수 ETF", "레버리지 ETF"]
ASSET_DESC = {
    "현금(예금)": "원금 손실 위험이 낮은 예금",
    "국내지수 ETF": "국내 주가지수를 따라가는 ETF",
    "해외지수 ETF": "해외 주가지수를 따라가는 ETF(환헤지 없음, 환율 영향을 받음)",
    "레버리지 ETF": "국내 주가지수 변동의 2배를 추종하는 ETF(고위험)",
}
IDX_KR = [1.5, 2.0, 1.8, -6.0, -8.0, -5.0, 1.0, -2.0, 3.0, 4.0, 2.5, 3.0]   # 주간 %, 가상
IDX_US = [1.0, 1.5, 1.2, -4.0, -5.5, -3.0, 0.5, -1.0, 2.5, 3.0, 2.0, 2.0]   # 주간 %, 가상
FX = [0.0, 0.0, 0.3, 1.5, 2.0, 1.0, 3.0, 2.0, -1.5, -2.0, -1.0, -0.5]         # 원/달러 주간 변화 %, 가상
CASH_WEEKLY = 0.0006

SEGS = [(0, 3), (3, 6), (6, 8), (8, 12)]
SEG_LABELS = ["1~3주차", "4~6주차", "7~8주차", "9~12주차"]
SEG_NARRATIVE = [
    "상승장이 이어졌습니다. 주변에서 수익 인증이 늘고 레버리지 ETF를 더 담고 싶어지는 시점입니다.",
    "시장이 급락했습니다. 투자계획서에 적어 둔 손실 한도를 넘었는지 확인해 보세요.",
    "환율이 급변했습니다. 해외지수 ETF는 환율 때문에 지수와 다르게 움직였습니다.",
    "시장이 회복세로 돌아섰습니다.",
]

STAGES = ["intro", "s1", "plan", "sim", "report", "s3", "done"]
STAGE_LABELS = {
    "intro": "시작", "s1": "1단계 금융교육", "plan": "2단계 투자계획서", "sim": "2단계 모의투자",
    "report": "2단계 결과보고서", "s3": "3단계 실전투자", "done": "완료",
}


# ───────────────────────── 계산 함수 ─────────────────────────
def asset_returns(week):
    kr, us, fx = IDX_KR[week] / 100, IDX_US[week] / 100, FX[week] / 100
    return {
        "현금(예금)": CASH_WEEKLY,
        "국내지수 ETF": kr,
        "해외지수 ETF": (1 + us) * (1 + fx) - 1,
        "레버리지 ETF": 2 * kr,
    }


def seg_asset_returns(seg):
    a, b = SEGS[seg]
    out = {name: 1.0 for name in ASSETS}
    for wk in range(a, b):
        r = asset_returns(wk)
        for name in ASSETS:
            out[name] *= 1 + r[name]
    return {name: (v - 1) * 100 for name, v in out.items()}


def run_segment(holdings, seg):
    a, b = SEGS[seg]
    h = dict(holdings)
    totals = []
    for wk in range(a, b):
        r = asset_returns(wk)
        h = {k: v * (1 + r[k]) for k, v in h.items()}
        totals.append(sum(h.values()))
    return h, totals


def weights_of(holdings):
    total = sum(holdings.values())
    return {k: v / total * 100 for k, v in holdings.items()}


def rounded_weights(w):
    r = {k: int(round(v / 5.0) * 5) for k, v in w.items()}
    diff = 100 - sum(r.values())
    biggest = max(r, key=r.get)
    r[biggest] += diff
    return r


def risk_pct(w):
    return 100 - w["현금(예금)"]


def max_drawdown_pct(history):
    peak, worst = history[0], 0.0
    for v in history:
        peak = max(peak, v)
        worst = min(worst, v / peak - 1)
    return -worst * 100


def won(x):
    return f"{x:,.0f}원"


def grant_amount(score):
    # 제안서의 안: 100점 10만 원, 80점대 8만 원, 60점대 6만 원 → 점수/10 만 원으로 확장(70·90점대는 시연 가정)
    return int(score // 10) * 10_000


def draw_questions():
    picked, rest = [], []
    for d in DOMAINS:
        pair = BANK[d][:]
        random.shuffle(pair)
        picked.append((d, pair[0]))
        rest.append((d, pair[1]))
    picked += random.sample(rest, 3)
    random.shuffle(picked)
    out = []
    for d, (q, correct, *wrong) in picked:
        opts = [correct] + list(wrong)
        random.shuffle(opts)
        out.append({"domain": d, "q": q, "options": opts, "answer": correct})
    return out


# ───────────────────────── 상태 ─────────────────────────
def fresh_state():
    return {
        "stage": "intro", "attempt": 1, "questions": None, "s1_result": None, "best": 0,
        "plan": None, "seg": 0, "holdings": None, "history": None, "decisions": [],
        "seg_results": [], "report": None, "s3": None, "s3_phase": "setup",
    }


if "stage" not in st.session_state:
    st.session_state.update(fresh_state())


def go(stage):
    st.session_state.stage = stage
    st.rerun()


def reset():
    for k in list(st.session_state.keys()):
        del st.session_state[k]
    st.rerun()


def weight_inputs(prefix, defaults):
    cols = st.columns(4)
    w = {}
    for c, name in zip(cols, ASSETS):
        w[name] = c.number_input(name, min_value=0, max_value=100, value=int(defaults[name]),
                                 step=5, key=f"{prefix}_{name}")
    return w


# ───────────────────────── 화면 ─────────────────────────
def screen_intro():
    st.title("🧭 청년 금융생활 길잡이")
    st.subheader("체험 시뮬레이터")
    st.write("금융교육 → 모의투자 → 소액 실전투자. 3단계 프로그램을 압축해서 직접 해 볼 수 있습니다. (약 5~7분)")
    c1, c2, c3 = st.columns(3)
    c1.metric("1단계 금융교육", "종합평가", "60점 이상 이수")
    c2.metric("2단계 모의투자", "1,000만 원", "12주 · 위기 시나리오")
    c3.metric("3단계 실전투자", "최대 10만 원", "본인 계좌 1회 지급")
    age = st.number_input("만 나이", min_value=15, max_value=50, value=25)
    if 19 <= age <= 34:
        st.success("시범사업 대상(만 19~34세)입니다. 실제 사업에서는 신청자가 많으면 지역별 청년 인구에 비례해 추첨합니다.")
    else:
        st.warning("시범사업 대상(만 19~34세)은 아니지만 체험은 해 볼 수 있습니다.")
    if st.button("체험 시작", type="primary"):
        go("s1")


def screen_s1():
    st.header("1단계 · 금융교육 종합평가")
    st.caption("실제 사업에서는 경제배움e+ 기존 콘텐츠로 6주간 7개 분야를 학습한 뒤 종합평가를 봅니다. 시연에서는 평가만 체험합니다.")
    a = st.session_state.attempt
    st.write(f"응시 {a}/{MAX_ATTEMPTS}회 · 10문항 · {PASS_SCORE}점 이상 이수 · 응시할 때마다 문항이 바뀝니다(문제은행).")

    res = st.session_state.s1_result
    if res is not None:
        st.metric("이번 점수", f"{res['score']}점", "이수" if res["passed"] else "미이수")
        if res["wrong"]:
            with st.expander("틀린 문항과 정답 보기"):
                for w in res["wrong"]:
                    st.markdown(f"**{w['q']}**  \n내 답: {w['mine']}  \n정답: {w['answer']}")
        if res["passed"]:
            st.success(f"1단계 이수. 2단계 모의투자로 넘어갑니다. (최고 점수 {st.session_state.best}점 기준으로 3단계 지원금이 정해집니다.)")
            if st.button("2단계로 이동", type="primary"):
                go("plan")
        elif a < MAX_ATTEMPTS:
            if st.button(f"다시 응시 ({a + 1}/{MAX_ATTEMPTS})", type="primary"):
                st.session_state.attempt += 1
                st.session_state.questions = None
                st.session_state.s1_result = None
                st.rerun()
        else:
            st.error("응시 기회 3회를 모두 사용했습니다. 처음부터 다시 체험해 보세요.")
            if st.button("처음부터 다시"):
                reset()
        return

    if st.session_state.questions is None:
        st.session_state.questions = draw_questions()
    qs = st.session_state.questions
    with st.form(f"quiz_{a}"):
        for i, q in enumerate(qs):
            st.radio(f"{i + 1}. [{q['domain']}] {q['q']}", q["options"], index=None, key=f"q_{a}_{i}")
        submitted = st.form_submit_button("제출", type="primary")
    if submitted:
        answers = [st.session_state.get(f"q_{a}_{i}") for i in range(len(qs))]
        if None in answers:
            st.warning("모든 문항에 답해 주세요.")
        else:
            wrong = [{"q": q["q"], "mine": m, "answer": q["answer"]}
                     for q, m in zip(qs, answers) if m != q["answer"]]
            score = (len(qs) - len(wrong)) * 10
            st.session_state.best = max(st.session_state.best, score)
            st.session_state.s1_result = {"score": score, "passed": score >= PASS_SCORE, "wrong": wrong}
            st.rerun()


def screen_plan():
    st.header("2단계 · 모의투자 ① 투자계획서")
    st.caption("가상 투자금 1,000만 원으로 12주를 운용합니다. 중간에 시장 급락과 환율 급변이 옵니다(가상 시나리오). "
               "저축·현금 보유·투자 보류도 합리적인 결정으로 인정됩니다.")
    with st.form("plan_form"):
        goal = st.text_input("이번 모의투자의 목표를 한 줄로 적어 주세요", placeholder="예: 원금을 크게 잃지 않으면서 해외 분산투자를 경험한다")
        st.write("자산 배분 (합계 100%)")
        defaults = {"현금(예금)": 20, "국내지수 ETF": 40, "해외지수 ETF": 30, "레버리지 ETF": 10}
        w = weight_inputs("plan", defaults)
        for name in ASSETS:
            st.caption(f"· {name}: {ASSET_DESC[name]}")
        limit = st.slider("감내할 수 있는 최대 손실(%)", 5, 50, 15)
        action = st.selectbox("손실이 그 한도에 닿으면 어떻게 하시겠습니까?",
                              ["위험 자산 비중을 줄인다", "현금 비중을 늘리고 지켜본다",
                               "계획대로 유지한다", "더 낮은 가격에 추가 매수한다"])
        submitted = st.form_submit_button("계획서 제출하고 모의투자 시작", type="primary")
    if submitted:
        if len(goal.strip()) < 5:
            st.error("목표를 5자 이상 적어 주세요.")
        elif sum(w.values()) != 100:
            st.error(f"자산 배분 합계가 {sum(w.values())}%입니다. 100%로 맞춰 주세요.")
        else:
            st.session_state.plan = {"goal": goal.strip(), "weights": w, "limit": limit, "action": action}
            st.session_state.holdings = {k: START_CASH * v / 100 for k, v in w.items()}
            st.session_state.history = [START_CASH]
            st.session_state.decisions = [{"seg": -1, "before": dict(w), "after": dict(w), "adjusted": False, "memo": ""}]
            st.session_state.seg = 0
            go("sim")


def history_chart(history):
    df = pd.DataFrame({
        "주차": list(range(len(history))),
        "평가금액(만 원)": [v / 10000 for v in history],
        "투자 원금(만 원)": [START_CASH / 10000] * len(history),
    })
    long = df.melt("주차", var_name="구분", value_name="만 원")
    lo, hi = long["만 원"].min(), long["만 원"].max()
    pad = max((hi - lo) * 0.15, 20)
    chart = (
        alt.Chart(long)
        .mark_line(point=True)
        .encode(
            x=alt.X("주차:Q", axis=alt.Axis(tickMinStep=1, title="주차")),
            y=alt.Y("만 원:Q", scale=alt.Scale(domain=[lo - pad, hi + pad]), axis=alt.Axis(title="만 원")),
            color=alt.Color("구분:N", scale=alt.Scale(domain=["평가금액(만 원)", "투자 원금(만 원)"],
                                                      range=["#245BB5", "#9AA3B2"]), legend=alt.Legend(title=None, orient="bottom")),
            strokeDash=alt.StrokeDash("구분:N", scale=alt.Scale(domain=["평가금액(만 원)", "투자 원금(만 원)"],
                                                                range=[[1, 0], [6, 4]]), legend=None),
        )
        .properties(height=280)
    )
    st.altair_chart(chart, width="stretch")


def screen_sim():
    seg = st.session_state.seg
    hist = st.session_state.history
    st.header("2단계 · 모의투자 ② 12주 운용")
    total = hist[-1]
    m1, m2, m3 = st.columns(3)
    m1.metric("진행", f"{len(hist) - 1}/12주")
    m2.metric("평가금액", won(total))
    m3.metric("수익률", f"{(total / START_CASH - 1) * 100:+.1f}%")
    history_chart(hist)

    if seg > 0:
        st.markdown(f"**{SEG_LABELS[seg - 1]} 결과** — {SEG_NARRATIVE[seg - 1]}")
        r = st.session_state.seg_results[seg - 1]
        st.dataframe(pd.DataFrame({"구간 수익률(%)": [round(r[n], 1) for n in ASSETS]}, index=ASSETS), width="stretch")

    if seg >= len(SEGS):
        st.success("12주 운용이 끝났습니다.")
        if st.button("결과보고서 작성하러 가기", type="primary"):
            go("report")
        return

    cur_w = weights_of(st.session_state.holdings)
    if seg == 0:
        st.subheader(f"{SEG_LABELS[0]} 진행")
        st.write("투자계획서의 자산 배분대로 운용을 시작합니다.")
        new_w, adjusted, memo = dict(cur_w), False, ""
    else:
        st.subheader(f"{SEG_LABELS[seg]} 전 점검")
        st.write("현재 비중: " + " · ".join(f"{n} {cur_w[n]:.0f}%" for n in ASSETS))
        choice = st.radio("비중을 어떻게 하시겠습니까?", ["그대로 유지", "비중 조정"], horizontal=True, key=f"choice_{seg}")
        adjusted = choice == "비중 조정"
        new_w = dict(cur_w)
        if adjusted:
            new_w = weight_inputs(f"w{seg}", rounded_weights(cur_w))
            if sum(new_w.values()) != 100:
                st.warning(f"합계가 {sum(new_w.values())}%입니다. 100%로 맞춰 주세요.")
        memo = st.text_input("점검 메모 (결과보고서에 들어갑니다)", key=f"memo_{seg}",
                             placeholder="지금 시장을 어떻게 보고 왜 이렇게 결정했는지 한 줄로")
    ready = (not adjusted) or sum(new_w.values()) == 100
    if st.button(f"{SEG_LABELS[seg]} 진행", type="primary", disabled=not ready):
        before = dict(cur_w)
        if adjusted:
            total_now = sum(st.session_state.holdings.values())
            st.session_state.holdings = {k: total_now * new_w[k] / 100 for k in ASSETS}
        if seg > 0:
            st.session_state.decisions.append({"seg": seg, "before": before, "after": dict(new_w) if adjusted else before,
                                               "adjusted": adjusted, "memo": memo.strip()})
        h, totals = run_segment(st.session_state.holdings, seg)
        st.session_state.holdings = h
        st.session_state.history = hist + totals
        st.session_state.seg_results.append(seg_asset_returns(seg))
        st.session_state.seg = seg + 1
        st.rerun()


def judgement_checks():
    plan = st.session_state.plan
    hist = st.session_state.history
    dec = st.session_state.decisions
    mdd = max_drawdown_pct(hist)
    out = []
    if mdd <= plan["limit"]:
        out.append(("ok", f"최대 손실 {mdd:.1f}%로 계획서의 감내 한도({plan['limit']}%) 안에서 운용했습니다."))
    else:
        out.append(("warn", f"최대 손실 {mdd:.1f}%로 계획서의 감내 한도({plan['limit']}%)를 넘었습니다."))
        want = {"위험 자산 비중을 줄인다": "down", "현금 비중을 늘리고 지켜본다": "down",
                "계획대로 유지한다": "same", "더 낮은 가격에 추가 매수한다": "up"}[plan["action"]]
        d = next((x for x in dec if x["seg"] == 2), None)
        got = "same"
        if d and d["adjusted"]:
            b, a = risk_pct(d["before"]), risk_pct(d["after"])
            got = "down" if a < b else "up" if a > b else "same"
        names = {"down": "위험 자산을 줄였습니다", "up": "위험 자산을 늘렸습니다", "same": "비중을 유지했습니다"}
        if want == got:
            out.append(("ok", f"급락 뒤 점검에서 계획서에 적은 대응('{plan['action']}')대로 행동했습니다."))
        else:
            out.append(("warn", f"계획서에는 '{plan['action']}'라고 적었지만 급락 뒤 점검에서는 {names[got]}."))
    peak_lev = max(x["after"]["레버리지 ETF"] for x in dec)
    if peak_lev > LEVERAGE_WARN:
        out.append(("warn", f"레버리지 ETF 비중이 최대 {peak_lev:.0f}%까지 올라갔습니다(시연 기준 경고선 {LEVERAGE_WARN}%)."))
    else:
        out.append(("ok", f"레버리지 ETF 비중이 최대 {peak_lev:.0f}%로 경고선({LEVERAGE_WARN}%) 이내였습니다."))
    return mdd, out


def screen_report():
    st.header("2단계 · 모의투자 ③ 결과보고서와 재무상담")
    hist = st.session_state.history
    total = hist[-1]
    plan = st.session_state.plan
    m1, m2, m3 = st.columns(3)
    m1.metric("최종 평가금액", won(total))
    m2.metric("수익률", f"{(total / START_CASH - 1) * 100:+.1f}%")
    mdd, checks = judgement_checks()
    m3.metric("최대 손실", f"-{mdd:.1f}%")
    history_chart(hist)
    st.subheader("판단 점검표")
    st.caption("제안은 수익률이 아니라 판단의 합리성과 위험관리를 보는 방향입니다. 아래는 시연용 점검 기준이며 실제 평가 기준은 사업 설계 때 정합니다.")
    for kind, msg in checks:
        (st.success if kind == "ok" else st.warning)(msg)
    memos = [x["memo"] for x in st.session_state.decisions if x["memo"]]
    if memos:
        with st.expander("점검 메모 모아 보기"):
            for m in memos:
                st.write("· " + m)

    with st.form("report_form"):
        st.write(f"내가 세운 목표: {plan['goal']}")
        r1 = st.text_area("계획과 실제를 비교해 주세요", placeholder="계획서대로 했는지, 달라진 부분은 무엇인지")
        r2 = st.text_area("가장 판단하기 어려웠던 시점과 이유는 무엇인가요?")
        r3 = st.text_area("다음 투자에서 바꿀 점은 무엇인가요?")
        counsel = st.checkbox("재무상담 1회를 받았다고 가정합니다 (실제 사업에서는 투자계획서와 결과보고서를 바탕으로 기존 상담서비스와 연계)")
        submitted = st.form_submit_button("결과보고서 제출", type="primary")
    if submitted:
        if min(len(r1.strip()), len(r2.strip()), len(r3.strip())) < 10:
            st.error("세 항목을 모두 10자 이상 적어 주세요.")
        elif not counsel:
            st.error("2단계 이수 기준에는 재무상담 1회가 포함됩니다. 체크해 주세요.")
        else:
            st.session_state.report = {"r1": r1, "r2": r2, "r3": r3}
            go("s3")


def screen_s3():
    st.header("3단계 · 소액 실전투자")
    amount = grant_amount(st.session_state.best)
    st.metric("투자지원금", won(amount), f"종합평가 {st.session_state.best}점 기준")
    st.caption("지원금은 종합평가 점수에 연동하는 안입니다(제안서: 100점 10만 원, 80점대 8만 원, 60점대 6만 원). "
               "70점대와 90점대는 시연에서 점수÷10만 원으로 가정했습니다. 지원금은 본인 명의 증권계좌에 1회 지급되고 운용 중 출금은 제한됩니다.")
    phase = st.session_state.s3_phase

    if phase == "setup":
        with st.form("s3setup"):
            main = st.selectbox("주로 투자할 상품", ["국내 지수 ETF", "해외 지수 ETF(국내 상장)", "펀드", "개별 주식"])
            lev = st.slider("레버리지·인버스 ETF 비중(지원금 대비 %)", 0, 50, 0, step=5)
            why = st.text_area("그 상품을 고른 이유와 투자 계획", placeholder="2단계에서 겪은 상황을 바탕으로 적어 보세요")
            submitted = st.form_submit_button("투자 계획 확정", type="primary")
        st.caption(f"고위험 상품은 투자한도와 위험관리 기준을 마련한 뒤 제한적으로 허용하는 방안을 검토합니다. 시연에서는 지원금의 {LEVERAGE_CAP_S3}% 이내로 가정했습니다.")
        if submitted:
            if len(why.strip()) < 10:
                st.error("투자 이유를 10자 이상 적어 주세요.")
            elif lev > LEVERAGE_CAP_S3:
                st.error(f"레버리지·인버스 비중은 시연 한도({LEVERAGE_CAP_S3}%) 이내여야 합니다.")
            else:
                st.session_state.s3 = {"main": main, "lev": lev, "why": why.strip()}
                st.session_state.s3_phase = "buy"
                st.rerun()

    elif phase == "buy":
        s3 = st.session_state.s3
        st.write(f"주력 상품: {s3['main']} · 레버리지·인버스 {s3['lev']}%")
        st.info("지급 후 1개월 안에 첫 매수를 해야 합니다.")
        c1, c2 = st.columns(2)
        if c1.button("1개월 안에 첫 매수 완료", type="primary"):
            st.session_state.s3_phase = "report"
            st.rerun()
        if c2.button("기한 안에 매수하지 않음"):
            st.session_state.s3_phase = "refund"
            st.rerun()

    elif phase == "refund":
        st.error(f"첫 매수 기한이 지나 투자지원금 {won(amount)}을 전액 반환합니다. 금융역량 인증서는 발급되지 않습니다.")
        if st.button("처음부터 다시 체험"):
            reset()

    elif phase == "report":
        st.info("6개월 운용이 끝났다고 가정합니다. 운용 종료 후 1개월 안에 결과보고서를 내야 하며, 내지 않으면 지원금은 전액 반환됩니다.")
        with st.form("s3report"):
            rep = st.text_area("운용 결과와 판단 과정을 정리해 주세요")
            move = st.radio("운용 종료 뒤 장기계좌로 옮길 의향이 있나요?", ["ISA", "IRP", "연금저축", "옮기지 않고 보유"], index=None)
            submitted = st.form_submit_button("결과보고서 제출", type="primary")
        if submitted:
            if len(rep.strip()) < 10:
                st.error("결과보고서를 10자 이상 적어 주세요.")
            elif move is None:
                st.error("장기계좌 이전 의향을 선택해 주세요.")
            else:
                st.session_state.s3["rep"] = rep.strip()
                st.session_state.s3["move"] = move
                go("done")


def screen_done():
    st.header("체험 완료")
    st.balloons()
    amount = grant_amount(st.session_state.best)
    s3 = st.session_state.s3
    total = st.session_state.history[-1]
    st.table(pd.DataFrame({
        "단계": ["1단계 금융교육", "2단계 모의투자", "3단계 실전투자"],
        "결과": [f"종합평가 {st.session_state.best}점 (이수)",
                 f"결과 {(total / START_CASH - 1) * 100:+.1f}% · 투자계획서·결과보고서·재무상담 완료",
                 f"지원금 {won(amount)} · {s3['main']} · 장기계좌: {s3['move']}"],
    }).set_index("단계"))
    with st.container(border=True):
        st.markdown("### 청년 금융역량 인증서")
        st.markdown("**(시연용 샘플 · 실제 발급 문서가 아닙니다)**")
        st.write("금융교육, 모의투자, 소액 실전투자 3단계 과정을 모두 이수하였음을 확인합니다.")
        st.caption("실제 사업에서는 인증서 취득자에게 자산형성 상품 우대금리, 심화교육·재무상담 우선 참여, 금융거래 수수료 우대 등을 검토합니다.")
    if s3["move"] != "옮기지 않고 보유":
        st.info(f"운용 종료 후 {s3['move']}로 옮기도록 권유합니다. 수익률보다 장기·분산투자 습관이 목표입니다.")
    if st.button("처음부터 다시 체험"):
        reset()


# ───────────────────────── 실행 ─────────────────────────
stage = st.session_state.stage
if stage != "intro":
    st.progress((STAGES.index(stage)) / (len(STAGES) - 1), text=STAGE_LABELS[stage])

{"intro": screen_intro, "s1": screen_s1, "plan": screen_plan, "sim": screen_sim,
 "report": screen_report, "s3": screen_s3, "done": screen_done}[stage]()

st.divider()
st.caption("정책제안 시연용 프로토타입입니다. 모든 시나리오는 가상이며 실제 시장 데이터, 투자 권유, 지원금 지급과 무관합니다. 입력한 내용은 저장되지 않습니다.")
