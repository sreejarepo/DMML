# import json
# from pathlib import Path
# from textwrap import wrap
# from matplotlib.backends.backend_pdf import PdfPages
# import matplotlib.pyplot as plt
#
# def draw_text_page(pdf, title, lines):
#     fig = plt.figure(figsize=(8.27, 11.69))
#     plt.axis("off")
#     y = 0.97
#     plt.text(0.05, y, title, fontsize=16, fontweight="bold", va="top")
#     y -= 0.04
#
#     for line in lines:
#         wrapped = wrap(str(line), width=95) or [""]
#         for subline in wrapped:
#             if y < 0.05:
#                 pdf.savefig(fig, bbox_inches="tight")
#                 plt.close(fig)
#                 fig = plt.figure(figsize=(8.27, 11.69))
#                 plt.axis("off")
#                 y = 0.97
#             plt.text(0.05, y, subline, fontsize=10, va="top", family="monospace")
#             y -= 0.022
#
#     pdf.savefig(fig, bbox_inches="tight")
#     plt.close(fig)
#
#
# def main():
#     project_root = Path(__file__).resolve().parents[1]
#     metadata_dir = project_root / "metadata"
#     report_json = metadata_dir / "data_quality_report.json"
#     output_pdf = metadata_dir / "data_quality_report.pdf"
#
#     if not report_json.exists():
#         raise FileNotFoundError(f"Missing JSON report: {report_json}")
#
#     with open(report_json, "r", encoding="utf-8") as f:
#         report = json.load(f)
#
#     with PdfPages(output_pdf) as pdf:
#         intro_lines = [
#             f"Run date: {report.get('run_date')}",
#             f"Input storage layout: {report.get('input_storage_layout')}",
#             f"Validated output path: {report.get('validated_output_path')}",
#             f"Datasets validated: {', '.join(report.get('datasets_validated', []))}",
#             "",
#             "This report summarizes automated validation checks for missing values, duplicate rows, schema validation, and business-rule/range checks."
#         ]
#         draw_text_page(pdf, "Data Quality Report", intro_lines)
#
#         for dataset_report in report.get("reports", []):
#             lines = []
#             lines.append(f"Dataset: {dataset_report.get('dataset')}")
#             lines.append("")
#
#             profile = dataset_report.get("profile", {})
#             lines.append("Profile")
#             lines.append(f"Rows: {profile.get('rows')}")
#             lines.append(f"Columns: {profile.get('columns')}")
#             lines.append(f"Duplicate rows: {profile.get('duplicate_rows')}")
#             lines.append(f"Missing values: {profile.get('missing_values')}")
#             lines.append("")
#
#             schema = dataset_report.get("schema_validation", {})
#             lines.append("Schema Validation")
#             lines.append(f"Expected columns: {schema.get('expected_columns')}")
#             lines.append(f"Actual columns: {schema.get('actual_columns')}")
#             lines.append(f"Missing columns: {schema.get('missing_columns')}")
#             lines.append(f"Extra columns: {schema.get('extra_columns')}")
#             lines.append(f"Schema match: {schema.get('schema_match')}")
#             lines.append("")
#
#             rules = dataset_report.get("business_rules", {})
#             lines.append("Business Rules / Range Checks")
#             if rules:
#                 for k, v in rules.items():
#                     lines.append(f"{k}: {v}")
#             else:
#                 lines.append("No additional business rules applied.")
#
#             draw_text_page(pdf, f"Dataset Report - {dataset_report.get('dataset')}", lines)
#
#     print(f"PDF report created at: {output_pdf}")
#
#
# if __name__ == "__main__":
#     main()

import json
from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import pandas as pd


def draw_header(pdf, title):
    fig, ax = plt.subplots(figsize=(8.27, 2))
    ax.axis('off')
    ax.text(0.5, 0.5, title, ha='center', va='center', fontsize=24, fontweight='bold')
    pdf.savefig(fig, bbox_inches='tight')
    plt.close(fig)


def draw_summary_table(pdf, summary):
    fig, ax = plt.subplots(figsize=(8.27, 4))
    ax.axis('off')
    table_data = [
        ["Total Rows", f"{summary['total_rows']:,}"],
        ["Total Duplicates", f"{summary['total_duplicates']:,}"],
        ["Schema Pass Rate", f"{summary['schema_pass_rate']:.1%}"],
        ["Business Violations", str(summary['issues_found'])]
    ]
    table = ax.table(cellText=table_data, loc='center', cellLoc='left')
    table.scale(1, 2)
    pdf.savefig(fig, bbox_inches='tight')
    plt.close(fig)


def main():
    # Adjust this path if your 'metadata' folder is in a different location
    metadata_dir = Path("metadata")
    report_json = metadata_dir / "data_quality_report.json"
    output_pdf = metadata_dir / "data_quality_report.pdf"

    if not report_json.exists():
        raise FileNotFoundError(f"Missing JSON: {report_json}")

    with open(report_json, "r") as f:
        data = json.load(f)

    with PdfPages(output_pdf) as pdf:
        draw_header(pdf, "Data Quality Report")

        # Summary Page
        intro_lines = [
            f"Run Date: {data.get('run_date')}",
            f"Datasets: {', '.join(data.get('datasets_validated', []))}"
        ]

        fig, ax = plt.subplots(figsize=(8.27, 4))
        ax.axis('off')
        ax.text(0.05, 0.8, "Executive Summary", fontsize=16, fontweight='bold')
        for i, line in enumerate(intro_lines):
            ax.text(0.05, 0.6 - i * 0.1, line, fontsize=12)
        pdf.savefig(fig, bbox_inches='tight')
        plt.close(fig)

        draw_summary_table(pdf, data['overall'])

        # Detail Pages
        for dataset in data.get("reports", []):
            fig, ax = plt.subplots(figsize=(8.27, 10))
            ax.axis('off')

            lines = [
                f"Dataset: {dataset['dataset'].upper()}",
                f"Rows: {dataset['profile']['rows']:,}",
                f"Duplicates: {dataset['profile']['duplicate_rows']:,}",
                f"Schema Match: {dataset['schema_validation']['schema_match']}",
            ]

            y = 0.9
            ax.text(0.05, y, lines[0], fontsize=14, fontweight='bold')
            y -= 0.05
            for line in lines[1:]:
                ax.text(0.05, y, line, fontsize=12)
                y -= 0.04

            if dataset['business_rules']:
                ax.text(0.05, y, "Business Rule Violations:", fontsize=12, fontweight='bold')
                y -= 0.04
                for k, v in dataset['business_rules'].items():
                    if isinstance(v, (int, float)) and v > 0:
                        ax.text(0.07, y, f"- {k}: {v}", fontsize=10)
                        y -= 0.03

            pdf.savefig(fig, bbox_inches='tight')
            plt.close(fig)

    print(f"PDF generated: {output_pdf}")


if __name__ == "__main__":
    main()
