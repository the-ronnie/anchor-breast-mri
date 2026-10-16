# A2 (tabular / fusion layer): training for the rule-out decision

Linear model on the transportable ANCHOR-tab-core inputs (+ the Siamese deep logit), trained either with log-loss (as the frozen models) or with a tail-focused pairwise loss that ranks the lowest-scoring q-fraction of residual-disease training patients above the pCR patients. Threshold: CRC at α = 0.10 on I-SPY 2 cal. Half-split columns: 200 random halves of cal (threshold on one half, evaluated on the other), same splits for all rows.

| Inputs | Objective | Cal AUROC | Cal halves: mean FNR | Cal halves: % pCR cleared | Test FNR (95% CI) | Test % pCR | I-SPY 1 FNR (95% CI) | I-SPY 1 % pCR |
|---|---|---|---|---|---|---|---|---|
| tab-core | log-loss (frozen-style) | 0.784 | 0.099 | 34% | 0.087 (0.04–0.15) | 47% | 0.134 (0.07–0.23) | 73% |
| tab-core | tail-pairwise q = 0.1, λ = 0.01 | 0.712 | 0.096 | 18% | 0.026 (0.01–0.07) | 17% | 0.171 (0.10–0.27) | 33% |
| tab-core | tail-pairwise q = 0.1, λ = 0.1 | 0.639 | 0.086 | 20% | 0.061 (0.02–0.12) | 18% | 0.134 (0.07–0.23) | 23% |
| tab-core | tail-pairwise q = 0.2, λ = 0.01 | 0.734 | 0.098 | 15% | 0.035 (0.01–0.09) | 15% | 0.049 (0.01–0.12) | 20% |
| tab-core | tail-pairwise q = 0.2, λ = 0.1 | 0.654 | 0.089 | 20% | 0.061 (0.02–0.12) | 23% | 0.134 (0.07–0.23) | 27% |
| tab-core | tail-pairwise q = 0.3, λ = 0.01 | 0.722 | 0.095 | 18% | 0.052 (0.02–0.11) | 22% | 0.061 (0.02–0.14) | 17% |
| tab-core | tail-pairwise q = 0.3, λ = 0.1 | 0.725 | 0.092 | 19% | 0.070 (0.03–0.13) | 27% | 0.049 (0.01–0.12) | 20% |
| tab-core | log-loss + 0.1 × tail (q = 0.2) | 0.787 | 0.100 | 38% | 0.096 (0.05–0.16) | 42% | 0.110 (0.05–0.20) | 63% |
| tab-core | log-loss + 0.3 × tail (q = 0.2) | 0.770 | 0.097 | 31% | 0.070 (0.03–0.13) | 30% | 0.110 (0.05–0.20) | 50% |
| tab-core | log-loss + 1.0 × tail (q = 0.2) | 0.727 | 0.097 | 17% | 0.052 (0.02–0.11) | 15% | 0.049 (0.01–0.12) | 17% |
| tab-core | log-loss + 0.1 × tail (q = 0.3) | 0.789 | 0.100 | 38% | 0.096 (0.05–0.16) | 40% | 0.110 (0.05–0.20) | 63% |
| tab-core | log-loss + 0.3 × tail (q = 0.3) | 0.790 | 0.096 | 36% | 0.078 (0.04–0.14) | 38% | 0.110 (0.05–0.20) | 60% |
| tab-core | log-loss + 1.0 × tail (q = 0.3) | 0.764 | 0.097 | 34% | 0.043 (0.01–0.10) | 30% | 0.134 (0.07–0.23) | 40% |
| tab-core + deep logit | log-loss (frozen-style) | 0.793 | 0.098 | 34% | 0.078 (0.04–0.14) | 43% | 0.110 (0.05–0.20) | 57% |
| tab-core + deep logit | tail-pairwise q = 0.1, λ = 0.01 | 0.721 | 0.088 | 21% | 0.052 (0.02–0.11) | 25% | 0.110 (0.05–0.20) | 30% |
| tab-core + deep logit | tail-pairwise q = 0.1, λ = 0.1 | 0.667 | 0.090 | 21% | 0.052 (0.02–0.11) | 22% | 0.146 (0.08–0.24) | 37% |
| tab-core + deep logit | tail-pairwise q = 0.2, λ = 0.01 | 0.740 | 0.089 | 22% | 0.052 (0.02–0.11) | 28% | 0.049 (0.01–0.12) | 17% |
| tab-core + deep logit | tail-pairwise q = 0.2, λ = 0.1 | 0.710 | 0.091 | 19% | 0.061 (0.02–0.12) | 23% | 0.110 (0.05–0.20) | 27% |
| tab-core + deep logit | tail-pairwise q = 0.3, λ = 0.01 | 0.737 | 0.091 | 21% | 0.070 (0.03–0.13) | 30% | 0.037 (0.01–0.10) | 13% |
| tab-core + deep logit | tail-pairwise q = 0.3, λ = 0.1 | 0.738 | 0.089 | 20% | 0.061 (0.02–0.12) | 30% | 0.061 (0.02–0.14) | 23% |
| tab-core + deep logit | log-loss + 0.1 × tail (q = 0.2) | 0.793 | 0.100 | 37% | 0.104 (0.06–0.18) | 45% | 0.110 (0.05–0.20) | 60% |
| tab-core + deep logit | log-loss + 0.3 × tail (q = 0.2) | 0.775 | 0.098 | 33% | 0.070 (0.03–0.13) | 35% | 0.098 (0.04–0.18) | 37% |
| tab-core + deep logit | log-loss + 1.0 × tail (q = 0.2) | 0.714 | 0.092 | 24% | 0.078 (0.04–0.14) | 25% | 0.024 (0.00–0.09) | 7% |
| tab-core + deep logit | log-loss + 0.1 × tail (q = 0.3) | 0.791 | 0.099 | 37% | 0.104 (0.06–0.18) | 43% | 0.110 (0.05–0.20) | 60% |
| tab-core + deep logit | log-loss + 0.3 × tail (q = 0.3) | 0.793 | 0.098 | 39% | 0.104 (0.06–0.18) | 45% | 0.110 (0.05–0.20) | 60% |
| tab-core + deep logit | log-loss + 1.0 × tail (q = 0.3) | 0.773 | 0.101 | 40% | 0.070 (0.03–0.13) | 38% | 0.037 (0.01–0.10) | 17% |
