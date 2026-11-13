#!/bin/bash
# Re-run every CPU analysis from the frozen predictions (preds/) and feature tables (data/), then show which
# committed reports changed. Needs: pip install -r requirements.txt, and data/ restored from the backup
# (data_small.tar + data_extra.tar; see REPRODUCE.md). About 30 minutes on one CPU.
# Not re-run here by design: one-time test unlocks (evaluate_test / evaluate_external / evaluate_nact / v2_evaluate
# --unlock / b5_evaluate), scripts that rewrite frozen inputs (baselines_tier1, tier3_analysis, make_split), and
# imaging / GPU scripts and their direct readers (e.g. x5_deep_eval needs preds/x5_examples.npz from x5_deep_attention; see scripts/cluster/). Several scripts append a line to reports/test_access_log.csv; that is expected.
# Usage: bash scripts/reproduce_analyses.sh [python]
PY=${1:-python3}
cd "$(dirname "$0")/.."
S="a1_monitoring a1_recertify a2_decision_training a3_subgroup a4_false_omission a5_biopsy_pathway a6_transportability
a7_subtype_models a8_three_way c1_reg_deferral c2_margin_eval c3_vendor_audit c3b_harmonisation c5_rcb_rfs
c6_deferral_signals c7_learning_curve d3_dwi_eval e3_internal_external e9_resplits f1_stats_pack g7_nact_v2 h1_evaluate
h23_resplits h6_prognosis h8_age n10_new_enhancement p4_abbreviated r1_radiologist s2_subtype_mix tier2_rule_out
v2_posthoc x5_tabular x6_deep_variants x8_eval fig_consort fig_evidence
y1_fairness y1b_fairness_guards y2_uncertainty_confidence y2b_uncertainty_signals y2c_calibration_transfer y3_robustness y3b_robustness_fixes
y4_explainability y5_sens_spec y6_qc_validation"
mkdir -p logs
ok=0; bad=""
for s in $S; do
  t=$(date +%s)
  if $PY scripts/$s.py > logs/repro_$s.log 2>&1; then ok=$((ok + 1)); r=ok; else bad="$bad $s"; r=FAIL; fi
  printf "%-24s %-4s %4ss\n" $s $r $(( $(date +%s) - t ))
done
echo "== $ok scripts ran; failed:${bad:- none}"
echo "== committed reports that changed (expect only the access log; see reports/audit_2026-10-19.md for known benign diffs):"
git status --short reports/ report/
