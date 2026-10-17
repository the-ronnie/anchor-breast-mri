# E3: internal–external validation (held-out collection or scanner vendor), α = 0.10

Fit on frozen-split TRAIN patients outside the held-out group, CRC threshold on CAL patients outside it; every held-out patient scored once. 'CI ok' = the 95% CI of the observed FNR includes or lies below α (not rejected); 'point ok' = the observed FNR itself is ≤ α.

| Held-out group | Source train / cal | Target n (pCR %) | Model | AUROC | Missed / residual = FNR (95% CI) | % pCR cleared | NPV | CI ok | point ok |
|---|---|---|---|---|---|---|---|---|---|
| collection: acrin_6698 (train on ispy2) | 374 / 128 | 232 (32%) | ANCHOR-tab-core | 0.833 | 13/158 = 0.082 (0.045–0.137) | 50% | 0.74 | yes | yes |
| collection: acrin_6698 (train on ispy2) | 374 / 128 | 232 (32%) | ANCHOR-tab (with BPE) | 0.836 | 12/158 = 0.076 (0.040–0.129) | 47% | 0.74 | yes | yes |
| collection: acrin_6698 (train on ispy2) | 374 / 128 | 232 (32%) | B2 (with BPE) | 0.801 | 14/158 = 0.089 (0.049–0.144) | 45% | 0.70 | yes | yes |
| collection: acrin_6698 (train on ispy2) | 374 / 128 | 232 (32%) | B1 FTV | 0.725 | 27/158 = 0.171 (0.116–0.239) | 46% | 0.56 | **no** | **no** |
| collection: ispy2 (train on acrin_6698) | 143 / 45 | 633 (35%) | ANCHOR-tab-core | 0.739 | 26/413 = 0.063 (0.042–0.091) | 29% | 0.71 | yes | yes |
| collection: ispy2 (train on acrin_6698) | 143 / 45 | 633 (35%) | ANCHOR-tab (with BPE) | 0.740 | 26/413 = 0.063 (0.042–0.091) | 29% | 0.71 | yes | yes |
| collection: ispy2 (train on acrin_6698) | 143 / 45 | 633 (35%) | B2 (with BPE) | 0.703 | 25/413 = 0.061 (0.040–0.088) | 25% | 0.68 | yes | yes |
| collection: ispy2 (train on acrin_6698) | 143 / 45 | 633 (35%) | B1 FTV | 0.681 | 0/413 = 0.000 (0.000–0.009) | 0% | 0.00 | yes | yes |
| vendor: GE (train on the other two) | 184 / 64 | 555 (33%) | ANCHOR-tab-core | 0.794 | 18/371 = 0.049 (0.029–0.076) | 24% | 0.71 | yes | yes |
| vendor: GE (train on the other two) | 184 / 64 | 555 (33%) | ANCHOR-tab (with BPE) | 0.777 | 16/371 = 0.043 (0.025–0.069) | 23% | 0.73 | yes | yes |
| vendor: GE (train on the other two) | 184 / 64 | 555 (33%) | B2 (with BPE) | 0.757 | 12/371 = 0.032 (0.017–0.056) | 23% | 0.78 | yes | yes |
| vendor: GE (train on the other two) | 184 / 64 | 555 (33%) | B1 FTV | 0.683 | 11/371 = 0.030 (0.015–0.052) | 12% | 0.67 | yes | yes |
| vendor: Siemens (train on the other two) | 391 / 128 | 212 (39%) | ANCHOR-tab-core | 0.773 | 19/130 = 0.146 (0.090–0.219) | 55% | 0.70 | yes | **no** |
| vendor: Siemens (train on the other two) | 391 / 128 | 212 (39%) | ANCHOR-tab (with BPE) | 0.771 | 20/130 = 0.154 (0.097–0.228) | 48% | 0.66 | yes | **no** |
| vendor: Siemens (train on the other two) | 391 / 128 | 212 (39%) | B2 (with BPE) | 0.726 | 20/130 = 0.154 (0.097–0.228) | 40% | 0.62 | yes | **no** |
| vendor: Siemens (train on the other two) | 391 / 128 | 212 (39%) | B1 FTV | 0.689 | 20/130 = 0.154 (0.097–0.228) | 41% | 0.63 | yes | **no** |
| vendor: Philips (train on the other two) | 459 / 154 | 98 (29%) | ANCHOR-tab-core | 0.807 | 12/70 = 0.171 (0.092–0.280) | 46% | 0.52 | yes | **no** |
| vendor: Philips (train on the other two) | 459 / 154 | 98 (29%) | ANCHOR-tab (with BPE) | 0.806 | 12/70 = 0.171 (0.092–0.280) | 46% | 0.52 | yes | **no** |
| vendor: Philips (train on the other two) | 459 / 154 | 98 (29%) | B2 (with BPE) | 0.798 | 7/70 = 0.100 (0.041–0.195) | 39% | 0.61 | yes | yes |
| vendor: Philips (train on the other two) | 459 / 154 | 98 (29%) | B1 FTV | 0.759 | 8/70 = 0.114 (0.051–0.213) | 46% | 0.62 | yes | **no** |

Not rejected (CI) / point estimate ≤ α, out of 5 held-out groups: ANCHOR-tab (with BPE) 5/5 and 3/5; ANCHOR-tab-core 5/5 and 3/5; B1 FTV 4/5 and 2/5; B2 (with BPE) 5/5 and 4/5.
