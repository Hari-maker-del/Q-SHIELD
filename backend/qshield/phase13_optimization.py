"""Phase 13 threshold optimization and multi-seed robustness analysis."""
from __future__ import annotations
from typing import Any
from .phase12_evaluation import run_security_evaluation, _wilson

DEFAULT_THRESHOLDS=(0.65,0.70,0.75,0.80,0.85,0.90,0.95,0.98)

def run_threshold_optimization(thresholds:list[float]|None=None,seeds:list[int]|None=None,
    states:list[str]|None=None,measurement_bases:list[str]|None=None,
    attacks:list[str]|None=None,stages:list[str]|None=None,runs_per_scenario:int=5,
    verification_repetitions:int=64,maximum_false_rejection_rate:float=0.05)->dict[str,Any]:
    thresholds=list(DEFAULT_THRESHOLDS if thresholds is None else thresholds)
    seeds=list([20261301,20261302,20261303] if seeds is None else seeds)
    if not 2<=len(thresholds)<=20 or any(not 0.5<t<=1 for t in thresholds) or len(set(thresholds))!=len(thresholds):
        raise ValueError("Provide 2–20 unique thresholds, each greater than 0.5 and at most 1.")
    thresholds.sort()
    if not 1<=len(seeds)<=10 or len(set(seeds))!=len(seeds): raise ValueError("Provide 1–10 unique seeds.")
    if not 0<=maximum_false_rejection_rate<=1: raise ValueError("FRR ceiling must be between 0 and 1.")
    if not 1<=runs_per_scenario<=30: raise ValueError("runs_per_scenario must be between 1 and 30.")
    if not 1<=verification_repetitions<=1000: raise ValueError("verification_repetitions must be between 1 and 1000.")
    per_threshold={}
    for threshold in thresholds:
        per_threshold[threshold]=[]
        for seed in seeds:
            result=run_security_evaluation(states=states,measurement_bases=measurement_bases,
                attacks=attacks,stages=stages,runs_per_scenario=runs_per_scenario,
                verification_repetitions=verification_repetitions,
                acceptance_threshold=threshold,seed=seed)
            per_threshold[threshold].append({
                "seed":seed,"honest_trials":result["honest_baseline"]["trials"],
                "false_rejections":result["honest_baseline"]["false_rejection_count"],
                "attack_trials":result["attacked_population"]["trials"],
                "false_acceptances":result["attacked_population"]["false_acceptance_count"]})
    rows=[]
    for threshold in thresholds:
        runs=per_threshold[threshold]
        hn=sum(x["honest_trials"] for x in runs); hr=sum(x["false_rejections"] for x in runs)
        an=sum(x["attack_trials"] for x in runs); ar=sum(x["false_acceptances"] for x in runs)
        frr=hr/hn if hn else 0.0; far=ar/an if an else 0.0
        rows.append({"threshold":threshold,"seed_count":len(seeds),"honest_trials":hn,
            "honest_false_rejections":hr,"false_rejection_rate":frr,
            "false_rejection_rate_wilson_95ci":_wilson(hr,hn),"attack_trials":an,
            "attack_false_acceptances":ar,"false_acceptance_rate":far,
            "false_acceptance_rate_wilson_95ci":_wilson(ar,an),
            "balanced_error_rate":(frr+far)/2,"youden_j":(1-frr)-far,
            "per_seed":runs,
            "seed_frr_range":[min(x["false_rejections"]/x["honest_trials"] for x in runs),max(x["false_rejections"]/x["honest_trials"] for x in runs)],
            "seed_far_range":[min(x["false_acceptances"]/x["attack_trials"] for x in runs),max(x["false_acceptances"]/x["attack_trials"] for x in runs)]})
    pareto=[]
    for row in rows:
        if not any(o["false_rejection_rate"]<=row["false_rejection_rate"] and o["false_acceptance_rate"]<=row["false_acceptance_rate"] and (o["false_rejection_rate"]<row["false_rejection_rate"] or o["false_acceptance_rate"]<row["false_acceptance_rate"]) for o in rows if o is not row):
            pareto.append(row["threshold"])
    balanced=min(rows,key=lambda r:(r["balanced_error_rate"],r["false_acceptance_rate"],r["threshold"]))
    eligible=[r for r in rows if r["false_rejection_rate"]<=maximum_false_rejection_rate]
    constrained=min(eligible,key=lambda r:(r["false_acceptance_rate"],r["balanced_error_rate"],r["threshold"])) if eligible else None
    return {"phase":13,"title":"Quantum protocol threshold optimization and robustness",
        "configuration":{"thresholds":thresholds,"seeds":seeds,"states":states,"measurement_bases":measurement_bases,"attacks":attacks,"stages":stages,"runs_per_scenario":runs_per_scenario,"verification_repetitions":verification_repetitions,"maximum_false_rejection_rate":maximum_false_rejection_rate,"common_random_numbers":True},
        "threshold_results":rows,"pareto_thresholds":pareto,
        "recommended_threshold":{"criterion":"minimum balanced error rate (mean empirical FAR and FRR)","threshold":balanced["threshold"],"false_acceptance_rate":balanced["false_acceptance_rate"],"false_rejection_rate":balanced["false_rejection_rate"],"balanced_error_rate":balanced["balanced_error_rate"]},
        "constrained_recommendation":None if constrained is None else {"criterion":"lowest empirical FAR among thresholds meeting the FRR ceiling","threshold":constrained["threshold"],"false_acceptance_rate":constrained["false_acceptance_rate"],"false_rejection_rate":constrained["false_rejection_rate"],"constraint_met":True},
        "interpretation":"Threshold selection is an empirical operating-point analysis. The balanced-error recommendation weights FAR and FRR equally; the constrained recommendation prioritizes the configured FRR ceiling.",
        "limitations":["Recommendations depend on this simulator, attack matrix, state/basis coverage, repetitions and selected seeds.","The same seeds are reused across thresholds for paired sensitivity comparisons; results remain finite-sample estimates.","Attack classes and stages are equally scenario-sampled, not weighted by real-world prevalence.","Wilson intervals do not capture model misspecification or unknown adversaries.","Equal FAR/FRR weighting is a modeling choice; real deployments may require asymmetric costs.","No formal cryptographic proof, physical quantum network, QKD or hardware calibration is provided."]}
