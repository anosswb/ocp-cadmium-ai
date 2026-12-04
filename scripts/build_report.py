"""Fill report/report.md with the latest result tables and print it to report/report.pdf.

pandoc (Markdown -> HTML) + headless Chromium (HTML -> PDF).
"""
import subprocess, sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
REP, RES = ROOT / "report", ROOT / "results"
NAMES = {"physics": "Literature physics", "physfit": "Physics refitted", "gp": "Gaussian process",
         "xgb": "XGBoost", "nn": "Neural network", "hybrid_v1": "Hybrid without jackknife",
         "hybrid": "**Hybrid (ours)**"}
TEST = {"in_domain": "inside explored region", "extrapolation": "conditions never tried"}


def acc_tables():
    a = pd.read_csv(RES / "accuracy_summary.csv")
    out = {}
    for key, col, models, fmt in (("ACC_TABLE", "mae", ["physics", "xgb", "gp", "nn", "physfit", "hybrid"], "{:.1f}"),
                                  ("COV_TABLE", "cov90", ["gp", "nn", "hybrid_v1", "hybrid"], "{:.2f}")):
        rows = []
        ns = sorted(a.n.unique())
        rows.append("| Model | Test | " + " | ".join(f"n={n}" for n in ns) + " |")
        rows.append("|---|---|" + "---:|" * len(ns))
        for test in ("in_domain", "extrapolation"):
            for m in models:
                d = a[(a.test == test) & (a.model == m)].set_index("n")[col]
                rows.append(f"| {NAMES[m]} | {TEST[test]} | " + " | ".join(fmt.format(d[n]) for n in ns) + " |")
        out[key] = "\n".join(rows)
    return out


def bo_tables():
    b = pd.read_csv(RES / "bo_summary.csv")
    out = {}
    s = b[b.scenario == "static"]
    cols = ["gap@6", "gap@10", "gap@15", "gap@20", "gap@40", "runs to gap<=5$ (median)", "share reaching gap<=5$"]
    hdr = ["after 6", "after 10", "after 15", "after 20", "after 40", "experiments to reach 5 $/t (median)", "share of runs that reach it"]
    out["BO_TABLE"] = _md(s, cols, hdr, "Median gap to the true optimum ($/t P2O5), 30 seeds")
    d = b[b.scenario == "drift"]
    cols = ["gap@3", "gap@5", "gap@10", "gap@15", "runs to gap<=5$ (median)", "share reaching gap<=5$"]
    hdr = ["after 3", "after 5", "after 10", "after 15", "experiments to reach 5 $/t (median)", "share of runs that reach it"]
    out["DRIFT_TABLE"] = _md(d, cols, hdr, "Median gap to the new optimum ($/t P2O5); 200 = no compliant setting found yet")
    hyb = s[s.method.str.contains("Hybrid")].iloc[0]
    riv = s[~s.method.str.contains("Hybrid|Random")].sort_values("runs to gap<=5$ (median)").iloc[0]
    out["BO_HYB"] = f"**{hyb['runs to gap<=5$ (median)']:.0f}** ({hyb['share reaching gap<=5$']:.0%} of runs get there in 40)"
    out["BO_RIVAL"] = (f"{riv['runs to gap<=5$ (median)']:.0f} for {riv['method']} "
                       f"(only {riv['share reaching gap<=5$']:.0%} of runs get there)")
    return out


def _md(df, cols, hdr, caption):
    def f(v, c):
        if pd.isna(v):
            return "never" if "runs to" in c else "–"
        return f"{v:.0%}" if "share" in c else (f"{v:.0f}" if "runs to" in c else f"{v:.1f}")
    rows = [f"*{caption}.*", "", "| Method | " + " | ".join(hdr) + " |", "|---|" + "---:|" * len(hdr)]
    for _, r in df.iterrows():
        name = f"**{r.method}**" if "Hybrid" in r.method and "cold" not in r.method else r.method
        rows.append(f"| {name} | " + " | ".join(f(r[c], c) for c in cols) + " |")
    return "\n".join(rows)


CSS = """
@page{size:A4;margin:16mm 15mm}
body{font:10.5pt/1.5 Inter,"Helvetica Neue",Arial,sans-serif;color:#0b0d12;max-width:none}
header{border-bottom:4px solid #1240e0;margin-bottom:14pt;padding-bottom:8pt}
h1.title{font:700 26pt/1.1 "Space Grotesk",Inter,sans-serif;color:#1240e0;margin:0}
p.subtitle{font-size:13pt;margin:6pt 0}p.author{color:#4b5263;margin:0}
h1{font:600 16pt "Space Grotesk",Inter,sans-serif;color:#1240e0;margin:18pt 0 6pt;break-after:avoid}
h2{font:600 12.5pt "Space Grotesk",Inter,sans-serif;margin:12pt 0 4pt;break-after:avoid}
table{border-collapse:collapse;width:100%;font-size:9pt;margin:6pt 0 10pt}
th,td{border-bottom:1px solid #d4daea;padding:3pt 5pt;text-align:left;vertical-align:top}
th{background:#eef2ff}
figure{margin:8pt 0;break-inside:avoid}img{width:100%}
figcaption{font-size:9pt;color:#4b5263}
"""


def main():
    md = (REP / "report.md").read_text()
    for k, v in {**acc_tables(), **bo_tables()}.items():
        md = md.replace(k, v)
    (REP / "report_filled.md").write_text(md)
    (REP / "report.css").write_text(CSS)
    subprocess.run(["pandoc", "report_filled.md", "-s", "-o", "report.html", "--css", "report.css",
                    "--embed-resources", "--metadata", "lang=en"], cwd=REP, check=True)
    js = f"""const {{chromium}}=require('playwright');(async()=>{{const b=await chromium.launch();
const p=await b.newPage();await p.goto('file://{REP}/report.html');await p.waitForTimeout(500);
await p.pdf({{path:'{REP}/report.pdf',format:'A4',printBackground:true,
displayHeaderFooter:true,headerTemplate:'<span></span>',
footerTemplate:'<div style="font-size:8px;width:100%;text-align:center;color:#888">Cadmium-Fate AI · <span class=pageNumber></span>/<span class=totalPages></span></div>',
margin:{{top:'16mm',bottom:'16mm',left:'15mm',right:'15mm'}}}});await b.close()}})()"""
    subprocess.run(["node", "-e", js], check=True)
    print("wrote", REP / "report.pdf")


if __name__ == "__main__":
    main()
