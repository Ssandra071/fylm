# Fylm

Fylm is a prototype for comparing audiovisual production choices by their
environmental impact and cost. **The Jungle Echo and every sample emission
factor are hypothetical and illustrative, not official data.**

## Open the static website

The public-facing version is plain HTML, CSS, and JavaScript. It needs no
account, database, installation, or server-side API key. To try it locally,
open a terminal in the project folder and run:

```bash
python -m http.server 8000
```

Then visit <http://localhost:8000>. Click **Load demo case** to see the
precomputed presentation results. Choose **Generic production** in the project
selector to enter quantities and compare 2–4 options using the editable sample
factors. Factor edits stay in the page session and do not change the CSV file.

The static site does not call Claude: a browser-only API key would be visible
to every visitor. The **Explain results** button is therefore disabled. AI
explanations require a secure server-side integration.

## Publish with GitHub Pages

In the repository settings, open **Pages**, choose **Deploy from a branch**,
select the `main` branch and `/ (root)` folder, then save. The site will be
available at <https://ssandra071.github.io/fylm/> after GitHub finishes its
first deployment.

## Static app features

- **Summary:** department-level CO2e and cost, savings, and the catering
  cost/emissions trade-off.
- **Compare:** precomputed energy scenarios in demo mode; editable 2–4 option
  comparisons in calculation mode, with a visible recommendation, cost
  trade-offs, cost per additional tonne avoided, and factor assumptions.
- **Factors & assumptions:** edit factors for the current browser session.
- **Tracking:** set a CO2e target and compare it with the current estimate.
- Generic quantities and approximate costs only; no logins or database.

## Project files

- `index.html`: complete static website and its responsive styles and scripts.
- `assets/logo.png`: supplied logo.
- `data/factors.csv`: fictional sample emission factors, all marked
  `PENDING VERIFICATION`.
- `data/demo_case.json`: presentation figures shown directly, without
  recalculation.
- `app.py`, `engine.py`, and `styles.py`: earlier Streamlit prototype.
- `tests/test_engine.py`: tests for the Python calculation engine.

## Optional Streamlit prototype

The original Python prototype can also be run locally with Python 3.10 or
later:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

On Windows, activate the environment with `.venv\Scripts\activate`. The
Streamlit version supports Claude explanations when `ANTHROPIC_API_KEY` is set
as an environment variable or in `.streamlit/secrets.toml`. Never commit API
keys or enter confidential production information.

## Factor sources and uncertainty

Before using real factors, replace the examples with documented data including
source, year, link, unit, and scope. Possible sources include
[DEFRA / UK Government](https://www.gov.uk/government/collections/government-conversion-factors-for-company-reporting),
[ADEME Base Empreinte](https://base-empreinte.ademe.fr/), and
[GHG Protocol](https://ghgprotocol.org/). The sample factors in this prototype
are fictional placeholders, not values from those sources.
