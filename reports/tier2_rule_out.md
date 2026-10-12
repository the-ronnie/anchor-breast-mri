# Tier 2: certified rule-out on the calibration split (test untouched)

Each row: thresholds fitted on a random half of cal, evaluated on the other half, 200 repeats.

| Model | Method | α | mean FNR | 90th pct FNR | mean yield (all) | mean yield (pCR) | runs with zero yield |
|---|---|---|---|---|---|---|---|
| prelim_B0b_subtype_age_mp_arm | crc | 0.05 | 0.040 | 0.086 | 0.099 | 0.212 | 0.00 |
| prelim_B0b_subtype_age_mp_arm | mondrian | 0.05 | 0.058 | 0.121 | 0.099 | 0.178 | 0.00 |
| prelim_B0b_subtype_age_mp_arm | np_d10 | 0.05 | 0.018 | 0.051 | 0.049 | 0.111 | 0.01 |
| prelim_B0b_subtype_age_mp_arm | crc | 0.1 | 0.093 | 0.161 | 0.171 | 0.323 | 0.00 |
| prelim_B0b_subtype_age_mp_arm | mondrian | 0.1 | 0.137 | 0.208 | 0.202 | 0.328 | 0.00 |
| prelim_B0b_subtype_age_mp_arm | np_d10 | 0.1 | 0.053 | 0.110 | 0.122 | 0.255 | 0.00 |
| prelim_B2b_multifeature_subtype | crc | 0.05 | 0.031 | 0.094 | 0.173 | 0.468 | 0.00 |
| prelim_B2b_multifeature_subtype | mondrian | 0.05 | 0.032 | 0.091 | 0.169 | 0.457 | 0.00 |
| prelim_B2b_multifeature_subtype | np_d10 | 0.05 | 0.000 | 0.000 | 0.000 | 0.000 | 1.00 |
| prelim_B2b_multifeature_subtype | crc | 0.1 | 0.096 | 0.194 | 0.233 | 0.522 | 0.00 |
| prelim_B2b_multifeature_subtype | mondrian | 0.1 | 0.112 | 0.223 | 0.245 | 0.525 | 0.00 |
| prelim_B2b_multifeature_subtype | np_d10 | 0.1 | 0.031 | 0.094 | 0.173 | 0.468 | 0.00 |
