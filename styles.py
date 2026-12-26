"""Estilos visuales de Fylm, mantenidos en un solo archivo."""


def apply_styles(st) -> None:
    """Apply the green theme and presentation-style cards."""
    st.markdown(
        """
        <style>
        :root {
            --fylm-forest: #0F3D0F;
            --fylm-leaf: #6B9E3A;
            --fylm-bright: #8DC63F;
            --fylm-cream: #F6F3E8;
            --fylm-paper: #FFFEFA;
            --fylm-ink: #183118;
            --fylm-line: #E3E0D3;
        }
        html, body, [class*="css"] {
            font-family: Inter, "Aptos", "Segoe UI", sans-serif;
        }
        .stApp, [data-testid="stAppViewContainer"] {
            background: var(--fylm-cream);
            color: var(--fylm-ink);
        }
        [data-testid="stHeader"] {
            background: rgba(246, 243, 232, 0.92);
        }
        .block-container {
            max-width: 1440px;
            padding-top: 1.25rem;
            padding-bottom: 3rem;
        }
        [data-testid="stSidebar"] > div:first-child {
            background: var(--fylm-forest);
            border-right: 1px solid rgba(255, 255, 255, 0.12);
        }
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"],
        [data-testid="stSidebar"] label,
        [data-testid="stSidebar"] p,
        [data-testid="stSidebar"] span {
            color: #F6F3E8;
        }
        [data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {
            color: #E2EBD8;
        }
        [data-testid="stSidebar"] .stButton button {
            background: var(--fylm-leaf);
            color: white;
            border: 1px solid rgba(255, 255, 255, 0.25);
        }
        [data-testid="stSidebar"] .stRadio [role="radiogroup"] {
            gap: 0.4rem;
        }
        [data-testid="stSidebar"] .stRadio label {
            border-radius: 0.7rem;
            padding: 0.35rem 0.5rem;
        }
        h1, h2, h3 {
            color: var(--fylm-forest);
            letter-spacing: -0.025em;
            font-weight: 700;
        }
        [data-testid="stMetric"] {
            background: var(--fylm-paper);
            border: 1px solid var(--fylm-line);
            border-radius: 16px;
            padding: 1rem 1.15rem;
            box-shadow: 0 3px 14px rgba(15, 61, 15, 0.045);
        }
        [data-testid="stMetricLabel"] p {
            color: #4D6347;
            font-weight: 600;
        }
        [data-testid="stMetricValue"] {
            color: var(--fylm-forest);
            font-weight: 750;
        }
        [data-testid="stMetricDelta"] {
            color: var(--fylm-bright);
        }
        [data-testid="stDataFrame"],
        [data-testid="stTable"],
        [data-testid="stForm"],
        [data-testid="stExpander"] {
            background: var(--fylm-paper);
            border: 1px solid var(--fylm-line);
            border-radius: 15px;
        }
        [data-testid="stForm"] {
            padding: 1rem;
        }
        [data-testid="stExpander"] details {
            border-radius: 15px;
        }
        .stButton button[kind="primary"],
        [data-testid="stFormSubmitButton"] button {
            background: var(--fylm-forest);
            color: white;
            border: 1px solid var(--fylm-forest);
            border-radius: 10px;
            font-weight: 650;
        }
        .stButton button[kind="primary"]:hover,
        [data-testid="stFormSubmitButton"] button:hover {
            background: var(--fylm-leaf);
            border-color: var(--fylm-leaf);
            color: white;
        }
        .st-key-fylm_project_bar {
            background: var(--fylm-paper);
            border: 1px solid var(--fylm-line);
            border-radius: 15px;
            padding: 0.6rem 1rem 0.2rem;
            margin: 0.1rem 0 1rem;
        }
        .st-key-fylm_project_bar [data-testid="stWidgetLabel"] p {
            color: #58734C;
            font-size: 0.78rem;
            font-weight: 700;
        }
        .fylm-hero {
            position: relative;
            overflow: hidden;
            color: #F6F3E8;
            border-radius: 24px;
            padding: clamp(1.4rem, 3vw, 2.5rem);
            margin: 0.5rem 0 1.2rem;
            background:
                radial-gradient(circle at 88% 16%, rgba(141, 198, 63, 0.22), transparent 30%),
                linear-gradient(125deg, #0F3D0F 0%, #1C5B27 55%, #367C3D 100%);
            box-shadow: 0 12px 35px rgba(15, 61, 15, 0.18);
        }
        .fylm-hero::after {
            content: "";
            position: absolute;
            inset: 0;
            opacity: 0.09;
            pointer-events: none;
            background:
                linear-gradient(135deg, transparent 48%, #D8E8C4 49%, transparent 50%) 70% 10% / 70px 70px,
                linear-gradient(45deg, transparent 48%, #D8E8C4 49%, transparent 50%) 76% 18% / 70px 70px;
        }
        .fylm-hero-content {
            position: relative;
            z-index: 1;
        }
        .fylm-hero-kicker {
            color: #DCEBCB;
            font-size: 0.85rem;
            font-weight: 700;
            letter-spacing: 0.11em;
            text-transform: uppercase;
        }
        .fylm-hero-total {
            color: #FFFFFF;
            font-size: clamp(2.8rem, 7vw, 5.2rem);
            line-height: 1.02;
            font-weight: 780;
            letter-spacing: -0.055em;
            margin: 0.35rem 0 0.25rem;
        }
        .fylm-hero-total small {
            color: #DCEBCB;
            font-size: 1rem;
            font-weight: 550;
            letter-spacing: 0;
        }
        .fylm-hero-context {
            color: #E2EBD8;
            font-size: 0.98rem;
        }
        .fylm-progress-track {
            height: 10px;
            width: 100%;
            background: rgba(255, 255, 255, 0.22);
            border-radius: 100px;
            margin: 0.85rem 0 0.4rem;
        }
        .fylm-progress-meter {
            display: block;
            appearance: none;
            width: 100%;
            height: 10px;
            margin: 0.85rem 0 0.4rem;
            border: 0;
            border-radius: 100px;
            background: rgba(255, 255, 255, 0.22);
        }
        .fylm-progress-meter::-webkit-meter-bar {
            background: rgba(255, 255, 255, 0.22);
            border: 0;
            border-radius: 100px;
        }
        .fylm-progress-meter::-webkit-meter-optimum-value,
        .fylm-progress-meter::-moz-meter-bar {
            background: #A6DF4C;
            border-radius: 100px;
        }
        .fylm-hero-minis {
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 0.75rem;
            margin-top: 1.5rem;
        }
        .fylm-mini {
            background: rgba(255, 255, 255, 0.10);
            border: 1px solid rgba(255, 255, 255, 0.16);
            border-radius: 14px;
            padding: 0.8rem 1rem;
        }
        .fylm-mini-label {
            color: #DCEBCB;
            font-size: 0.76rem;
            font-weight: 600;
        }
        .fylm-mini-value {
            display: block;
            color: #FFFFFF;
            font-size: clamp(1.1rem, 2.2vw, 1.55rem);
            font-weight: 750;
            margin-top: 0.15rem;
        }
        .fylm-recommended {
            display: inline-block;
            background: #8DC63F;
            color: #0F3D0F;
            border-radius: 999px;
            padding: 0.35rem 0.8rem;
            font-size: 0.74rem;
            font-weight: 800;
            letter-spacing: 0.06em;
        }
        .fylm-result-line {
            color: var(--fylm-forest);
            font-weight: 650;
            background: #EAF2E1;
            border-left: 4px solid var(--fylm-leaf);
            border-radius: 0 12px 12px 0;
            padding: 0.9rem 1rem;
            margin: 0.75rem 0;
        }
        @media (max-width: 700px) {
            .block-container {
                padding-left: 1rem;
                padding-right: 1rem;
            }
            .fylm-hero-minis {
                grid-template-columns: 1fr;
            }
            .fylm-mini {
                padding: 0.65rem 0.85rem;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
