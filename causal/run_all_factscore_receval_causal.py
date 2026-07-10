#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Sequentially evaluate every dataset with factscore_receval_causal_by_dataset.py and
merge all per-dataset results into one Excel workbook.

The wrapper deliberately runs datasets ONE BY ONE. The underlying evaluator
still evaluates the three anonymous methods for one question in a single judge
call and retains its per-dataset cache.

Typical usage (Windows CMD / PowerShell):

python run_all_factscore_receval.py ^
  --root outputs ^
  --output-dir factscore_receval_eval ^
  --experiment-name glm-5 ^
  --judge-model qwen3.6-plus ^
  --sample-size 5 ^
  --sampling-seed 2026 ^
  --workers 4

When --datasets is omitted, datasets are automatically discovered under
--root. A directory is considered evaluable when it contains all three method
subdirectories: causal_cok, few_shot_cok, and few_shot_cot.
"""

from __future__ import annotations

import argparse
import json
import locale
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

import pandas as pd

try:
    from openpyxl import load_workbook
    from openpyxl.chart import BarChart, Reference
    from openpyxl.formatting.rule import ColorScaleRule
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
except ImportError as exc:
    raise ImportError(
        "openpyxl is required for Excel export. Install dependencies with: "
        "pip install -r requirements_run_all_factscore_receval.txt"
    ) from exc


REQUIRED_METHOD_DIRS = ("causal_cok", "few_shot_cok", "few_shot_cot")
METHOD_ORDER = ("CausalCoK", "CoK", "Few-Shot CoT")
PREFERRED_DATASET_ORDER = (
    "aqua",
    "arc-c",
    "boolq",
    "coin_flip",
    "csqa",
    "gsm8k",
    "last_letters",
    "multiarith",
    "openbookqa",
    "sports",
    "strategyqa",
    "svamp",
)
MAIN_METRICS = (
    "FActScore",
    "ReCEval_Correctness",
    "ReCEval_Informativeness",
    "Relation_Groundedness",
    "Causal_Path_Validity",
    "Causal_Faithfulness",
    "Faithful_Accuracy",
    "Accuracy",
)
SUPPORTING_METRICS = (
    "FActScore_raw_sample_macro",
    "FActScore_raw_pooled",
    "Causal_Hallucination_Rate",
    "Answer_Groundedness",
    "Answer_Entailment",
    "Evidence_Coverage",
    "Path_Connectivity",
    "Contradiction_Free",
    "Relation_Necessity",
    "avg_atomic_facts",
    "avg_reasoning_steps",
    "avg_relations",
    "avg_bad_relations",
    "Correctness_step_mean",
    "Informativeness_step_mean",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Run factscore_receval_causal_by_dataset.py sequentially for all datasets "
            "and merge results into one Excel workbook."
        )
    )
    parser.add_argument(
        "--evaluator-script",
        type=Path,
        default=Path("factscore_receval_causal_by_dataset.py"),
        help="Path to the single-dataset evaluator script.",
    )
    parser.add_argument(
        "--python-executable",
        type=str,
        default=sys.executable,
        help="Python interpreter used to launch the evaluator.",
    )
    parser.add_argument("--root", type=Path, default=Path("outputs"))
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("factscore_receval_eval"),
        help="Base directory used by the per-dataset evaluator.",
    )
    parser.add_argument(
        "--excel-output",
        type=Path,
        default=None,
        help=(
            "Combined Excel path. Default: "
            "<output-dir>/factscore_receval_all_datasets.xlsx"
        ),
    )
    parser.add_argument(
        "--datasets",
        nargs="*",
        default=None,
        help=(
            "Optional dataset names, separated by spaces or commas. "
            "When omitted, datasets are auto-discovered under --root."
        ),
    )
    parser.add_argument("--experiment-name", type=str, default="default")
    parser.add_argument("--judge-model", type=str, default="qwen3.6-plus")
    parser.add_argument(
        "--base-url",
        type=str,
        default=os.getenv(
            "DASHSCOPE_BASE_URL",
            "https://dashscope.aliyuncs.com/compatible-mode/v1",
        ),
    )
    parser.add_argument(
        "--api-key",
        type=str,
        default="",
        help=(
            "Optional API key. Prefer setting DASHSCOPE_API_KEY in the "
            "environment so the key is not visible in command history."
        ),
    )
    parser.add_argument("--sample-size", type=int, default=5)
    parser.add_argument("--sampling-seed", type=int, default=2026)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--max-retries", type=int, default=5)
    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument("--max-reasoning-chars", type=int, default=12000)
    parser.add_argument("--factscore-gamma", type=float, default=0.0)
    parser.add_argument("--max-judge-tokens", type=int, default=10000)
    parser.add_argument("--disable-thinking", action="store_true")
    parser.add_argument(
        "--plan-only",
        action="store_true",
        help="Print the sequential commands without evaluating or writing Excel.",
    )
    parser.add_argument(
        "--stop-on-error",
        action="store_true",
        help="Stop immediately when one dataset fails. Default: continue.",
    )
    return parser.parse_args()


def normalize_dataset_args(values: list[str] | None) -> list[str] | None:
    if not values:
        return None
    result: list[str] = []
    for value in values:
        for item in value.split(","):
            item = item.strip()
            if item and item not in result:
                result.append(item)
    return result or None


def is_evaluable_dataset(path: Path) -> bool:
    if not path.is_dir():
        return False
    for method_dir in REQUIRED_METHOD_DIRS:
        candidate = path / method_dir
        if not candidate.is_dir() or not any(candidate.glob("answer-*.json")):
            return False
    return True


def order_datasets(dataset_names: Iterable[str]) -> list[str]:
    unique = list(dict.fromkeys(str(x) for x in dataset_names))
    preferred_rank = {
        name: index for index, name in enumerate(PREFERRED_DATASET_ORDER)
    }
    return sorted(
        unique,
        key=lambda name: (
            preferred_rank.get(name, len(preferred_rank)),
            name.lower(),
        ),
    )


def discover_datasets(root: Path) -> list[str]:
    if not root.exists():
        raise FileNotFoundError(f"Output root does not exist: {root}")
    discovered = [
        child.name for child in root.iterdir() if is_evaluable_dataset(child)
    ]
    if not discovered:
        raise RuntimeError(
            f"No evaluable datasets found under {root}. Each dataset must "
            "contain causal_cok, few_shot_cok, and few_shot_cot with "
            "answer-*.json files."
        )
    return order_datasets(discovered)


def validate_requested_datasets(root: Path, datasets: list[str]) -> list[str]:
    invalid = [name for name in datasets if not is_evaluable_dataset(root / name)]
    if invalid:
        raise ValueError(
            "The following requested datasets do not have the required "
            f"three-method files: {', '.join(invalid)}"
        )
    return order_datasets(datasets)


def build_command(args: argparse.Namespace, dataset: str) -> list[str]:
    command = [
        args.python_executable,
        str(args.evaluator_script),
        "--root",
        str(args.root),
        "--dataset",
        dataset,
        "--output-dir",
        str(args.output_dir),
        "--experiment-name",
        args.experiment_name,
        "--judge-model",
        args.judge_model,
        "--base-url",
        args.base_url,
        "--sample-size",
        str(args.sample_size),
        "--sampling-seed",
        str(args.sampling_seed),
        "--workers",
        str(args.workers),
        "--max-retries",
        str(args.max_retries),
        "--timeout",
        str(args.timeout),
        "--max-reasoning-chars",
        str(args.max_reasoning_chars),
        "--factscore-gamma",
        str(args.factscore_gamma),
        "--max-judge-tokens",
        str(args.max_judge_tokens),
    ]
    if args.disable_thinking:
        command.append("--disable-thinking")
    return command


def command_for_display(command: list[str]) -> str:
    def quote(value: str) -> str:
        return f'"{value}"' if any(ch.isspace() for ch in value) else value

    return " ".join(quote(value) for value in command)


def run_command_with_log(
    command: list[str],
    log_path: Path,
    env: dict[str, str],
) -> int:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    encoding = locale.getpreferredencoding(False) or "utf-8"

    with log_path.open("w", encoding="utf-8") as log_file:
        log_file.write(f"Command: {command_for_display(command)}\n\n")
        log_file.flush()

        process = subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding=encoding,
            errors="replace",
            env=env,
            bufsize=1,
        )
        assert process.stdout is not None
        for line in process.stdout:
            print(line, end="")
            log_file.write(line)
        return process.wait()


def read_json(path: Path) -> dict[str, Any]:
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
        return obj if isinstance(obj, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def collect_results(
    output_dir: Path,
    datasets: list[str],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    summaries: list[pd.DataFrame] = []
    details: list[pd.DataFrame] = []

    for dataset in datasets:
        dataset_dir = output_dir / dataset
        summary_path = dataset_dir / "metrics_summary.csv"
        detail_path = dataset_dir / "metric_details.csv"

        if summary_path.exists():
            try:
                frame = pd.read_csv(summary_path)
                frame["summary_file"] = str(summary_path)
                summaries.append(frame)
            except Exception as exc:  # noqa: BLE001
                print(f"Warning: failed to read {summary_path}: {exc}")

        if detail_path.exists():
            try:
                frame = pd.read_csv(detail_path, dtype={"idx": str})
                frame["detail_file"] = str(detail_path)
                details.append(frame)
            except Exception as exc:  # noqa: BLE001
                print(f"Warning: failed to read {detail_path}: {exc}")

    summary_df = (
        pd.concat(summaries, ignore_index=True) if summaries else pd.DataFrame()
    )
    detail_df = (
        pd.concat(details, ignore_index=True) if details else pd.DataFrame()
    )

    if not summary_df.empty:
        dataset_rank = {name: index for index, name in enumerate(datasets)}
        method_rank = {name: index for index, name in enumerate(METHOD_ORDER)}
        summary_df["_dataset_order"] = summary_df["dataset"].map(dataset_rank)
        summary_df["_method_order"] = summary_df["method"].map(method_rank)
        summary_df = summary_df.sort_values(
            ["_dataset_order", "_method_order", "method"], na_position="last"
        ).drop(columns=["_dataset_order", "_method_order"])

    if not detail_df.empty:
        dataset_rank = {name: index for index, name in enumerate(datasets)}
        method_rank = {name: index for index, name in enumerate(METHOD_ORDER)}
        detail_df["_dataset_order"] = detail_df["dataset"].map(dataset_rank)
        detail_df["_method_order"] = detail_df["method"].map(method_rank)
        sort_cols = ["_dataset_order", "idx", "_method_order", "method"]
        detail_df = detail_df.sort_values(sort_cols, na_position="last").drop(
            columns=["_dataset_order", "_method_order"]
        )

    return summary_df, detail_df


def build_macro_summary(summary_df: pd.DataFrame) -> pd.DataFrame:
    if summary_df.empty:
        return pd.DataFrame()

    metric_cols = [
        column
        for column in (*MAIN_METRICS, *SUPPORTING_METRICS)
        if column in summary_df.columns
    ]
    aggregations: dict[str, list[str]] = {
        column: ["mean", "std"] for column in metric_cols
    }
    grouped = summary_df.groupby(
        ["experiment_name", "method"], dropna=False
    ).agg(aggregations)
    grouped.columns = [
        f"{column}_{stat}" for column, stat in grouped.columns.to_flat_index()
    ]
    grouped = grouped.reset_index()

    counts = (
        summary_df.groupby(["experiment_name", "method"], dropna=False)
        .agg(
            n_datasets=("dataset", "nunique"),
            total_samples=("n_samples", "sum"),
        )
        .reset_index()
    )
    grouped = counts.merge(
        grouped, on=["experiment_name", "method"], how="left"
    )

    method_rank = {name: index for index, name in enumerate(METHOD_ORDER)}
    grouped["_method_order"] = grouped["method"].map(method_rank)
    return grouped.sort_values(
        ["experiment_name", "_method_order", "method"], na_position="last"
    ).drop(columns=["_method_order"])


def build_metric_matrix(summary_df: pd.DataFrame) -> pd.DataFrame:
    if summary_df.empty:
        return pd.DataFrame()

    available = [column for column in MAIN_METRICS if column in summary_df.columns]
    if not available:
        return pd.DataFrame()

    pivot = summary_df.pivot_table(
        index="dataset",
        columns="method",
        values=available,
        aggfunc="first",
    )
    pivot = pivot.reindex(
        columns=pd.MultiIndex.from_product([available, METHOD_ORDER])
    )
    pivot.columns = [f"{metric}__{method}" for metric, method in pivot.columns]
    return pivot.reset_index()


def dataframe_to_sheet(writer: pd.ExcelWriter, frame: pd.DataFrame, name: str) -> None:
    if frame.empty:
        pd.DataFrame({"message": ["No data available yet."]}).to_excel(
            writer, sheet_name=name, index=False
        )
    else:
        frame.to_excel(writer, sheet_name=name, index=False)


def style_workbook(excel_path: Path) -> None:
    workbook = load_workbook(excel_path)
    header_fill = PatternFill("solid", fgColor="1F4E78")
    header_font = Font(color="FFFFFF", bold=True)
    thin_gray = Side(style="thin", color="D9E2F3")
    border = Border(left=thin_gray, right=thin_gray, top=thin_gray, bottom=thin_gray)

    percent_keywords = (
        "factscore",
        "receval",
        "accuracy",
        "correctness",
        "informativeness",
    )

    for sheet in workbook.worksheets:
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions
        sheet.sheet_view.showGridLines = False

        for cell in sheet[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = border

        header_map = {
            str(cell.value): cell.column for cell in sheet[1] if cell.value is not None
        }

        for row in sheet.iter_rows(min_row=2):
            for cell in row:
                cell.border = border
                cell.alignment = Alignment(vertical="top")

        for header, column_index in header_map.items():
            header_lower = header.lower()
            if any(keyword in header_lower for keyword in percent_keywords):
                for row_index in range(2, sheet.max_row + 1):
                    sheet.cell(row=row_index, column=column_index).number_format = "0.0000"

        for column_index in range(1, sheet.max_column + 1):
            max_length = 0
            for row_index in range(1, min(sheet.max_row, 200) + 1):
                value = sheet.cell(row=row_index, column=column_index).value
                if value is not None:
                    max_length = max(max_length, len(str(value)))
            width = min(max(max_length + 2, 10), 42)
            sheet.column_dimensions[get_column_letter(column_index)].width = width

        if sheet.max_row >= 3:
            score_headers = set(MAIN_METRICS) | {
                f"{metric}_mean" for metric in MAIN_METRICS
            }
            for header, column_index in header_map.items():
                if header in score_headers:
                    column_letter = get_column_letter(column_index)
                    sheet.conditional_formatting.add(
                        f"{column_letter}2:{column_letter}{sheet.max_row}",
                        ColorScaleRule(
                            start_type="min",
                            start_color="F8696B",
                            mid_type="percentile",
                            mid_value=50,
                            mid_color="FFEB84",
                            end_type="max",
                            end_color="63BE7B",
                        ),
                    )

    if "Macro_Summary" in workbook.sheetnames:
        sheet = workbook["Macro_Summary"]
        headers = {str(cell.value): cell.column for cell in sheet[1]}
        chart_columns = [
            headers.get("FActScore_mean"),
            headers.get("Causal_Faithfulness_mean"),
            headers.get("Faithful_Accuracy_mean"),
            headers.get("Accuracy_mean"),
        ]
        if all(chart_columns) and sheet.max_row >= 2:
            chart = BarChart()
            chart.type = "col"
            chart.style = 10
            chart.title = "Macro-average factuality and causal faithfulness"
            chart.y_axis.title = "Score"
            chart.x_axis.title = "Method"
            chart.height = 8
            chart.width = 15
            chart.y_axis.scaling.min = 0
            chart.y_axis.scaling.max = 1

            method_col = headers.get("method", 2)
            categories = Reference(
                sheet,
                min_col=method_col,
                min_row=2,
                max_row=sheet.max_row,
            )
            for column_index in chart_columns:
                data = Reference(
                    sheet,
                    min_col=int(column_index),
                    max_col=int(column_index),
                    min_row=1,
                    max_row=sheet.max_row,
                )
                chart.add_data(data, titles_from_data=True)
            chart.set_categories(categories)
            chart.legend.position = "b"
            sheet.add_chart(chart, "N2")

    workbook.save(excel_path)


def write_excel_report(
    excel_path: Path,
    summary_df: pd.DataFrame,
    detail_df: pd.DataFrame,
    statuses: list[dict[str, Any]],
    args: argparse.Namespace,
    datasets: list[str],
) -> None:
    excel_path.parent.mkdir(parents=True, exist_ok=True)
    macro_df = build_macro_summary(summary_df)
    matrix_df = build_metric_matrix(summary_df)
    status_df = pd.DataFrame(statuses)

    config_rows = [
        ("generated_at", datetime.now().isoformat(timespec="seconds")),
        ("evaluator_script", str(args.evaluator_script)),
        ("python_executable", args.python_executable),
        ("root", str(args.root)),
        ("output_dir", str(args.output_dir)),
        ("experiment_name", args.experiment_name),
        ("judge_model", args.judge_model),
        ("base_url", args.base_url),
        ("sample_size_per_dataset", args.sample_size),
        ("sampling_seed", args.sampling_seed),
        ("workers_per_dataset", args.workers),
        ("factscore_gamma", args.factscore_gamma),
        ("thinking_enabled", not args.disable_thinking),
        ("dataset_count", len(datasets)),
        ("datasets", ", ".join(datasets)),
    ]
    config_df = pd.DataFrame(config_rows, columns=["parameter", "value"])

    temp_path = excel_path.with_suffix(excel_path.suffix + ".tmp.xlsx")
    with pd.ExcelWriter(temp_path, engine="openpyxl") as writer:
        dataframe_to_sheet(writer, macro_df, "Macro_Summary")
        dataframe_to_sheet(writer, summary_df, "Per_Dataset")
        dataframe_to_sheet(writer, matrix_df, "Metric_Matrix")
        dataframe_to_sheet(writer, detail_df, "Sample_Details")
        dataframe_to_sheet(writer, status_df, "Run_Status")
        dataframe_to_sheet(writer, config_df, "Configuration")

    style_workbook(temp_path)
    temp_path.replace(excel_path)


def build_status_from_run_summary(
    dataset: str,
    status: str,
    return_code: int | None,
    start_time: datetime,
    end_time: datetime,
    log_path: Path,
    output_dir: Path,
    message: str = "",
) -> dict[str, Any]:
    run_summary_path = output_dir / dataset / "run_summary.json"
    run_summary = read_json(run_summary_path)
    return {
        "dataset": dataset,
        "status": status,
        "return_code": return_code,
        "started_at": start_time.isoformat(timespec="seconds"),
        "finished_at": end_time.isoformat(timespec="seconds"),
        "duration_seconds": round((end_time - start_time).total_seconds(), 2),
        "aligned_samples": run_summary.get("aligned_samples"),
        "selected_samples": run_summary.get("selected_samples"),
        "successful_judgments": run_summary.get("successful_judgments"),
        "failed_judgments": run_summary.get("failed_judgments"),
        "summary_file": str(output_dir / dataset / "metrics_summary.csv"),
        "detail_file": str(output_dir / dataset / "metric_details.csv"),
        "log_file": str(log_path),
        "message": message,
    }


def main() -> int:
    args = parse_args()
    args.datasets = normalize_dataset_args(args.datasets)

    if args.sample_size < 0:
        raise ValueError("--sample-size must be >= 0.")
    if args.factscore_gamma < 0:
        raise ValueError("--factscore-gamma must be >= 0.")
    if not args.evaluator_script.exists():
        raise FileNotFoundError(
            f"Evaluator script not found: {args.evaluator_script}"
        )

    datasets = (
        validate_requested_datasets(args.root, args.datasets)
        if args.datasets
        else discover_datasets(args.root)
    )

    excel_path = args.excel_output or (
        args.output_dir / "factscore_receval_all_datasets.xlsx"
    )

    print("Sequential dataset evaluation plan:")
    for index, dataset in enumerate(datasets, start=1):
        print(f"  {index:02d}. {dataset}")
    print(f"Combined Excel: {excel_path}")

    if args.plan_only:
        print("\nCommands:")
        for dataset in datasets:
            print(command_for_display(build_command(args, dataset)))
        return 0

    args.output_dir.mkdir(parents=True, exist_ok=True)
    logs_dir = args.output_dir / "_logs"
    logs_dir.mkdir(parents=True, exist_ok=True)

    env = os.environ.copy()
    if args.api_key:
        env["DASHSCOPE_API_KEY"] = args.api_key
    if args.base_url:
        env["DASHSCOPE_BASE_URL"] = args.base_url

    if not env.get("DASHSCOPE_API_KEY"):
        raise ValueError(
            "DashScope API key is missing. Set DASHSCOPE_API_KEY or pass "
            "--api-key."
        )

    statuses: list[dict[str, Any]] = []
    exit_code = 0

    try:
        for index, dataset in enumerate(datasets, start=1):
            print("\n" + "=" * 78)
            print(f"[{index}/{len(datasets)}] Evaluating dataset: {dataset}")
            print("=" * 78)

            command = build_command(args, dataset)
            log_path = logs_dir / f"{dataset}.log"
            started = datetime.now()

            try:
                return_code = run_command_with_log(command, log_path, env)
                finished = datetime.now()
                summary_path = args.output_dir / dataset / "metrics_summary.csv"

                if return_code == 0 and summary_path.exists():
                    status = "success"
                    message = ""
                elif return_code == 0:
                    status = "missing_summary"
                    message = f"Evaluator exited successfully but {summary_path} is missing."
                    exit_code = 1
                else:
                    status = "failed"
                    message = f"Evaluator returned exit code {return_code}."
                    exit_code = 1

                statuses.append(
                    build_status_from_run_summary(
                        dataset,
                        status,
                        return_code,
                        started,
                        finished,
                        log_path,
                        args.output_dir,
                        message,
                    )
                )
            except KeyboardInterrupt:
                finished = datetime.now()
                statuses.append(
                    build_status_from_run_summary(
                        dataset,
                        "interrupted",
                        None,
                        started,
                        finished,
                        log_path,
                        args.output_dir,
                        "Interrupted by user.",
                    )
                )
                exit_code = 130
                raise
            except Exception as exc:  # noqa: BLE001
                finished = datetime.now()
                statuses.append(
                    build_status_from_run_summary(
                        dataset,
                        "wrapper_error",
                        None,
                        started,
                        finished,
                        log_path,
                        args.output_dir,
                        repr(exc),
                    )
                )
                print(f"Wrapper error for {dataset}: {exc}")
                exit_code = 1

            summary_df, detail_df = collect_results(args.output_dir, datasets)
            write_excel_report(
                excel_path,
                summary_df,
                detail_df,
                statuses,
                args,
                datasets,
            )
            print(f"Updated combined Excel: {excel_path}")

            if statuses[-1]["status"] != "success" and args.stop_on_error:
                print("Stopping because --stop-on-error was specified.")
                break

    except KeyboardInterrupt:
        print("\nEvaluation interrupted. Partial results have been written to Excel.")
    finally:
        summary_df, detail_df = collect_results(args.output_dir, datasets)
        write_excel_report(
            excel_path,
            summary_df,
            detail_df,
            statuses,
            args,
            datasets,
        )

    succeeded = sum(row.get("status") == "success" for row in statuses)
    print("\n" + "=" * 78)
    print("Sequential evaluation finished")
    print(f"Successful datasets: {succeeded}/{len(datasets)}")
    print(f"Combined Excel: {excel_path}")
    print(f"Per-dataset outputs: {args.output_dir}")
    print("=" * 78)
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
