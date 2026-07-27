"""
Final Lexicographic Scenario Analysis
Project: Benchmark-Inspired Multi-Site Workforce Scheduling Optimization System

All scenarios preserve the same higher-priority rules:
1. Exact coverage
2. Full-Time minimum of 64 hours
3. Part-Time operational minimum of 40 hours
4. Full-Time-first allocation toward 80 hours
5. Minimum overtime

Only the final lower-priority objective weights change:
- preference
- skill depth
- within-group fairness

Outputs
-------
- data/output/scenario_analysis/scenario_summary.csv
- data/output/scenario_analysis/<scenario>_schedule.csv
- data/output/scenario_analysis/<scenario>_kpis.csv
"""

from pathlib import Path

import pandas as pd

import optimization_model as optimization


PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = PROJECT_ROOT / "data" / "output"
SCENARIO_OUTPUT_DIR = OUTPUT_DIR / "scenario_analysis"


SCENARIOS = {
    "Balanced": {
        "preference": 20,
        "skill_gap": 5,
        "group_fairness": 1,
    },
    "Cost Focused": {
        "preference": 5,
        "skill_gap": 2,
        "group_fairness": 1,
    },
    "Employee Friendly": {
        "preference": 50,
        "skill_gap": 5,
        "group_fairness": 3,
    },
    "Fairness Focused": {
        "preference": 15,
        "skill_gap": 3,
        "group_fairness": 10,
    },
}


def ensure_output_directory() -> None:
    """Create the scenario output directory."""

    SCENARIO_OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )


def safe_file_name(name: str) -> str:
    """Convert a scenario name to a safe filename."""

    return (
        name.lower()
        .replace(" ", "_")
        .replace("-", "_")
    )


def build_contract_summary(
    schedule_df: pd.DataFrame,
) -> dict:
    """Calculate contract-hour results for a scenario."""

    employee_hours = (
        schedule_df.groupby(
            [
                "employee_id",
                "contract_type",
            ]
        )
        .agg(
            total_hours=("assigned_hours", "sum"),
        )
        .reset_index()
    )

    full_time = employee_hours.loc[
        employee_hours["contract_type"] == "Full-Time"
    ]

    part_time = employee_hours.loc[
        employee_hours["contract_type"] == "Part-Time"
    ]

    return {
        "full_time_average_hours": round(
            full_time["total_hours"].mean(),
            2,
        ),
        "full_time_minimum_hours": round(
            full_time["total_hours"].min(),
            2,
        ),
        "full_time_maximum_hours": round(
            full_time["total_hours"].max(),
            2,
        ),
        "full_time_minimum_success_rate": round(
            (
                full_time["total_hours"]
                >= optimization.FULL_TIME_MIN_TARGET_2W
            ).mean()
            * 100,
            2,
        ),
        "part_time_average_hours": round(
            part_time["total_hours"].mean(),
            2,
        ),
        "part_time_minimum_hours": round(
            part_time["total_hours"].min(),
            2,
        ),
        "part_time_maximum_hours": round(
            part_time["total_hours"].max(),
            2,
        ),
        "part_time_minimum_success_rate": round(
            (
                part_time["total_hours"]
                >= optimization.PART_TIME_OPERATIONAL_MIN_TARGET_2W
            ).mean()
            * 100,
            2,
        ),
    }


def run_scenario(
    scenario_name: str,
    weights: dict,
    data: dict[str, pd.DataFrame],
) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Run one lower-priority business scenario."""

    optimization.WEIGHT_PREFERENCE_PENALTY = (
        weights["preference"]
    )

    optimization.WEIGHT_SKILL_GAP = (
        weights["skill_gap"]
    )

    optimization.WEIGHT_GROUP_FAIRNESS = (
        weights["group_fairness"]
    )

    print("\n" + "=" * 72)
    print(f"Running scenario: {scenario_name}")
    print("=" * 72)
    print(
        "Weights: "
        f"preference={weights['preference']}, "
        f"skill_gap={weights['skill_gap']}, "
        f"group_fairness={weights['group_fairness']}"
    )

    schedule_df, kpi_df = (
        optimization.solve_optimized_schedule(
            employees=data["employees"],
            shifts=data["shifts"],
            availability=data["availability"],
            preferences=data["preferences"],
        )
    )

    schedule_df.insert(
        0,
        "scenario_name",
        scenario_name,
    )

    kpi_df.insert(
        0,
        "scenario_name",
        scenario_name,
    )

    contract_summary = build_contract_summary(
        schedule_df=schedule_df
    )

    return (
        schedule_df,
        kpi_df,
        contract_summary,
    )


def validate_scenario(
    scenario_name: str,
    kpi_row: pd.Series,
    contract_summary: dict,
) -> None:
    """Ensure no scenario changes the protected priorities."""

    failures = []

    if float(kpi_row["coverage_rate"]) != 100.0:
        failures.append("coverage is below 100%")

    if int(kpi_row["understaffed_shifts"]) != 0:
        failures.append("understaffed shifts exist")

    if float(kpi_row["total_overtime_hours"]) != 0.0:
        failures.append("overtime is not zero")

    if (
        contract_summary[
            "full_time_minimum_success_rate"
        ]
        != 100.0
    ):
        failures.append(
            "Full-Time minimum success is below 100%"
        )

    if (
        contract_summary[
            "part_time_minimum_success_rate"
        ]
        != 100.0
    ):
        failures.append(
            "Part-Time minimum success is below 100%"
        )

    if failures:
        raise RuntimeError(
            f"Scenario '{scenario_name}' violated protected "
            f"priorities: {'; '.join(failures)}"
        )


def create_summary_record(
    scenario_name: str,
    weights: dict,
    kpi_row: pd.Series,
    contract_summary: dict,
) -> dict:
    """Create one scenario-summary row."""

    return {
        "scenario_name": scenario_name,
        "preference_weight": weights["preference"],
        "skill_gap_weight": weights["skill_gap"],
        "group_fairness_weight": (
            weights["group_fairness"]
        ),
        "total_labor_cost": round(
            float(kpi_row["total_labor_cost"]),
            2,
        ),
        "total_overtime_hours": round(
            float(kpi_row["total_overtime_hours"]),
            2,
        ),
        "coverage_rate": round(
            float(kpi_row["coverage_rate"]),
            2,
        ),
        "understaffed_shifts": int(
            kpi_row["understaffed_shifts"]
        ),
        "average_preference_score": round(
            float(
                kpi_row["average_preference_score"]
            ),
            2,
        ),
        "fairness_score": round(
            float(kpi_row["fairness_score"]),
            2,
        ),
        "solver_runtime_seconds": round(
            float(
                kpi_row["solver_runtime_seconds"]
            ),
            4,
        ),
        "solver_status": kpi_row["solver_status"],
        "best_full_time_hours": int(
            kpi_row["best_full_time_hours"]
        ),
        "minimum_overtime_hours": int(
            kpi_row["minimum_overtime_hours"]
        ),
        **contract_summary,
    }


def add_scenario_rankings(
    scenario_summary: pd.DataFrame,
) -> pd.DataFrame:
    """Add readable rankings for lower-priority trade-offs."""

    ranked = scenario_summary.copy()

    ranked["cost_rank"] = (
        ranked["total_labor_cost"]
        .rank(method="min", ascending=True)
        .astype(int)
    )

    ranked["preference_rank"] = (
        ranked["average_preference_score"]
        .rank(method="min", ascending=False)
        .astype(int)
    )

    ranked["fairness_rank"] = (
        ranked["fairness_score"]
        .rank(method="min", ascending=False)
        .astype(int)
    )

    ranked["all_protected_rules_pass"] = (
        (ranked["coverage_rate"] == 100.0)
        & (ranked["understaffed_shifts"] == 0)
        & (ranked["total_overtime_hours"] == 0.0)
        & (
            ranked[
                "full_time_minimum_success_rate"
            ]
            == 100.0
        )
        & (
            ranked[
                "part_time_minimum_success_rate"
            ]
            == 100.0
        )
    )

    return ranked


def print_summary(
    scenario_summary: pd.DataFrame,
) -> None:
    """Print scenario results and leading scenarios."""

    print("\nFinal Scenario Summary")
    print("----------------------")
    print(scenario_summary.to_string(index=False))

    best_cost = scenario_summary.sort_values(
        [
            "total_labor_cost",
            "average_preference_score",
        ],
        ascending=[True, False],
    ).iloc[0]

    best_preference = scenario_summary.sort_values(
        [
            "average_preference_score",
            "total_labor_cost",
        ],
        ascending=[False, True],
    ).iloc[0]

    best_fairness = scenario_summary.sort_values(
        [
            "fairness_score",
            "total_labor_cost",
        ],
        ascending=[False, True],
    ).iloc[0]

    print("\nScenario Highlights")
    print("-------------------")
    print(
        "Lowest labour cost: "
        f"{best_cost['scenario_name']} "
        f"(${best_cost['total_labor_cost']:,.2f})"
    )
    print(
        "Best preference score: "
        f"{best_preference['scenario_name']} "
        f"({best_preference['average_preference_score']:.2f})"
    )
    print(
        "Best fairness score: "
        f"{best_fairness['scenario_name']} "
        f"({best_fairness['fairness_score']:.2f})"
    )
    print(
        "Protected rules passed in all scenarios: "
        f"{scenario_summary['all_protected_rules_pass'].all()}"
    )


def main() -> None:
    """Run all final lexicographic scenarios."""

    ensure_output_directory()

    print(
        "Running final lexicographic scenario analysis..."
    )

    data = optimization.load_data()

    summary_records = []

    for scenario_name, weights in SCENARIOS.items():
        (
            schedule_df,
            kpi_df,
            contract_summary,
        ) = run_scenario(
            scenario_name=scenario_name,
            weights=weights,
            data=data,
        )

        kpi_row = kpi_df.iloc[0]

        validate_scenario(
            scenario_name=scenario_name,
            kpi_row=kpi_row,
            contract_summary=contract_summary,
        )

        file_stem = safe_file_name(
            scenario_name
        )

        schedule_path = (
            SCENARIO_OUTPUT_DIR
            / f"{file_stem}_schedule.csv"
        )

        kpi_path = (
            SCENARIO_OUTPUT_DIR
            / f"{file_stem}_kpis.csv"
        )

        schedule_df.to_csv(
            schedule_path,
            index=False,
        )

        kpi_df.to_csv(
            kpi_path,
            index=False,
        )

        print(
            f"Saved scenario schedule: "
            f"{schedule_path}"
        )

        print(
            f"Saved scenario KPIs: "
            f"{kpi_path}"
        )

        summary_records.append(
            create_summary_record(
                scenario_name=scenario_name,
                weights=weights,
                kpi_row=kpi_row,
                contract_summary=contract_summary,
            )
        )

    scenario_summary = pd.DataFrame(
        summary_records
    )

    scenario_summary = add_scenario_rankings(
        scenario_summary=scenario_summary
    )

    summary_path = (
        SCENARIO_OUTPUT_DIR
        / "scenario_summary.csv"
    )

    scenario_summary.to_csv(
        summary_path,
        index=False,
    )

    print(
        f"\nSaved scenario summary: "
        f"{summary_path}"
    )

    print_summary(
        scenario_summary=scenario_summary
    )

    print(
        "\nFinal scenario analysis complete."
    )


if __name__ == "__main__":
    main()
