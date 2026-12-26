# Fylm

A Streamlit prototype for comparing audiovisual production choices by their
environmental impact and cost. **The Jungle Echo and all sample emission factors
are hypothetical and illustrative, not official data.**

## Run the app

Use Python 3.10 or later. From the `fylm` directory:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

On Windows, activate the environment with `.venv\Scripts\activate`.

The app opens with the demo case. Select **Load demo case** to return to it, or
choose **Calculation** to enter your own options. Calculated results may differ
from the demo: demo figures are displayed as supplied and are not recalculated.

## Screens

- **Summary (ANALYSE):** demo emissions and costs by department; calculated
  options are shown as totals.
- **Comparator (OPTIMISE):** compare 2–4 options. The recommendation selects the
  lowest-CO2e option within the allowed cost increase. Trade-offs and cost per
  additional tonne avoided are shown explicitly.
- **Factors & assumptions:** edit factors for the current session. Edits are not
  saved to the CSV or a database.
- **Tracking (TRACK):** set a target and compare it with the demo estimate or
  the recommended calculated option.

## Project files

- `app.py`: navigation, screens, forms, charts, and optional Claude integration.
- `styles.py`: centralized CSS for the green theme, cards, and responsive layout.
- `engine.py`: factor loading and validation, CO2e calculations, and comparisons.
  Emissions = quantity × factor; 1,000 kg equals one tonne.
- `data/factors.csv`: editable sample factors. All examples are marked
  `PENDING VERIFICATION` and identified as fictional.
- `data/demo_case.json`: presentation values kept separate from calculations so
  demo figures remain unchanged.
- `.streamlit/config.toml`: theme colors and font.
- `assets/logo.png`: supplied logo used in the sidebar and browser tab.
- `requirements.txt`: Python dependencies.

Before using real factors, replace the examples with documented data including
source, year, link, unit, and scope. Suggested sources: [DEFRA / UK
Government](https://www.gov.uk/government/collections/government-conversion-factors-for-company-reporting),
[ADEME Base Empreinte](https://base-empreinte.ademe.fr/), and
[GHG Protocol](https://ghgprotocol.org/).

## Optional Claude explanation

Without an API key, the app works normally and the AI button stays disabled.
Set `ANTHROPIC_API_KEY` as an environment variable or in
`.streamlit/secrets.toml`:

```toml
ANTHROPIC_API_KEY = "your-key"
```

When **Explain results** is clicked, option names, quantities, factors,
approximate costs, and notes are sent to Anthropic for an explanation using
Claude Sonnet 4.6. Do not include confidential information.

## Privacy and data

The app has no accounts or database; it processes data in the current session.
Use only generic quantities (litres, hours, km, kg, kWh) and approximate costs.
Never enter real budgets or production names.
