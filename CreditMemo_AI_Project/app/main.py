
import streamlit as st
import pandas as pd
import numpy as np
from pathlib import Path
import re
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(
    page_title="CreditMemo AI",
    page_icon="📝",
    layout="wide",
    initial_sidebar_state="expanded"
)

DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "sample_deals.csv"
SAMPLE_DOC_PATH = Path(__file__).resolve().parents[1] / "docs" / "sample_underwriting_note.txt"

@st.cache_data
def load_deals():
    return pd.read_csv(DATA_PATH)

def risk_score(row):
    score = 0
    if row["dscr"] < 1.2:
        score += 30
    elif row["dscr"] < 1.35:
        score += 20
    else:
        score += 8

    if row["debt_to_equity"] > 2:
        score += 25
    elif row["debt_to_equity"] > 1.6:
        score += 16
    else:
        score += 8

    if row["expected_irr"] > 0.12:
        score += 12
    elif row["expected_irr"] < 0.09:
        score += 8
    else:
        score += 5

    if row["risk_level"] == "High":
        score += 25
    elif row["risk_level"] == "Medium":
        score += 15
    else:
        score += 6

    return min(score, 100)

def extract_insights(text):
    text_lower = text.lower()
    sections = {
        "Deal Overview": "",
        "Underwriting Assumptions": "",
        "Key Risks": "",
        "Recommendation": ""
    }

    patterns = {
        "Deal Overview": r"deal overview:(.*?)(underwriting assumptions:|key risks:|recommendation:|$)",
        "Underwriting Assumptions": r"underwriting assumptions:(.*?)(key risks:|recommendation:|$)",
        "Key Risks": r"key risks:(.*?)(recommendation:|$)",
        "Recommendation": r"recommendation:(.*)$",
    }

    for section, pattern in patterns.items():
        match = re.search(pattern, text, flags=re.IGNORECASE | re.DOTALL)
        if match:
            sections[section] = " ".join(match.group(1).strip().split())

    risk_terms = ["delay", "overrun", "sensitivity", "exposure", "approval", "execution", "underperform", "leverage"]
    found_risks = sorted(set([term for term in risk_terms if term in text_lower]))

    return sections, found_risks

def generate_credit_memo(deal, extracted, risks):
    risk_text = ", ".join(risks) if risks else "No major risk keywords detected from the note."

    memo = f"""
# Credit Memo Draft: {deal['deal_name']}

## Executive Summary
{deal['deal_name']} is a proposed investment in the {deal['sector']} sector sponsored by {deal['sponsor']}. The transaction represents a ${deal['investment_amount_m']:.1f}M investment opportunity with a base-case expected IRR of {deal['expected_irr']:.1%} and a projected DSCR of {deal['dscr']:.2f}x.

## Deal Rationale
The opportunity appears relevant for portfolio consideration based on its sector exposure, projected return profile, and structured investment characteristics. The deal should be evaluated against sponsor quality, downside sensitivity, capital structure, and execution timeline.

## Underwriting Summary
{extracted.get('Underwriting Assumptions') or deal['summary']}

## Key Risk Considerations
Identified risk themes include: {risk_text}. Additional diligence should focus on financial assumptions, sponsor execution capacity, downside case performance, and documentation completeness.

## Scenario View
- Base Case IRR: {deal['expected_irr']:.1%}
- Downside Case IRR: {max(deal['expected_irr'] - 0.025, 0):.1%}
- Upside Case IRR: {deal['expected_irr'] + 0.018:.1%}
- DSCR: {deal['dscr']:.2f}x
- Leverage: {deal['debt_to_equity']:.2f}x Debt-to-Equity

## Recommendation
Proceed with targeted diligence before investment committee review. Recommended next steps include validating underwriting assumptions, reviewing legal documentation, confirming sponsor track record, and stress-testing downside assumptions.
"""
    return memo.strip()

def investment_committee_summary(deal):
    return f"""
**Investment Committee Snapshot**

- **Deal:** {deal['deal_name']}
- **Sector:** {deal['sector']}
- **Sponsor:** {deal['sponsor']}
- **Investment Size:** ${deal['investment_amount_m']:.1f}M
- **Expected IRR:** {deal['expected_irr']:.1%}
- **DSCR:** {deal['dscr']:.2f}x
- **Term:** {int(deal['term_years'])} years
- **Risk View:** {deal['risk_level']}
- **Decision Focus:** Validate downside protection, documentation quality, sponsor execution, and scenario resilience.
""".strip()

deals = load_deals()
deals["ai_risk_score"] = deals.apply(risk_score, axis=1)

st.markdown("""
<style>
.main {background-color: #f7f8fb;}
.block-container {padding-top: 2rem;}
.hero {
    padding: 1.35rem 1.5rem;
    border-radius: 22px;
    background: linear-gradient(135deg, #1f2937 0%, #34465f 100%);
    color: white;
    margin-bottom: 1.2rem;
}
.hero h1 {font-size: 2.45rem; margin-bottom: 0.2rem;}
.hero p {color: #d1d5db; font-size: 1.02rem;}
.card {
    background: white;
    padding: 1.1rem;
    border-radius: 18px;
    border: 1px solid #e5e7eb;
    box-shadow: 0 6px 18px rgba(15, 23, 42, 0.05);
    margin-bottom: 1rem;
}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
    <h1>CreditMemo AI</h1>
    <p>AI-powered investment memo generator for underwriting inputs, deal risks, and committee-ready proposal drafts.</p>
</div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.header("Deal Setup")
    selected_deal_name = st.selectbox("Select Deal", deals["deal_name"].tolist())
    review_mode = st.radio("Review Mode", ["Draft Memo", "Committee Snapshot", "Scenario Analysis"])

deal = deals[deals["deal_name"] == selected_deal_name].iloc[0]

c1, c2, c3, c4 = st.columns(4)
c1.metric("Investment Size", f"${deal['investment_amount_m']:.1f}M")
c2.metric("Expected IRR", f"{deal['expected_irr']:.1%}")
c3.metric("DSCR", f"{deal['dscr']:.2f}x")
c4.metric("AI Risk Score", f"{deal['ai_risk_score']}/100")

tab1, tab2, tab3, tab4 = st.tabs(["Document Review", "Memo Generator", "Scenario Analysis", "Pipeline View"])

with tab1:
    st.markdown("### Underwriting / Deal Document Review")

    default_text = SAMPLE_DOC_PATH.read_text(encoding="utf-8")
    uploaded = st.file_uploader("Upload a .txt underwriting note or paste text below", type=["txt"])

    if uploaded is not None:
        doc_text = uploaded.read().decode("utf-8", errors="ignore")
    else:
        doc_text = st.text_area("Deal Document Text", value=default_text, height=260)

    extracted, risks = extract_insights(doc_text)

    st.markdown("### Extracted Structured Insights")
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Underwriting Assumptions")
        st.write(extracted["Underwriting Assumptions"] or "No underwriting section found.")
        st.subheader("Recommendation")
        st.write(extracted["Recommendation"] or "No recommendation section found.")
    with col2:
        st.subheader("Key Risks")
        st.write(extracted["Key Risks"] or "No risk section found.")
        st.write("Detected risk terms:", ", ".join(risks) if risks else "None detected")

with tab2:
    st.markdown("### Credit Memo Draft")
    default_text = SAMPLE_DOC_PATH.read_text(encoding="utf-8")
    extracted, risks = extract_insights(default_text)
    memo = generate_credit_memo(deal, extracted, risks)

    if review_mode == "Committee Snapshot":
        st.markdown(investment_committee_summary(deal))
    else:
        st.markdown(memo)

    st.download_button(
        "Download Memo Draft",
        data=memo,
        file_name=f"{deal['deal_name'].replace(' ', '_')}_credit_memo.md",
        mime="text/markdown"
    )

with tab3:
    st.markdown("### Scenario Analysis")
    base_irr = float(deal["expected_irr"])
    downside_hit = st.slider("Downside IRR Impact", 0.005, 0.06, 0.025, 0.005)
    upside_gain = st.slider("Upside IRR Improvement", 0.005, 0.05, 0.018, 0.005)

    scenario = pd.DataFrame({
        "Scenario": ["Downside", "Base", "Upside"],
        "IRR": [base_irr - downside_hit, base_irr, base_irr + upside_gain],
        "DSCR": [deal["dscr"] - 0.18, deal["dscr"], deal["dscr"] + 0.12]
    })

    fig = px.bar(scenario, x="Scenario", y="IRR", text_auto=".1%", title="Scenario IRR View")
    fig.update_layout(yaxis_tickformat=".1%", height=380)
    st.plotly_chart(fig, use_container_width=True)

    st.dataframe(scenario.round(3), use_container_width=True, hide_index=True)

with tab4:
    st.markdown("### Portfolio / Pipeline Reporting")

    fig = px.scatter(
        deals,
        x="expected_irr",
        y="dscr",
        size="investment_amount_m",
        color="risk_level",
        hover_name="deal_name",
        title="Deal Pipeline: Return vs Coverage"
    )
    fig.update_layout(xaxis_tickformat=".1%", height=420)
    st.plotly_chart(fig, use_container_width=True)

    st.dataframe(
        deals[["deal_name", "sector", "sponsor", "investment_amount_m", "expected_irr", "dscr", "risk_level", "ai_risk_score"]],
        use_container_width=True,
        hide_index=True
    )
