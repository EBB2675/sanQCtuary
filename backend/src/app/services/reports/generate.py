from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class ReportResult:
    report_path: Path


def _section(title: str, body: str) -> str:
    return f"<section><h2>{title}</h2>{body}</section>"


def generate_html_report(report_spec: dict[str, Any], output_dir: Path) -> ReportResult:
    output_dir.mkdir(parents=True, exist_ok=True)
    figures = report_spec.get("figures", {})
    active_space = report_spec.get("active_space", {})
    viewer_settings = report_spec.get("viewer_settings", {})
    provenance = report_spec.get("provenance", {})

    figure_html = "".join(
        f"<div class='figure'><img src='data:image/png;base64,{data}' alt='{name}'/><p>{name}</p></div>"
        for name, data in figures.items()
    )
    content = [
        "<html><head><meta charset='utf-8'/><title>Active Space Studio Report</title>",
        "<style>body{font-family:Arial, sans-serif; margin:24px; color:#222;}h1{margin-bottom:8px;}section{margin-bottom:24px;}pre{background:#f5f5f5;padding:12px;} .figure{margin-bottom:16px;} img{max-width:100%; border:1px solid #ddd;}</style>",
        "</head><body>",
        "<h1>Active Space Studio Report</h1>",
        f"<p>Generated: {datetime.utcnow().isoformat()}Z</p>",
        _section("Active Space", f"<pre>{active_space}</pre>"),
        _section("Viewer Settings", f"<pre>{viewer_settings}</pre>"),
        _section("Provenance", f"<pre>{provenance}</pre>"),
        _section("Figures", figure_html or "<p>No figures provided.</p>"),
        "</body></html>",
    ]
    report_path = output_dir / "report.html"
    report_path.write_text("\n".join(content), encoding="utf-8")
    return ReportResult(report_path=report_path)
