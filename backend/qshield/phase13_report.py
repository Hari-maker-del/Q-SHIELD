"""Generate reproducible Phase 13 threshold-sweep reports."""
import argparse,csv,json
from pathlib import Path
from .phase13_optimization import run_threshold_optimization

def generate(output_dir:Path,seed:int=20261301)->dict:
    output_dir.mkdir(parents=True,exist_ok=True)
    result=run_threshold_optimization(thresholds=[.65,.70,.75,.80,.85,.90,.95,.98],
        seeds=[seed,seed+1,seed+2],states=["Z+","X+","Y+"],measurement_bases=["X","Y","Z"],
        attacks=["bit_flip","intercept_resend","forgery"],
        stages=["alice_to_bob","bob_to_trent","trent_to_bob"],
        runs_per_scenario=3,verification_repetitions=64,maximum_false_rejection_rate=.05)
    (output_dir/"phase13-threshold-optimization.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    with (output_dir/"phase13-threshold-sweep.csv").open("w",newline="",encoding="utf-8") as h:
        fields=["threshold","false_acceptance_rate","false_rejection_rate","balanced_error_rate","youden_j","pareto_optimal"]
        w=csv.DictWriter(h,fieldnames=fields);w.writeheader()
        for r in result["threshold_results"]:
            w.writerow({**{k:r[k] for k in fields[:-1]},"pareto_optimal":r["threshold"] in result["pareto_thresholds"]})
    rec=result["recommended_threshold"]
    lines=["# Phase 13 — Threshold optimization and robustness","",
        f"- Balanced-error recommendation: **{rec['threshold']:.3f}**",
        f"- Empirical FAR: {rec['false_acceptance_rate']:.4f}",
        f"- Empirical FRR: {rec['false_rejection_rate']:.4f}",
        f"- Pareto thresholds: {', '.join(f'{x:.3f}' for x in result['pareto_thresholds'])}","",
        "| Threshold | FAR | FRR | Balanced error | Youden J |","|---:|---:|---:|---:|---:|"]
    for r in result["threshold_results"]:
        lines.append(f"| {r['threshold']:.3f} | {r['false_acceptance_rate']:.4f} | {r['false_rejection_rate']:.4f} | {r['balanced_error_rate']:.4f} | {r['youden_j']:.4f} |")
    lines += ["","## Interpretation","",result["interpretation"],"","## Limitations",""]+[f"- {x}" for x in result["limitations"]]
    (output_dir/"phase13-threshold-optimization.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument("--output-dir",type=Path,default=Path("../phase13-report"));p.add_argument("--seed",type=int,default=20261301);a=p.parse_args();generate(a.output_dir,a.seed)
if __name__=="__main__": main()
