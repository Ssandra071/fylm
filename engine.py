"""Simple emissions calculations for production scenarios."""

import csv
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True)
class EmissionFactor:
    """An editable factor that converts one consumption unit into kg CO2e."""

    source: str
    unit: str
    kg_co2e_per_unit: float
    origin: str
    year: str
    link: str
    status: str


@dataclass(frozen=True)
class ConsumptionLine:
    """A quantity consumed by one alternative."""

    source: str
    quantity: float
    unit: str


@dataclass(frozen=True)
class Scenario:
    """User-provided data for one alternative."""

    name: str
    consumptions: tuple[ConsumptionLine, ...]
    cost_eur: float
    notes: str = ""


@dataclass(frozen=True)
class LineResult:
    """A line result and the factor used to calculate it."""

    source: str
    quantity: float
    unit: str
    kg_co2e: float
    factor: EmissionFactor


@dataclass(frozen=True)
class ScenarioResult:
    """Calculated totals for one alternative."""

    name: str
    emissions_kg_co2e: float
    emissions_t_co2e: float
    cost_eur: float
    notes: str
    lines: tuple[LineResult, ...]


@dataclass(frozen=True)
class ScenarioComparison:
    """One alternative compared with the base option."""

    result: ScenarioResult
    delta_t_co2e_vs_base: float
    delta_cost_eur_vs_base: float


def load_factors(csv_path: str | Path) -> list[EmissionFactor]:
    """Load factors from CSV and check that each source/unit pair is unique."""
    with Path(csv_path).open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames is None:
            raise ValueError("The CSV has no column headers.")
        return factors_from_rows(reader.fieldnames, reader)


def factors_from_rows(
    column_names: Iterable[str], rows: Iterable[dict[str, object]]
) -> list[EmissionFactor]:
    """Validate factors read from the CSV or the editable table."""
    required_columns = {
        "source",
        "unit",
        "kg_co2e_per_unit",
        "origin",
        "year",
        "link",
        "status",
    }
    if not required_columns.issubset(column_names):
        raise ValueError("The factor table is missing required columns.")

    def clean(value: object) -> str:
        """Treat a null value from pandas or CSV as empty."""
        if value is None or (isinstance(value, float) and math.isnan(value)):
            return ""
        return str(value).strip()

    factors: list[EmissionFactor] = []
    seen_keys: set[tuple[str, str]] = set()
    for row_number, row in enumerate(rows, start=2):
        source = clean(row.get("source"))
        unit = clean(row.get("unit"))
        value_text = clean(row.get("kg_co2e_per_unit"))
        if not source and not unit and not value_text:
            continue
        if not source or not unit:
            raise ValueError(f"Source or unit is missing on row {row_number}.")

        key = (source.casefold(), unit.casefold())
        if key in seen_keys:
            raise ValueError(f"Duplicate factor for “{source}” in “{unit}”.")
        seen_keys.add(key)

        try:
            value = float(value_text)
        except ValueError as error:
            raise ValueError(
                f"The factor on row {row_number} must be a number."
            ) from error
        if not math.isfinite(value) or value < 0:
            raise ValueError(
                f"The factor on row {row_number} must be a finite, non-negative number."
            )

        factors.append(
            EmissionFactor(
                source=source,
                unit=unit,
                kg_co2e_per_unit=value,
                origin=clean(row.get("origin")),
                year=clean(row.get("year")),
                link=clean(row.get("link")),
                status=clean(row.get("status")) or "PENDING VERIFICATION",
            )
        )
    return factors


def calculate_scenario(
    scenario: Scenario, factors: Iterable[EmissionFactor]
) -> ScenarioResult:
    """Calculate CO2e as quantity multiplied by its matching factor."""
    factor_by_key = {
        (factor.source.casefold(), factor.unit.casefold()): factor
        for factor in factors
    }

    if not scenario.name.strip():
        raise ValueError("A scenario name is required.")
    if not math.isfinite(scenario.cost_eur) or scenario.cost_eur < 0:
        raise ValueError("Cost must be a finite, non-negative number.")

    line_results: list[LineResult] = []
    for line in scenario.consumptions:
        if not math.isfinite(line.quantity) or line.quantity < 0:
            raise ValueError(
                f"The quantity for “{line.source}” must be a finite, non-negative number."
            )

        key = (line.source.strip().casefold(), line.unit.strip().casefold())
        factor = factor_by_key.get(key)
        if factor is None:
            raise ValueError(
                f"No factor found for “{line.source}” measured in “{line.unit}”."
            )

        line_results.append(
            LineResult(
                source=line.source,
                quantity=line.quantity,
                unit=line.unit,
                kg_co2e=line.quantity * factor.kg_co2e_per_unit,
                factor=factor,
            )
        )

    total_kg = sum(line.kg_co2e for line in line_results)
    return ScenarioResult(
        name=scenario.name.strip(),
        emissions_kg_co2e=total_kg,
        emissions_t_co2e=total_kg / 1000,
        cost_eur=scenario.cost_eur,
        notes=scenario.notes,
        lines=tuple(line_results),
    )


def compare_scenarios(
    scenarios: Iterable[Scenario],
    factors: Iterable[EmissionFactor],
    base_name: str | None = None,
) -> list[ScenarioComparison]:
    """Calculate alternatives and their differences from the base option."""
    scenario_list = list(scenarios)
    if not scenario_list:
        raise ValueError("Add at least one scenario to compare.")
    names = [scenario.name.strip().casefold() for scenario in scenario_list]
    if len(names) != len(set(names)):
        raise ValueError("Each scenario must have a unique name.")

    factor_list = list(factors)
    results = [calculate_scenario(scenario, factor_list) for scenario in scenario_list]
    base_result = next(
        (result for result in results if result.name == base_name),
        None,
    ) if base_name else results[0]
    if base_result is None:
        raise ValueError(f"Base scenario “{base_name}” was not found.")

    return [
        ScenarioComparison(
            result=result,
            delta_t_co2e_vs_base=result.emissions_t_co2e - base_result.emissions_t_co2e,
            delta_cost_eur_vs_base=result.cost_eur - base_result.cost_eur,
        )
        for result in results
    ]
