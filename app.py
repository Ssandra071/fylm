"""Fylm interface for comparing production options and their assumptions."""

import html
import json
import os
from pathlib import Path

import pandas as pd
import streamlit as st
from PIL import Image
from streamlit.errors import StreamlitSecretNotFoundError

from engine import (
    ConsumptionLine,
    Scenario,
    ScenarioComparison,
    ScenarioResult,
    compare_scenarios,
    factors_from_rows,
)
from styles import apply_styles


ROOT = Path(__file__).parent
LOGO_PATH = ROOT / "assets" / "logo.png"
DEMO = json.loads((ROOT / "data" / "demo_case.json").read_text(encoding="utf-8"))
FACTOR_COLUMNS = [
    "source",
    "unit",
    "kg_co2e_per_unit",
    "origin",
    "year",
    "link",
    "status",
]

PAGE_ICON = Image.open(LOGO_PATH).copy() if LOGO_PATH.is_file() else "🎞️"
st.set_page_config(page_title="Fylm | Sustainable production", page_icon=PAGE_ICON, layout="wide")


def initialize_session() -> None:
    """Prepare session data without saving user edits to disk."""
    if (
        "factor_table" not in st.session_state
        or not set(FACTOR_COLUMNS).issubset(st.session_state.factor_table.columns)
    ):
        st.session_state.factor_table = pd.read_csv(
            ROOT / "data" / "factors.csv",
            dtype={"year": "string", "link": "string"},
        )
    if "data_mode" not in st.session_state:
        st.session_state.data_mode = "Demo"
    if "project_selector" not in st.session_state:
        st.session_state.project_selector = "The Jungle Echo · Demo"
    if "project_phase" not in st.session_state:
        st.session_state.project_phase = "Production"
    if "calculation" not in st.session_state:
        st.session_state.calculation = None
    if "track_target" not in st.session_state:
        st.session_state.track_target = float(DEMO["track"]["objective_t_co2e"])
    if "scenario_count" not in st.session_state:
        st.session_state.scenario_count = 3
    if "line_count" not in st.session_state:
        st.session_state.line_count = 1


def sync_project_from_mode() -> None:
    """Keep the project selector aligned with the selected data mode."""
    st.session_state.project_selector = (
        "The Jungle Echo · Demo"
        if st.session_state.data_mode == "Demo"
        else "Generic production"
    )


def sync_mode_from_project() -> None:
    """Selecting the demo project activates its precomputed values."""
    st.session_state.data_mode = (
        "Demo"
        if st.session_state.project_selector == "The Jungle Echo · Demo"
        else "Calculation"
    )


def load_demo_case() -> None:
    """Keep the project selector in sync when loading the demo."""
    st.session_state.data_mode = "Demo"
    st.session_state.project_selector = "The Jungle Echo · Demo"


def active_factors() -> list:
    """Validate edited factors before using them in a calculation."""
    table = st.session_state.factor_table
    rows = table.astype(object).where(pd.notna(table), None).to_dict(orient="records")
    return factors_from_rows(table.columns, rows)


def render_factor_status() -> None:
    """Show which factors were used and whether they are verified."""
    if st.session_state.data_mode == "Demo":
        st.caption(
            "Demo mode: these illustrative results are precomputed; the editable "
            "factor table was not used."
        )
        return
    used = {}
    calculation = st.session_state.calculation
    if not calculation:
        st.caption("Used factors and their verification status will appear here after calculation.")
        return
    for comparison in calculation["comparisons"]:
        for line in comparison.result.lines:
            used[(line.factor.source, line.factor.unit)] = line.factor
    if used:
        rows = [
            {
                "Source": factor.source,
                "Unit": factor.unit,
                "kg CO2e per unit": factor.kg_co2e_per_unit,
                "Origin": factor.origin,
                "Year": factor.year,
                "Status": factor.status or "PENDING VERIFICATION",
            }
            for factor in used.values()
        ]
        st.caption("Emission factors used for this calculation:")
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    else:
        st.caption("No consumption was entered, so no emission factors were applied.")


def render_assumptions(result: ScenarioResult) -> None:
    """Show the quantities, costs, and factors behind a result."""
    with st.expander(f"Assumptions and factors used — {result.name}"):
        st.write(f"Entered cost: **€{result.cost_eur:,.2f}**.")
        if result.notes:
            st.write(f"Notes: {result.notes}")
        if not result.lines:
            st.info("No consumption lines were added, so calculated emissions are 0.")
        else:
            rows = [
                {
                    "Source": line.source,
                    "Quantity": line.quantity,
                    "Unit": line.unit,
                    "kg CO2e per unit": line.factor.kg_co2e_per_unit,
                    "Calculated kg CO2e": line.kg_co2e,
                    "Origin": line.factor.origin,
                    "Year": line.factor.year,
                    "Status": line.factor.status or "PENDING VERIFICATION",
                }
                for line in result.lines
            ]
            st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
        st.caption("Formula: quantity × emission factor. 1,000 kg = 1 tonne.")


def demo_department_table() -> pd.DataFrame:
    """Add the explicit JSON total without summing or recalculating demo values."""
    totals = DEMO["totals"]
    rows = [
        *DEMO["departments"],
        {
            "department": "TOTAL",
            "conventional_t_co2e": totals["conventional_t_co2e"],
            "fylm_t_co2e": totals["fylm_t_co2e"],
            "saved_t_co2e": totals["saved_t_co2e"],
            "conventional_cost_eur": totals["conventional_cost_eur"],
            "fylm_cost_eur": totals["fylm_cost_eur"],
        },
    ]
    return pd.DataFrame(rows)


def demo_comparisons() -> list[dict]:
    """Return demo comparisons directly without using the calculation engine."""
    scenarios = DEMO["energy_scenarios"]
    return [
        {
            "name": item["name"],
            "emissions_t_co2e": item["emissions_t_co2e"],
            "cost_eur": item["cost_eur"],
            "delta_t": item["delta_t_co2e_vs_base"],
            "delta_cost": item["delta_cost_eur_vs_base"],
            "notes": item["notes"],
        }
        for item in scenarios
    ]


def recommendation(
    comparisons: list[ScenarioComparison], max_overrun_percent: float
) -> tuple[ScenarioComparison, ScenarioResult]:
    """Pick the lowest-CO2e option within the accepted cost increase."""
    base = comparisons[0].result
    cost_limit = base.cost_eur * (1 + max_overrun_percent / 100)
    eligible = [item for item in comparisons if item.result.cost_eur <= cost_limit]
    best = min(
        eligible,
        key=lambda item: (item.result.emissions_t_co2e, item.result.cost_eur),
    )
    return best, base


def render_tradeoffs(comparisons: list[ScenarioComparison]) -> None:
    """Clearly flag any greener option that also costs more."""
    base = comparisons[0].result
    greener_costlier = [
        item
        for item in comparisons[1:]
        if item.result.emissions_t_co2e < base.emissions_t_co2e
        and item.result.cost_eur > base.cost_eur
    ]
    pair_rows = []
    for first_index, first in enumerate(comparisons):
        for second in comparisons[first_index + 1 :]:
            options = (first.result, second.result)
            greener = min(options, key=lambda item: item.emissions_t_co2e)
            dirtier = max(options, key=lambda item: item.emissions_t_co2e)
            avoided = dirtier.emissions_t_co2e - greener.emissions_t_co2e
            extra = greener.cost_eur - dirtier.cost_eur
            if avoided > 0 and extra > 0:
                pair_rows.append(
                    {
                        "Reference option": dirtier.name,
                        "Greener option": greener.name,
                        "t CO2e avoided": avoided,
                        "Additional cost (€)": extra,
                        "Cost per tonne avoided (€)": extra / avoided,
                    }
                )

    if pair_rows:
        st.warning("Visible trade-off: at least one lower-emission option costs more.")
    if greener_costlier:
        st.warning("Trade-off vs. base: some lower-emission options cost more.")
        for item in greener_costlier:
            avoided = base.emissions_t_co2e - item.result.emissions_t_co2e
            extra_cost = item.result.cost_eur - base.cost_eur
            per_tonne = extra_cost / avoided if avoided > 0 else 0
            st.write(
                f"**{item.result.name}:** avoids {avoided:.2f} t CO2e and adds "
                f"€{extra_cost:,.2f} (€{per_tonne:,.0f} per tonne avoided vs. the base)."
            )

    st.caption("Additional cost per tonne avoided between greener, more expensive options:")
    if pair_rows:
        st.dataframe(pd.DataFrame(pair_rows), hide_index=True, width="stretch")
    else:
        st.write("There are no greener, more expensive option pairs in these results.")


def render_demo_comparator() -> None:
    """Show exact fictional demo values without recalculating them."""
    scenarios = demo_comparisons()
    recommended = DEMO["recommended_energy_scenario"]
    st.subheader("Shoot energy options")
    st.info("These are the presentation's precomputed demo values; the editable factor table is not applied.")

    frame = pd.DataFrame(scenarios).set_index("name")
    left, right = st.columns(2)
    with left:
        st.markdown("**CO2e (tonnes)**")
        st.bar_chart(frame[["emissions_t_co2e"]], color="#6DAA45")
    with right:
        st.markdown("**Cost (€)**")
        st.bar_chart(frame[["cost_eur"]], color="#0F3D0F")

    st.dataframe(
        pd.DataFrame(
            [
                {
                    "Option": item["name"],
                    "CO2e (tonnes)": item["emissions_t_co2e"],
                    "Cost (€)": item["cost_eur"],
                    "CO2e change vs. base (tonnes)": item["delta_t"],
                    "Cost change vs. base (€)": item["delta_cost"],
                    "Recommendation": (
                        "RECOMMENDED"
                        if item["name"] == DEMO["recommended_energy_scenario"]["name"]
                        else ""
                    ),
                    "Notes": item["notes"],
                }
                for item in scenarios
            ]
        ),
        hide_index=True,
        width="stretch",
    )
    st.markdown(
        f'<span class="fylm-recommended">RECOMMENDED</span> '
        f'<div class="fylm-result-line"><strong>{html.escape(recommended["name"])}:</strong> '
        f'−49% CO2e and €2,500 less than the base plan.</div>',
        unsafe_allow_html=True,
    )
    render_ai_explainer(
        {
            "mode": "Precomputed demo case; no emission factors were applied.",
            "recommendation": DEMO["recommended_energy_scenario"],
            "final_tradeoff": DEMO["energy_tradeoff"],
            "options": [
                {
                    "name": item["name"],
                    "co2e_tonnes": item["emissions_t_co2e"],
                    "cost_eur": item["cost_eur"],
                    "co2e_change_vs_base_tonnes": item["delta_t"],
                    "cost_change_vs_base_eur": item["delta_cost"],
                    "notes": item["notes"],
                }
                for item in scenarios
            ],
        }
    )
    st.success(
        f"Recommended in the demo: **{recommended['name']}** — "
        f"{recommended['reason']}"
    )
    st.warning(
        f"Trade-off: the greenest option, **{scenarios[-1]['name']}**, avoids "
        f"{DEMO['energy_tradeoff']['extra_t_co2e_avoided']:.1f} additional tonnes, "
        f"but costs €{DEMO['energy_tradeoff']['extra_cost_eur']:,.0f} more "
        f"(about €{DEMO['energy_tradeoff']['approx_cost_per_extra_tonne_eur']:,.0f} "
        "per extra tonne avoided). Grid access is required."
    )
    st.caption(
        "The demo recommendation balances a meaningful CO2e reduction with lower "
        "cost than the base option."
    )


def render_calculation_form(factors: list) -> None:
    """Collect 2–4 generic options and calculate their results."""
    if not factors:
        st.warning("Add at least one valid factor in “Factors & assumptions” before calculating.")
        return

    st.markdown(
        "Compare any production decision: energy, transport, location, materials, or post-production."
    )
    scenario_count = st.select_slider(
        "Number of options",
        options=[2, 3, 4],
        key="scenario_count",
    )
    line_count = st.number_input(
        "Consumption lines per option",
        min_value=1,
        max_value=6,
        step=1,
        key="line_count",
        help="Every option uses this many lines. Set a quantity to 0 if it does not apply.",
    )
    max_overrun = st.number_input(
        "Maximum acceptable cost increase vs. base (%)",
        min_value=0,
        max_value=100,
        value=10,
        step=1,
        key="max_overrun",
        help="The recommendation picks the lowest-CO2e option within this limit.",
    )

    factor_options = [f"{factor.source} · {factor.unit}" for factor in factors]
    with st.form("scenario_form"):
        submitted_scenarios = []
        for scenario_index in range(scenario_count):
            default_name = "Base plan" if scenario_index == 0 else f"Option {scenario_index}"
            with st.expander(default_name, expanded=scenario_index == 0):
                name = st.text_input("Option name", value=default_name, key=f"name_{scenario_index}")
                cost = st.number_input(
                    "Estimated cost (€)",
                    min_value=0.0,
                    step=100.0,
                    key=f"cost_{scenario_index}",
                )
                notes = st.text_input(
                    "Notes (optional)",
                    key=f"notes_{scenario_index}",
                    help="Use general notes only. Do not include confidential information.",
                )
                consumptions = []
                for line_index in range(int(line_count)):
                    selected_factor = st.selectbox(
                        f"Source · unit — line {line_index + 1}",
                        factor_options,
                        key=f"factor_{scenario_index}_{line_index}",
                    )
                    quantity = st.number_input(
                        f"Quantity — line {line_index + 1}",
                        min_value=0.0,
                        step=1.0,
                        key=f"quantity_{scenario_index}_{line_index}",
                    )
                    source, unit = selected_factor.rsplit(" · ", maxsplit=1)
                    consumptions.append(ConsumptionLine(source, quantity, unit))
                submitted_scenarios.append((name, tuple(consumptions), cost, notes))

        calculate = st.form_submit_button("Calculate and compare", type="primary")

    if calculate:
        try:
            for name, lines, _, _ in submitted_scenarios:
                if not any(line.quantity > 0 for line in lines):
                    raise ValueError(
                        f"Enter at least one quantity greater than 0 for “{name}”."
                    )
            scenarios = [
                Scenario(name=name, consumptions=lines, cost_eur=cost, notes=notes)
                for name, lines, cost, notes in submitted_scenarios
            ]
            comparisons = compare_scenarios(scenarios, factors)
            best, base = recommendation(comparisons, float(max_overrun))
            st.session_state.calculation = {
                "comparisons": comparisons,
                "base_name": base.name,
                "recommended_name": best.result.name,
                "max_overrun": float(max_overrun),
            }
            st.success("Results updated.")
        except ValueError as error:
            st.session_state.calculation = None
            st.error(f"Could not calculate: {error}")


def render_calculation_results() -> None:
    """Show charts, the recommendation, trade-offs, and calculation assumptions."""
    calculation = st.session_state.calculation
    if not calculation:
        st.info("Complete the form and select “Calculate and compare” to see results.")
        return

    comparisons = calculation["comparisons"]
    best = next(
        item
        for item in comparisons
        if item.result.name == calculation["recommended_name"]
    )
    base = next(item.result for item in comparisons if item.result.name == calculation["base_name"])
    left, right = st.columns(2)
    chart_data = pd.DataFrame(
        [
            {
                "Option": item.result.name,
                "CO2e (tonnes)": item.result.emissions_t_co2e,
                "Cost (€)": item.result.cost_eur,
            }
            for item in comparisons
        ]
    ).set_index("Option")
    with left:
        st.markdown("**CO2e by option (tonnes)**")
        st.bar_chart(chart_data[["CO2e (tonnes)"]], color="#6DAA45")
    with right:
        st.markdown("**Cost by option (€)**")
        st.bar_chart(chart_data[["Cost (€)"]], color="#0F3D0F")

    st.success(
        f"Recommendation: **{best.result.name}** has the lowest footprint among "
        f"options within the cost-increase limit ({calculation['max_overrun']:.0f}% "
        "above the base). Ties go to the lower-cost option."
    )
    st.markdown(
        f'<span class="fylm-recommended">RECOMMENDED</span> '
        f'<div class="fylm-result-line"><strong>{html.escape(best.result.name)}:</strong> '
        f'{(base.emissions_t_co2e - best.result.emissions_t_co2e):.2f} t CO2e and '
        f'{(base.cost_eur - best.result.cost_eur):,.0f} € saved vs. the base plan.</div>',
        unsafe_allow_html=True,
    )
    st.caption(
        f"Compared with **{base.name}**. The base remains eligible if greener "
        "options exceed the cost limit."
    )
    rows = []
    for item in comparisons:
        rows.append(
            {
                "Option": item.result.name,
                "CO2e (tonnes)": item.result.emissions_t_co2e,
                "Cost (€)": item.result.cost_eur,
                "CO2e change vs. base (tonnes)": item.delta_t_co2e_vs_base,
                "Cost change vs. base (€)": item.delta_cost_eur_vs_base,
                "Recommendation": (
                    "RECOMMENDED"
                    if item.result.name == calculation["recommended_name"]
                    else ""
                ),
                "Notes": item.result.notes,
            }
        )
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    render_tradeoffs(comparisons)
    render_factor_status()
    for item in comparisons:
        render_assumptions(item.result)
    render_ai_explainer(
        {
            "mode": "Calculation using editable factors.",
            "criterion": (
                f"Lowest CO2e within a maximum cost increase of "
                f"{calculation['max_overrun']:.0f}% above the base option."
            ),
            "options": [
                {
                    "name": item.result.name,
                    "co2e_tonnes": round(item.result.emissions_t_co2e, 4),
                    "cost_eur": round(item.result.cost_eur, 2),
                    "notes": item.result.notes,
                    "consumption_and_factors": [
                        {
                            "source": line.source,
                            "quantity": line.quantity,
                            "unit": line.unit,
                            "kg_co2e_per_unit": line.factor.kg_co2e_per_unit,
                            "factor_status": line.factor.status,
                        }
                        for line in item.result.lines
                    ],
                }
                for item in comparisons
            ],
        }
    )


def get_anthropic_key() -> str | None:
    """Read the API key from the environment or Streamlit secrets."""
    key = os.getenv("ANTHROPIC_API_KEY")
    if key:
        return key
    try:
        return st.secrets["ANTHROPIC_API_KEY"]
    except (KeyError, StreamlitSecretNotFoundError):
        return None


def render_ai_explainer(
    payload: dict,
) -> None:
    """Send generic scenario data to Claude only after the user clicks the button."""
    api_key = get_anthropic_key()
    st.markdown("#### AI explanation")
    st.caption(
        "When used, option names, quantities, factors, approximate costs, and notes "
        "are sent to Anthropic for an explanation."
    )
    clicked = st.button("Explain results", disabled=not api_key)
    if not api_key:
        st.info(
            "Set ANTHROPIC_API_KEY as an environment variable or in "
            ".streamlit/secrets.toml to enable this button. The rest of the app works without AI."
        )
        return
    if not clicked:
        return

    try:
        from anthropic import APIError, Anthropic

        client = Anthropic(api_key=api_key, timeout=30, max_retries=1)
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=1000,
            system=(
                "You advise audiovisual producers. Explain in plain English without jargon. "
                "Use only the provided data: do not invent numbers or claim pending factors "
                "are official. Acknowledge uncertainty."
            ),
            messages=[
                {
                    "role": "user",
                    "content": (
                        "Explain these results for a producer: (1) which option makes "
                        "sense and why, (2) the 2–3 assumptions most likely to change the "
                        "conclusion, (3) the cost/emissions trade-off, and (4) which data "
                        "would improve the estimate. Say when evidence is insufficient. Data:\n"
                        + json.dumps(payload, ensure_ascii=False)
                    ),
                }
            ],
        )
        explanation = "\n".join(
            block.text for block in response.content if getattr(block, "type", "") == "text"
        )
        st.markdown(explanation or "The response did not include any text.")
    except ImportError:
        st.error("The anthropic package is missing. Install the dependencies in requirements.txt.")
    except APIError as error:
        st.error(f"Claude could not respond ({type(error).__name__}). Check the API key and try again.")


def render_shoot_impact() -> None:
    """Highlight the estimate and progress toward the project target."""
    target = float(st.session_state.track_target)
    has_result = st.session_state.data_mode == "Demo" or bool(st.session_state.calculation)

    if st.session_state.data_mode == "Demo":
        current = float(DEMO["track"]["estimated_t_co2e"])
        co2_saved = f"−{DEMO['summary']['co2e_saved_percent']}%"
        cost_saved = f"−€{DEMO['summary']['cost_saved_eur']:,.0f}"
        if target == float(DEMO["track"]["objective_t_co2e"]):
            progress_message = f"{DEMO['track']['below_objective_percent']}% below target"
        elif current <= target:
            progress_message = f"{(target - current) / target * 100:.0f}% below target"
        else:
            progress_message = f"{(current - target) / target * 100:.0f}% above target"
    elif st.session_state.calculation:
        comparisons = st.session_state.calculation["comparisons"]
        base = comparisons[0].result
        recommended = next(
            item.result
            for item in comparisons
            if item.result.name == st.session_state.calculation["recommended_name"]
        )
        current = recommended.emissions_t_co2e
        avoided = base.emissions_t_co2e - current
        co2_percent = avoided / base.emissions_t_co2e * 100 if base.emissions_t_co2e else 0
        co2_saved = f"{co2_percent:+.0f}%"
        cost_saved = f"{base.cost_eur - recommended.cost_eur:+,.0f} €"
        if current <= target:
            progress_message = f"{(target - current) / target * 100:.0f}% below target"
        else:
            progress_message = f"{(current - target) / target * 100:.0f}% above target"
    else:
        current = 0.0
        co2_saved = "—"
        cost_saved = "—"
        progress_message = "Add alternatives to see your estimate"

    progress_percent = min(max(current / target * 100 if target else 0, 0), 100)
    total = f"{current:.1f}" if st.session_state.data_mode == "Demo" else f"{current:.2f}"
    total_text = f"{total} <small>t CO2e</small>" if has_result else "—"
    target_text = f"{target:.1f} t target" if has_result else f"Target: {target:.1f} t CO2e"
    sector_value = (
        f"{DEMO['summary']['vs_sector_percent']}%"
        if st.session_state.data_mode == "Demo"
        else "—"
    )

    st.markdown(
        f"""
        <section class="fylm-hero">
          <div class="fylm-hero-content">
            <div class="fylm-hero-kicker">Shoot Impact</div>
            <div class="fylm-hero-total">{total_text}</div>
            <div class="fylm-hero-context">{html.escape(progress_message)} · {html.escape(target_text)}</div>
            <meter class="fylm-progress-meter" min="0" max="100" value="{progress_percent:.2f}">
              {progress_percent:.2f}%
            </meter>
            <div class="fylm-hero-minis">
              <div class="fylm-mini">
                <span class="fylm-mini-label">CO2e saved</span>
                <strong class="fylm-mini-value">{html.escape(co2_saved)}</strong>
              </div>
              <div class="fylm-mini">
                <span class="fylm-mini-label">Cost saved</span>
                <strong class="fylm-mini-value">{html.escape(cost_saved)}</strong>
              </div>
              <div class="fylm-mini">
                <span class="fylm-mini-label">Vs. sector average</span>
                <strong class="fylm-mini-value">{html.escape(sector_value)}</strong>
              </div>
            </div>
          </div>
        </section>
        """,
        unsafe_allow_html=True,
    )


def render_summary() -> None:
    """Show the demo summary or totals from the latest calculation."""
    st.header("Summary · ANALYSE")
    render_shoot_impact()
    if st.session_state.data_mode == "Demo":
        summary = DEMO["summary"]
        columns = st.columns(3)
        columns[0].metric("CO2e saved", f"{summary['co2e_saved_percent']}%")
        columns[1].metric(
            "Cost saved",
            f"€{summary['cost_saved_eur']:,.0f}",
            delta=f"−{summary['cost_saved_percent']}%",
        )
        columns[2].metric("Vs. sector average", f"{summary['vs_sector_percent']}%")

        table = demo_department_table().rename(
            columns={
                "department": "Department",
                "conventional_t_co2e": "Conventional plan (t CO2e)",
                "fylm_t_co2e": "With Fylm (t CO2e)",
                "saved_t_co2e": "Saved (t CO2e)",
                "conventional_cost_eur": "Cost before (€)",
                "fylm_cost_eur": "Cost after (€)",
            }
        )
        st.dataframe(table, hide_index=True, width="stretch")
        chart_table = table[table["Department"] != "TOTAL"]
        left, right = st.columns(2)
        with left:
            st.markdown("**CO2e by department (tonnes)**")
            st.bar_chart(
                chart_table.set_index("Department")[
                    ["Conventional plan (t CO2e)", "With Fylm (t CO2e)"]
                ],
                color=["#DED3B8", "#0F3D0F"],
            )
        with right:
            st.markdown("**Cost by department (€)**")
            st.bar_chart(
                chart_table.set_index("Department")[["Cost before (€)", "Cost after (€)"]],
                color=["#DED3B8", "#0F3D0F"],
            )

        totals = DEMO["totals"]
        st.caption(
            f"Demo total: {totals['conventional_t_co2e']:.1f} t → "
            f"{totals['fylm_t_co2e']:.1f} t CO2e "
            f"(−{totals['saved_t_co2e']:.1f} t); "
            f"€{totals['conventional_cost_eur']:,.0f} → "
            f"€{totals['fylm_cost_eur']:,.0f}."
        )
        catering = next(
            item for item in DEMO["departments"] if item["department"] == "Catering"
        )
        st.warning(
            f"Visible trade-off: Catering saves {catering['saved_t_co2e']:.1f} t CO2e, "
            f"but costs €{catering['fylm_cost_eur'] - catering['conventional_cost_eur']:,.0f} "
            "more (compostable packaging)."
        )
        render_factor_status()
        return

    calculation = st.session_state.calculation
    if not calculation:
        st.info("Go to Comparator and calculate your options to see a summary.")
        return
    comparisons = calculation["comparisons"]
    base = comparisons[0].result
    best = next(
        item.result
        for item in comparisons
        if item.result.name == calculation["recommended_name"]
    )
    saved_t = base.emissions_t_co2e - best.emissions_t_co2e
    saved_eur = base.cost_eur - best.cost_eur
    percent_saved = saved_t / base.emissions_t_co2e * 100 if base.emissions_t_co2e else 0
    columns = st.columns(3)
    columns[0].metric("CO2e saved vs. base", f"{percent_saved:.1f}%")
    columns[1].metric("Cost saved vs. base", f"€{saved_eur:,.0f}")
    columns[2].metric("Vs. sector average", "No data")
    st.caption(
        f"Base plan: {base.emissions_t_co2e:.2f} t and €{base.cost_eur:,.2f}. "
        f"Recommended option: {best.emissions_t_co2e:.2f} t and €{best.cost_eur:,.2f}. "
        "No sector comparison is shown because no verified reference was entered."
    )
    table = pd.DataFrame(
        [
            {
                "Option": item.result.name,
                "CO2e (tonnes)": item.result.emissions_t_co2e,
                "Cost (€)": item.result.cost_eur,
                "CO2e saved vs. base (tonnes)": -item.delta_t_co2e_vs_base,
                "Cost saved vs. base (€)": -item.delta_cost_eur_vs_base,
            }
            for item in comparisons
        ]
    )
    st.dataframe(table, hide_index=True, width="stretch")
    render_factor_status()


def render_factors() -> list | None:
    """Allow in-session factor edits and return the valid rows."""
    st.header("Factors & assumptions")
    st.write(
        "Edit this table for the current session. Changes are not saved to the CSV or a database."
    )
    edited = st.data_editor(
        st.session_state.factor_table,
        key="editable_factors",
        num_rows="dynamic",
        hide_index=True,
        width="stretch",
        column_config={
            "source": st.column_config.TextColumn("Source", required=True),
            "unit": st.column_config.TextColumn("Unit", required=True),
            "kg_co2e_per_unit": st.column_config.NumberColumn(
                "kg CO2e per unit", min_value=0.0, format="%.6f", required=True
            ),
            "origin": st.column_config.TextColumn("Origin"),
            "year": st.column_config.TextColumn("Year"),
            "link": st.column_config.LinkColumn("Source link"),
            "status": st.column_config.TextColumn("Verification status"),
        },
    )
    st.session_state.factor_table = edited.reindex(columns=FACTOR_COLUMNS)
    st.markdown(
        "Suggested sources for replacing the examples: "
        "[DEFRA / UK Government](https://www.gov.uk/government/collections/government-conversion-factors-for-company-reporting), "
        "[ADEME Base Empreinte](https://base-empreinte.ademe.fr/) and "
        "[GHG Protocol](https://ghgprotocol.org/)."
    )
    st.warning(
        "The included values are fictional prototype examples, not official factors. "
        "Keep them marked “PENDING VERIFICATION” until the source, year, and scope are documented."
    )
    try:
        factors = active_factors()
        st.success(f"{len(factors)} valid factors available in this session.")
        return factors
    except ValueError as error:
        st.error(f"Check the table: {error}")
        return None


def render_tracking() -> None:
    """Compare the current estimate with an adjustable target."""
    st.header("Tracking · TRACK")
    target = st.number_input(
        "CO2e target (tonnes)",
        min_value=0.1,
        step=0.5,
        key="track_target",
    )
    if st.session_state.data_mode == "Demo":
        current = float(DEMO["track"]["estimated_t_co2e"])
        st.caption("Fixed estimate from the demo case; it is not recalculated.")
    else:
        calculation = st.session_state.calculation
        if not calculation:
            st.info("Calculate options to use the recommendation as the current estimate.")
            return
        current = next(
            item.result.emissions_t_co2e
            for item in calculation["comparisons"]
            if item.result.name == calculation["recommended_name"]
        )
        st.caption("The current estimate is the recommended option from your calculation.")

    st.metric("Current estimate", f"{current:.2f} t CO2e")
    progress = min(current / target, 1.0)
    st.progress(progress, text=f"{current:.2f} t of {target:.2f} t target")
    if current <= target:
        below = (
            DEMO["track"]["below_objective_percent"]
            if (
                st.session_state.data_mode == "Demo"
                and target == float(DEMO["track"]["objective_t_co2e"])
            )
            else (target - current) / target * 100
        )
        st.success(f"{below:.0f}% below target.")
    else:
        above = (current - target) / target * 100
        st.error(f"{above:.0f}% above target.")


def main() -> None:
    """Build the navigation and render the selected screen."""
    initialize_session()
    apply_styles(st)
    if LOGO_PATH.is_file():
        st.sidebar.image(str(LOGO_PATH), width=105)
    else:
        st.sidebar.title("Fylm")
    st.sidebar.caption("Sustainability is not doing less. It is making better decisions.")
    st.sidebar.button(
        "Load demo case",
        on_click=load_demo_case,
        width="stretch",
    )
    st.sidebar.radio(
        "Data mode",
        ["Demo", "Calculation"],
        key="data_mode",
        on_change=sync_project_from_mode,
    )
    page = st.sidebar.radio(
        "Modules",
        ["Summary", "Comparator", "Factors & assumptions", "Tracking"],
    )

    with st.container(key="fylm_project_bar"):
        project_col, phase_col = st.columns([3, 1])
        with project_col:
            st.selectbox(
                "Project",
                ["The Jungle Echo · Demo", "Generic production"],
                key="project_selector",
                on_change=sync_mode_from_project,
            )
        with phase_col:
            st.selectbox(
                "Phase",
                ["Production", "Pre-production"],
                key="project_phase",
            )
    st.caption("Make production choices with their environmental impact and cost in view.")
    if st.session_state.data_mode == "Demo":
        st.caption(f"Demo case: {DEMO['case_name']} · {DEMO['case_type']}")
    st.warning("Hypothetical case with illustrative data. Results are not official figures.")
    if st.session_state.data_mode == "Calculation":
        st.info(
            "Calculation mode: emissions use this session’s editable factors and may differ "
            "from the precomputed demo values."
        )
    st.info(
        "Privacy: use only ranges and generic data (litres, hours, km, kg, kWh) and "
        "approximate costs. Do not enter real budgets or production names."
    )

    try:
        factors = active_factors()
    except ValueError:
        factors = None

    if page == "Summary":
        render_summary()
    elif page == "Comparator":
        st.header("Comparator · OPTIMISE")
        if st.session_state.data_mode == "Demo":
            render_demo_comparator()
            st.markdown("---")
            st.subheader("Try your own options")
            st.caption("Choose “Calculation” in the sidebar to open the form.")
        else:
            render_calculation_form(factors or [])
            render_calculation_results()
    elif page == "Factors & assumptions":
        render_factors()
    else:
        render_tracking()


main()
