"""
SmartVest - Educational Robo-Advisory Portfolio App
Run locally:
    pip install -r requirements.txt
    streamlit run app.py

IMPORTANT:
- Educational demonstration only; not personalized financial advice.
- Uses illustrative/sample assumptions, not live prices or actual product recommendations.
- Does not connect to brokers or execute trades.
"""

from datetime import date
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(
    page_title="SmartVest | Robo-Advisor",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ----------------------------- Configuration -----------------------------

ASSET_CLASSES = [
    "Pakistan equities",
    "Government securities",
    "Mutual funds",
    "Money market / cash",
    "Gold",
]

# Illustrative annual return and volatility assumptions for a classroom demo.
# These are NOT forecasts or live market data.
ASSET_ASSUMPTIONS = {
    "Pakistan equities": {"return": 0.14, "volatility": 0.25},
    "Government securities": {"return": 0.10, "volatility": 0.07},
    "Mutual funds": {"return": 0.12, "volatility": 0.14},
    "Money market / cash": {"return": 0.08, "volatility": 0.02},
    "Gold": {"return": 0.09, "volatility": 0.16},
}

# Illustrative target allocations; percentages add to 100%.
MODEL_PORTFOLIOS = {
    "Conservative": {
        "Pakistan equities": 10,
        "Government securities": 40,
        "Mutual funds": 15,
        "Money market / cash": 25,
        "Gold": 10,
    },
    "Moderate": {
        "Pakistan equities": 30,
        "Government securities": 30,
        "Mutual funds": 20,
        "Money market / cash": 10,
        "Gold": 10,
    },
    "Aggressive": {
        "Pakistan equities": 50,
        "Government securities": 15,
        "Mutual funds": 20,
        "Money market / cash": 5,
        "Gold": 10,
    },
}

ISLAMIC_LABELS = {
    "Pakistan equities": "Shariah-screened equities (verify screening)",
    "Government securities": "Islamic sovereign / Sukuk alternatives (verify availability)",
    "Mutual funds": "Shariah-compliant mutual funds",
    "Money market / cash": "Islamic money-market / cash alternatives",
    "Gold": "Gold (subject to applicable Shariah rules)",
}


# ----------------------------- Core functions -----------------------------

def assess_risk(
    age: int,
    horizon: int,
    loss_tolerance: str,
    experience: str,
    income_stability: str,
    goal: str,
) -> tuple[str, int, list[str]]:
    """Return risk category, score (0-100), and brief explanation."""
    score = 0
    reasons = []

    # Longer horizons generally allow more time to withstand volatility.
    if horizon >= 10:
        score += 25
        reasons.append("Long investment horizon")
    elif horizon >= 5:
        score += 16
        reasons.append("Medium investment horizon")
    else:
        score += 5
        reasons.append("Short investment horizon")

    tolerance_points = {"Low": 5, "Medium": 18, "High": 30}
    score += tolerance_points[loss_tolerance]
    reasons.append(f"{loss_tolerance} tolerance for investment losses")

    experience_points = {"Beginner": 5, "Some experience": 12, "Experienced": 18}
    score += experience_points[experience]
    reasons.append(f"{experience} investment experience")

    stability_points = {"Unstable": 3, "Moderate": 8, "Stable": 15}
    score += stability_points[income_stability]
    reasons.append(f"{income_stability.lower()} income stability")

    if age < 30:
        score += 10
    elif age < 50:
        score += 7
    else:
        score += 3

    if goal == "Capital preservation":
        score -= 15
    elif goal == "Long-term growth":
        score += 8

    score = int(np.clip(score, 0, 100))

    # Loss tolerance is a guardrail: a low tolerance should not be overridden
    # by other answers.
    if loss_tolerance == "Low" or goal == "Capital preservation" or score < 35:
        category = "Conservative"
    elif score < 68:
        category = "Moderate"
    else:
        category = "Aggressive"

    return category, score, reasons


def get_target_allocation(risk_profile: str, islamic_mode: bool) -> dict:
    """Return a copy of the illustrative target allocation."""
    # The same high-level asset buckets are used in both modes. In Islamic
    # mode, the app changes the labels and warns that each product needs review.
    return dict(MODEL_PORTFOLIOS[risk_profile])


def calculate_expected_return(allocation: dict) -> float:
    return sum(
        (allocation[asset] / 100) * ASSET_ASSUMPTIONS[asset]["return"]
        for asset in allocation
    )


def calculate_portfolio_volatility(allocation: dict) -> float:
    """
    Simplified volatility estimate assuming zero correlation between assets.
    This is a teaching approximation, not a full covariance model.
    """
    variance = sum(
        ((allocation[asset] / 100) * ASSET_ASSUMPTIONS[asset]["volatility"]) ** 2
        for asset in allocation
    )
    return float(np.sqrt(variance))


def allocation_table(amount: float, allocation: dict, islamic_mode: bool) -> pd.DataFrame:
    rows = []
    for asset, weight in allocation.items():
        label = ISLAMIC_LABELS[asset] if islamic_mode else asset
        rows.append({
            "Asset class": label,
            "Allocation (%)": weight,
            "Illustrative amount (PKR)": round(amount * weight / 100, 2),
        })
    return pd.DataFrame(rows)


def simulate_portfolio(amount: float, allocation: dict, years: int) -> pd.DataFrame:
    """Create a hypothetical annual value path using assumed constant returns."""
    annual_return = calculate_expected_return(allocation)
    values = [amount]
    for _ in range(years):
        values.append(values[-1] * (1 + annual_return))
    return pd.DataFrame({
        "Year": list(range(0, years + 1)),
        "Hypothetical portfolio value (PKR)": values,
    })


def calculate_rebalancing(
    portfolio_value: float,
    current_weights: dict,
    target_weights: dict,
) -> pd.DataFrame:
    rows = []
    for asset in target_weights:
        current_value = portfolio_value * current_weights[asset] / 100
        target_value = portfolio_value * target_weights[asset] / 100
        rows.append({
            "Asset class": asset,
            "Current weight (%)": current_weights[asset],
            "Target weight (%)": target_weights[asset],
            "Difference (percentage points)": round(
                current_weights[asset] - target_weights[asset], 2
            ),
            "Illustrative adjustment (PKR)": round(target_value - current_value, 2),
        })
    return pd.DataFrame(rows)


def normalize_weights(weights: dict) -> dict:
    total = sum(weights.values())
    if total <= 0:
        return {asset: 0 for asset in weights}
    return {asset: value / total * 100 for asset, value in weights.items()}



def simulate_with_additional_contributions(
    initial_amount: float,
    annual_return: float,
    years: int,
    contributions: pd.DataFrame,
) -> pd.DataFrame:
    """Compound the initial investment and add deposits at the END of each year."""
    rate = annual_return / 100
    contribution_by_year = {}
    for _, row in contributions.iterrows():
        year = int(row["Year"])
        amount = float(row["Additional investment (PKR)"])
        if 1 <= year <= years and amount > 0:
            contribution_by_year[year] = contribution_by_year.get(year, 0.0) + amount

    balance = float(initial_amount)
    rows = [{"Year": 0, "Opening value (PKR)": balance,
             "Growth (PKR)": 0.0, "Additional investment (PKR)": 0.0,
             "Closing value (PKR)": balance}]
    for year in range(1, years + 1):
        opening = balance
        growth = opening * rate
        contribution = contribution_by_year.get(year, 0.0)
        balance = opening + growth + contribution
        rows.append({
            "Year": year,
            "Opening value (PKR)": opening,
            "Growth (PKR)": growth,
            "Additional investment (PKR)": contribution,
            "Closing value (PKR)": balance,
        })
    return pd.DataFrame(rows)


# ----------------------------- Sidebar -----------------------------

st.sidebar.title("📈 SmartVest")
st.sidebar.caption("Educational Robo-Advisory Prototype")
page = st.sidebar.radio(
    "Navigation",
    [
        "Home",
        "Investor Profile & Risk",
        "Portfolio Recommendation",
        "Dashboard & Performance",
        "Risk Analysis",
        "What-If Simulator",
        "Portfolio Rebalancing",
        "Custom Firms & Sectors",
        "Additional Investments",
        "About & Disclaimer",
    ],
)

st.sidebar.divider()
st.sidebar.caption("All market figures are illustrative assumptions. No live data is used.")


# ----------------------------- Session state -----------------------------

defaults = {
    "investor": {
        "name": "Investor",
        "amount": 100000.0,
        "age": 25,
        "horizon": 8,
        "goal": "Long-term growth",
        "loss_tolerance": "Medium",
        "experience": "Some experience",
        "income_stability": "Moderate",
        "islamic_mode": False,
    },
    "risk_profile": "Moderate",
    "risk_score": 50,
    "allocation": dict(MODEL_PORTFOLIOS["Moderate"]),
}
for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# ----------------------------- Pages -----------------------------

if page == "Home":
    st.title("Welcome to SmartVest")
    st.subheader("Smart Investments. Personalized Portfolios. Better Financial Decisions.")
    st.write(
        "SmartVest is a student-friendly robo-advisory prototype. It demonstrates how "
        "a digital platform can assess an investor's preferences, build an illustrative "
        "diversified portfolio, explain asset allocation and monitor portfolio drift."
    )

    c1, c2, c3 = st.columns(3)
    c1.metric("Investor profile", st.session_state.risk_profile)
    c2.metric("Investment amount", f"PKR {st.session_state.investor['amount']:,.0f}")
    c3.metric("Risk score", f"{st.session_state.risk_score}/100")

    st.markdown("### What you can do")
    col1, col2 = st.columns(2)
    with col1:
        st.markdown(
            "- Complete an investor risk questionnaire\n"
            "- Receive a sample portfolio allocation\n"
            "- Explore Pakistan-focused asset categories\n"
            "- Switch on an Islamic-investment exploration mode"
        )
    with col2:
        st.markdown(
            "- View allocation and hypothetical performance charts\n"
            "- Review simplified risk indicators\n"
            "- Test alternative investment assumptions\n"
            "- Calculate illustrative rebalancing adjustments\n"
            "- Choose your own firms or sectors\n"
            "- Add extra money during an investment plan"
        )
    st.info("Start with **Investor Profile & Risk** in the left navigation.")


elif page == "Investor Profile & Risk":
    st.title("Investor Profile & Risk Assessment")
    st.write("Complete the questionnaire. The risk score is a simplified educational model.")

    inv = st.session_state.investor
    with st.form("investor_form"):
        name = st.text_input("Name or nickname", value=inv["name"])
        amount = st.number_input(
            "Initial investment amount (PKR)",
            min_value=1000.0,
            max_value=1_000_000_000.0,
            value=float(inv["amount"]),
            step=5000.0,
        )
        col1, col2 = st.columns(2)
        with col1:
            age = st.slider("Age", 18, 80, int(inv["age"]))
            horizon = st.selectbox(
                "Investment time horizon",
                [1, 2, 3, 5, 8, 10, 15, 20],
                index=[1, 2, 3, 5, 8, 10, 15, 20].index(inv["horizon"]),
                format_func=lambda x: f"{x} year(s)",
            )
            goal = st.selectbox(
                "Main investment goal",
                ["Capital preservation", "Regular income", "Balanced growth", "Long-term growth"],
                index=["Capital preservation", "Regular income", "Balanced growth", "Long-term growth"].index(inv["goal"]),
            )
        with col2:
            loss_tolerance = st.selectbox(
                "How would you react if your investment temporarily fell by 15%?",
                ["Low", "Medium", "High"],
                index=["Low", "Medium", "High"].index(inv["loss_tolerance"]),
                help="Low = very uncomfortable; High = comfortable accepting substantial fluctuations.",
            )
            experience = st.selectbox(
                "Investment experience",
                ["Beginner", "Some experience", "Experienced"],
                index=["Beginner", "Some experience", "Experienced"].index(inv["experience"]),
            )
            income_stability = st.selectbox(
                "Income stability",
                ["Unstable", "Moderate", "Stable"],
                index=["Unstable", "Moderate", "Stable"].index(inv["income_stability"]),
            )
        islamic_mode = st.checkbox(
            "Enable Islamic investment exploration mode",
            value=bool(inv["islamic_mode"]),
        )
        submitted = st.form_submit_button("Assess my risk profile", type="primary")

    if submitted:
        profile, score, reasons = assess_risk(
            age, horizon, loss_tolerance, experience, income_stability, goal
        )
        st.session_state.investor = {
            "name": name.strip() or "Investor",
            "amount": amount,
            "age": age,
            "horizon": horizon,
            "goal": goal,
            "loss_tolerance": loss_tolerance,
            "experience": experience,
            "income_stability": income_stability,
            "islamic_mode": islamic_mode,
        }
        st.session_state.risk_profile = profile
        st.session_state.risk_score = score
        st.session_state.allocation = get_target_allocation(profile, islamic_mode)
        st.success(f"Assessment completed. Your illustrative risk category is {profile}.")
        st.metric("Risk score", f"{score}/100")
        st.write("Factors considered:", ", ".join(reasons))
        st.warning("This simplified score is for demonstration and is not a validated suitability assessment.")


elif page == "Portfolio Recommendation":
    st.title("Portfolio Recommendation")
    inv = st.session_state.investor
    profile = st.session_state.risk_profile
    allocation = get_target_allocation(profile, inv["islamic_mode"])
    st.session_state.allocation = allocation

    st.write(
        f"Suggested model: **{profile}** | Investment amount: "
        f"**PKR {inv['amount']:,.2f}**"
    )
    if inv["islamic_mode"]:
        st.info(
            "Islamic exploration mode is enabled. These are broad asset categories only. "
            "Verify each fund, security, screening methodology and Shariah certification independently."
        )

    df = allocation_table(inv["amount"], allocation, inv["islamic_mode"])
    st.dataframe(df, use_container_width=True, hide_index=True)

    chart_df = pd.DataFrame({
        "Asset class": list(allocation.keys()),
        "Allocation (%)": list(allocation.values()),
    })
    fig = px.pie(
        chart_df,
        names="Asset class",
        values="Allocation (%)",
        hole=0.42,
        title="Target asset allocation",
    )
    st.plotly_chart(fig, use_container_width=True)

    expected = calculate_expected_return(allocation)
    volatility = calculate_portfolio_volatility(allocation)
    a, b = st.columns(2)
    a.metric("Illustrative weighted return assumption", f"{expected * 100:.2f}% per year")
    b.metric("Simplified volatility estimate", f"{volatility * 100:.2f}%")
    st.caption(
        "These figures are based on editable sample assumptions in the source code. "
        "They are not forecasts, guarantees or current market estimates."
    )


elif page == "Dashboard & Performance":
    st.title("Portfolio Dashboard")
    inv = st.session_state.investor
    allocation = st.session_state.allocation
    amount = float(inv["amount"])
    expected = calculate_expected_return(allocation)
    years = int(inv["horizon"])
    performance = simulate_portfolio(amount, allocation, years)
    ending_value = float(performance.iloc[-1, 1])
    gain = ending_value - amount

    c1, c2, c3 = st.columns(3)
    c1.metric("Initial investment", f"PKR {amount:,.0f}")
    c2.metric("Hypothetical value after {0} years".format(years), f"PKR {ending_value:,.0f}")
    c3.metric("Hypothetical gain", f"PKR {gain:,.0f}", f"{(gain / amount) * 100:.1f}%")

    fig = px.line(
        performance,
        x="Year",
        y="Hypothetical portfolio value (PKR)",
        markers=True,
        title="Hypothetical portfolio growth (constant-return illustration)",
    )
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(performance.round(2), use_container_width=True, hide_index=True)

    st.warning(
        "This chart compounds one constant assumed annual return. It does not model market "
        "volatility, fees, taxes, inflation, deposits, withdrawals or actual historical prices."
    )


elif page == "Risk Analysis":
    st.title("Portfolio Risk Analysis")
    allocation = st.session_state.allocation
    expected = calculate_expected_return(allocation)
    volatility = calculate_portfolio_volatility(allocation)

    c1, c2, c3 = st.columns(3)
    c1.metric("Risk profile", st.session_state.risk_profile)
    c2.metric("Expected return assumption", f"{expected * 100:.2f}%")
    c3.metric("Simplified volatility", f"{volatility * 100:.2f}%")

    risk_df = pd.DataFrame([
        {
            "Asset class": asset,
            "Weight (%)": weight,
            "Return assumption (%)": ASSET_ASSUMPTIONS[asset]["return"] * 100,
            "Volatility assumption (%)": ASSET_ASSUMPTIONS[asset]["volatility"] * 100,
        }
        for asset, weight in allocation.items()
    ])
    st.dataframe(risk_df.round(2), use_container_width=True, hide_index=True)

    st.markdown("### Interpretation")
    st.write(
        "A diversified portfolio spreads exposure across asset categories. Diversification can "
        "reduce concentration risk, but it cannot eliminate the possibility of losses."
    )
    st.write(
        "The volatility estimate assumes zero correlation between asset classes. Real assets "
        "may move together, especially during market stress. A professional model would use "
        "reliable return histories and a covariance matrix."
    )
    st.info("No Value-at-Risk, Sharpe ratio or predictive AI output is claimed by this prototype.")


elif page == "What-If Simulator":
    st.title("What-If Investment Simulator")
    st.write("Change the amount, horizon or assumed annual return to explore hypothetical outcomes.")

    inv = st.session_state.investor
    amount = st.number_input(
        "Investment amount (PKR)",
        min_value=1000.0,
        value=float(inv["amount"]),
        step=5000.0,
        key="whatif_amount",
    )
    years = st.slider("Number of years", 1, 30, int(inv["horizon"]), key="whatif_years")
    annual_return = st.slider(
        "Hypothetical annual return (%)",
        min_value=-20.0,
        max_value=30.0,
        value=float(calculate_expected_return(st.session_state.allocation) * 100),
        step=0.5,
    )
    rate = annual_return / 100
    values = [amount]
    for _ in range(years):
        values.append(values[-1] * (1 + rate))
    sim_df = pd.DataFrame({
        "Year": range(years + 1),
        "Hypothetical value (PKR)": values,
    })
    final_value = values[-1]
    change = final_value - amount

    c1, c2 = st.columns(2)
    c1.metric("Hypothetical ending value", f"PKR {final_value:,.2f}")
    c2.metric("Gain / (loss)", f"PKR {change:,.2f}", f"{change / amount * 100:.2f}%")
    fig = px.line(sim_df, x="Year", y="Hypothetical value (PKR)", markers=True)
    st.plotly_chart(fig, use_container_width=True)
    st.caption("The return is user-entered and constant each year. This is not a forecast.")


elif page == "Portfolio Rebalancing":
    st.title("Portfolio Rebalancing")
    st.write(
        "Enter your current portfolio weights. The app compares them with the target model "
        "and estimates the amount to add to or reduce from each category."
    )
    target = st.session_state.allocation
    st.write(f"Current target profile: **{st.session_state.risk_profile}**")
    portfolio_value = st.number_input(
        "Current total portfolio value (PKR)",
        min_value=0.0,
        value=float(st.session_state.investor["amount"]),
        step=5000.0,
    )

    st.markdown("### Enter current allocation percentages")
    cols = st.columns(2)
    current = {}
    for i, asset in enumerate(ASSET_CLASSES):
        with cols[i % 2]:
            current[asset] = st.number_input(
                f"{asset} (%)",
                min_value=0.0,
                max_value=100.0,
                value=float(target[asset]),
                step=1.0,
                key=f"rebalance_{asset}",
            )

    total = sum(current.values())
    if total <= 0:
        st.error("The total current allocation must be greater than zero.")
    else:
        normalized = normalize_weights(current)
        st.caption(f"Entered total: {total:.2f}%. The app normalizes weights to 100% for comparison.")
        result = calculate_rebalancing(portfolio_value, normalized, target)
        st.dataframe(result, use_container_width=True, hide_index=True)
        st.write(
            "A positive adjustment means the target model would require an increase in that "
            "asset category; a negative adjustment means a reduction. This is a mathematical "
            "illustration, not a trade instruction."
        )



elif page == "Custom Firms & Sectors":
    st.title("Build Your Own Firm or Sector Portfolio")
    st.write(
        "Choose the firms or sectors you want to explore, set your own portfolio weights, "
        "and enter illustrative annual return assumptions. This page does not fetch live "
        "prices or verify listed-company information."
    )

    selection_type = st.radio(
        "What would you like to select?",
        ["Individual Firms", "Industries / Sectors"],
        horizontal=True,
    )
    st.caption(
        "Enter one name per line. You can type any firm or sector you want; the app does not "
        "automatically verify whether a firm is currently listed on the Pakistan Stock Exchange."
    )
    names_text = st.text_area(
        "Enter your selected firms or sectors (one per line)",
        value="",
        placeholder="Example firms:\nFirm A\nFirm B\nFirm C\n\nOr sectors:\nBanking\nCement\nTechnology",
        height=130,
        key="custom_selection_names",
    )
    names = list(dict.fromkeys(
        line.strip() for line in names_text.splitlines() if line.strip()
    ))

    if names:
        default_weight = round(100 / len(names), 2)
        custom_rows = pd.DataFrame({
            "Firm / Sector": names,
            "Portfolio weight (%)": [default_weight] * len(names),
            "Assumed annual return (%)": [10.0] * len(names),
        })
        st.markdown("### Set your portfolio weights and return assumptions")
        edited = st.data_editor(
            custom_rows,
            use_container_width=True,
            hide_index=True,
            num_rows="fixed",
            column_config={
                "Firm / Sector": st.column_config.TextColumn(
                    "Firm / Sector", disabled=True
                ),
                "Portfolio weight (%)": st.column_config.NumberColumn(
                    "Portfolio weight (%)", min_value=0.0, max_value=100.0, step=1.0
                ),
                "Assumed annual return (%)": st.column_config.NumberColumn(
                    "Assumed annual return (%)", min_value=-100.0, max_value=100.0, step=0.5
                ),
            },
            key="custom_firm_sector_editor",
        )
        total_weight = float(edited["Portfolio weight (%)"].sum())
        st.metric("Total portfolio weight", f"{total_weight:.2f}%")

        if not np.isclose(total_weight, 100.0, atol=0.01):
            st.warning("Your portfolio weights must add up to exactly 100% before the summary is calculated.")
        elif (edited["Portfolio weight (%)"] < 0).any():
            st.error("Portfolio weights cannot be negative.")
        else:
            edited = edited.copy()
            edited["Weighted return contribution (%)"] = (
                edited["Portfolio weight (%)"] * edited["Assumed annual return (%)"] / 100
            )
            weighted_return = float(edited["Weighted return contribution (%)"].sum())
            st.success(f"Your illustrative weighted annual return assumption is {weighted_return:.2f}%.")
            st.dataframe(edited.round(2), use_container_width=True, hide_index=True)

            pie = px.pie(
                edited,
                names="Firm / Sector",
                values="Portfolio weight (%)",
                hole=0.4,
                title=f"Your custom {selection_type.lower()} allocation",
            )
            st.plotly_chart(pie, use_container_width=True)

            custom_amount = st.number_input(
                "Amount allocated to this custom portfolio (PKR)",
                min_value=1000.0,
                value=float(st.session_state.investor["amount"]),
                step=5000.0,
                key="custom_portfolio_amount",
            )
            value_years = st.slider(
                "Simulation period (years)", 1, 30,
                int(st.session_state.investor["horizon"]),
                key="custom_portfolio_years",
            )
            projected_value = custom_amount * (1 + weighted_return / 100) ** value_years
            col_a, col_b = st.columns(2)
            col_a.metric("Illustrative ending value", f"PKR {projected_value:,.2f}")
            col_b.metric("Illustrative gain / (loss)", f"PKR {projected_value - custom_amount:,.2f}")
            st.caption(
                "This is a user-entered constant-return scenario, not a forecast. "
                "Firm and sector names are user supplied; no live financial data, company "
                "fundamentals, valuations, or suitability checks are performed."
            )
    else:
        st.info("Enter at least one firm or sector above to start building your custom portfolio.")


elif page == "Additional Investments":
    st.title("Add Money During Your Investment Period")
    st.write(
        "You do not have to invest only once. Add one or more extra deposits at different "
        "years during your existing investment plan and see how they change the hypothetical result."
    )

    inv = st.session_state.investor
    initial_amount = st.number_input(
        "Original investment amount (PKR)",
        min_value=1000.0,
        value=float(inv["amount"]),
        step=5000.0,
        key="midterm_initial_amount",
    )
    total_years = st.slider(
        "Total portfolio period (years)", 1, 30, int(inv["horizon"]),
        key="midterm_total_years",
    )
    default_rate = calculate_expected_return(st.session_state.allocation) * 100
    annual_rate = st.number_input(
        "Illustrative annual return assumption (%)",
        min_value=-100.0,
        max_value=100.0,
        value=float(round(default_rate, 2)),
        step=0.5,
        key="midterm_annual_rate",
    )

    st.markdown("### Enter additional investments")
    st.write(
        "Add a row for every extra deposit. For example, enter Year 4 and PKR 50,000 "
        "if you add money after the fourth year. Deposits are assumed to be made at the "
        "END of the selected year."
    )
    starting_rows = pd.DataFrame({
        "Year": [1],
        "Additional investment (PKR)": [0.0],
    })
    deposits = st.data_editor(
        starting_rows,
        use_container_width=True,
        hide_index=True,
        num_rows="dynamic",
        column_config={
            "Year": st.column_config.NumberColumn(
                "Year", min_value=1, max_value=total_years, step=1, format="%d"
            ),
            "Additional investment (PKR)": st.column_config.NumberColumn(
                "Additional investment (PKR)", min_value=0.0, step=1000.0,
                format="%.2f"
            ),
        },
        key="additional_deposits_editor",
    )

    valid_years = deposits["Year"].dropna()
    invalid_year = ((valid_years < 1) | (valid_years > total_years)).any()
    invalid_amount = (deposits["Additional investment (PKR)"].fillna(0) < 0).any()

    if invalid_year:
        st.error(f"Each deposit year must be between 1 and {total_years}.")
    elif invalid_amount:
        st.error("Additional investment amounts cannot be negative.")
    else:
        result = simulate_with_additional_contributions(
            initial_amount, annual_rate, total_years, deposits.fillna(0)
        )
        total_extra = float(deposits["Additional investment (PKR)"].fillna(0).sum())
        final_value = float(result.iloc[-1]["Closing value (PKR)"])
        total_paid_in = initial_amount + total_extra

        m1, m2, m3 = st.columns(3)
        m1.metric("Total amount invested", f"PKR {total_paid_in:,.2f}")
        m2.metric("Hypothetical ending value", f"PKR {final_value:,.2f}")
        m3.metric("Illustrative gain / (loss)", f"PKR {final_value - total_paid_in:,.2f}")

        line = px.line(
            result,
            x="Year",
            y="Closing value (PKR)",
            markers=True,
            title="Portfolio value including additional deposits",
        )
        st.plotly_chart(line, use_container_width=True)
        st.dataframe(result.round(2), use_container_width=True, hide_index=True)
        st.caption(
            "Calculation convention: the original investment compounds from year 0. "
            "Each additional deposit is added at the end of its selected year and compounds "
            "from the following year onward. Actual investment returns vary; fees, taxes, "
            "inflation, withdrawals, and market-price movements are not included."
        )

elif page == "About & Disclaimer":
    st.title("About SmartVest")
    st.write(
        "SmartVest demonstrates the main workflow of a robo-advisory investment portfolio tool: "
        "investor profiling, model portfolio selection, asset allocation, dashboard reporting, "
        "risk explanation, scenario simulation and rebalancing."
    )
    st.markdown("### Current prototype limitations")
    st.markdown(
        "- No live market prices or external financial data feeds.\n"
        "- No user authentication or database storage.\n"
        "- No broker connection, account aggregation or trade execution.\n"
        "- No validated investment suitability model.\n"
        "- No regulatory, tax, legal or Shariah certification."
    )
    st.markdown("### Suggested future improvements")
    st.markdown(
        "- Add secure login and database storage.\n"
        "- Import verified historical price data from a permitted source.\n"
        "- Estimate covariance and portfolio risk using historical returns.\n"
        "- Add fees, taxes, inflation and regular contributions.\n"
        "- Add audited Shariah-screening data for Islamic investment mode.\n"
        "- Conduct security, privacy and regulatory reviews before public use."
    )
    st.error(
        "DISCLAIMER: SmartVest is an educational project, not an investment adviser. "
        "All allocations, assumptions, projections and calculations are illustrative. "
        "They are not a recommendation to buy or sell any security or financial product. "
        "Investment values can fall as well as rise, and users may lose money."
    )

st.sidebar.divider()
st.sidebar.caption(f"Prototype date: {date.today().isoformat()}")
