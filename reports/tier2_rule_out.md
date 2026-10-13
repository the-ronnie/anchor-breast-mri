# Tier 2: certified rule-out on the calibration split (test untouched)

Each row: thresholds fitted on a random half of cal, evaluated on the other half, 200 repeats.

| Model | Method | α | mean FNR | 90th pct FNR | mean yield (all) | mean yield (pCR) | runs with zero yield |
|---|---|---|---|---|---|---|---|
| B0_clinical | crc | 0.05 | 0.040 | 0.086 | 0.099 | 0.212 | 0.00 |
| B0_clinical | mondrian | 0.05 | 0.058 | 0.121 | 0.099 | 0.178 | 0.00 |
| B0_clinical | np_d10 | 0.05 | 0.018 | 0.051 | 0.049 | 0.111 | 0.01 |
| B0_clinical | crc | 0.1 | 0.093 | 0.161 | 0.171 | 0.323 | 0.00 |
| B0_clinical | mondrian | 0.1 | 0.137 | 0.208 | 0.202 | 0.328 | 0.00 |
| B0_clinical | np_d10 | 0.1 | 0.053 | 0.110 | 0.122 | 0.255 | 0.00 |
| B1_ftv_T3_pch | crc | 0.05 | 0.029 | 0.086 | 0.037 | 0.050 | 0.61 |
| B1_ftv_T3_pch | mondrian | 0.05 | 0.035 | 0.086 | 0.041 | 0.052 | 0.40 |
| B1_ftv_T3_pch | np_d10 | 0.05 | 0.005 | 0.000 | 0.005 | 0.005 | 0.94 |
| B1_ftv_T3_pch | crc | 0.1 | 0.090 | 0.158 | 0.132 | 0.212 | 0.00 |
| B1_ftv_T3_pch | mondrian | 0.1 | 0.101 | 0.169 | 0.139 | 0.210 | 0.00 |
| B1_ftv_T3_pch | np_d10 | 0.1 | 0.047 | 0.103 | 0.061 | 0.089 | 0.34 |
| B2_multifeature_subtype | crc | 0.05 | 0.037 | 0.083 | 0.093 | 0.198 | 0.01 |
| B2_multifeature_subtype | mondrian | 0.05 | 0.046 | 0.091 | 0.098 | 0.196 | 0.01 |
| B2_multifeature_subtype | np_d10 | 0.05 | 0.017 | 0.050 | 0.041 | 0.086 | 0.10 |
| B2_multifeature_subtype | crc | 0.1 | 0.092 | 0.157 | 0.159 | 0.287 | 0.00 |
| B2_multifeature_subtype | mondrian | 0.1 | 0.106 | 0.167 | 0.180 | 0.323 | 0.00 |
| B2_multifeature_subtype | np_d10 | 0.1 | 0.048 | 0.099 | 0.112 | 0.236 | 0.01 |
| B3_radiomics | crc | 0.05 | 0.044 | 0.098 | 0.074 | 0.132 | 0.03 |
| B3_radiomics | mondrian | 0.05 | 0.049 | 0.102 | 0.073 | 0.121 | 0.01 |
| B3_radiomics | np_d10 | 0.05 | 0.016 | 0.052 | 0.036 | 0.073 | 0.07 |
| B3_radiomics | crc | 0.1 | 0.096 | 0.158 | 0.170 | 0.314 | 0.00 |
| B3_radiomics | mondrian | 0.1 | 0.111 | 0.182 | 0.167 | 0.275 | 0.00 |
| B3_radiomics | np_d10 | 0.1 | 0.055 | 0.113 | 0.094 | 0.167 | 0.01 |
| B4_nnunet_T3 | crc | 0.05 | 0.042 | 0.091 | 0.073 | 0.133 | 0.10 |
| B4_nnunet_T3 | mondrian | 0.05 | 0.058 | 0.113 | 0.090 | 0.149 | 0.04 |
| B4_nnunet_T3 | np_d10 | 0.05 | 0.020 | 0.055 | 0.029 | 0.048 | 0.25 |
| B4_nnunet_T3 | crc | 0.1 | 0.100 | 0.179 | 0.151 | 0.252 | 0.00 |
| B4_nnunet_T3 | mondrian | 0.1 | 0.113 | 0.190 | 0.170 | 0.279 | 0.00 |
| B4_nnunet_T3 | np_d10 | 0.1 | 0.053 | 0.113 | 0.096 | 0.177 | 0.04 |
| ANCHOR_tab_bed | crc | 0.05 | 0.041 | 0.091 | 0.104 | 0.225 | 0.00 |
| ANCHOR_tab_bed | mondrian | 0.05 | 0.035 | 0.088 | 0.098 | 0.218 | 0.00 |
| ANCHOR_tab_bed | np_d10 | 0.05 | 0.016 | 0.048 | 0.061 | 0.148 | 0.01 |
| ANCHOR_tab_bed | crc | 0.1 | 0.099 | 0.175 | 0.188 | 0.361 | 0.00 |
| ANCHOR_tab_bed | mondrian | 0.1 | 0.113 | 0.190 | 0.189 | 0.338 | 0.00 |
| ANCHOR_tab_bed | np_d10 | 0.1 | 0.054 | 0.109 | 0.122 | 0.253 | 0.00 |
