"""Scanner manufacturer / model per patient at the pre-surgery visit (I-SPY 2 T3 VOLSER DCE; I-SPY 1 MRI4 DCE),
from the IDC index. Label-free. Output: data/derived/scanner_table.csv (run on Ada: needs idc-index)."""
from pathlib import Path

import pandas as pd
from idc_index import IDCClient

ROOT = Path(__file__).resolve().parents[1]
c = IDCClient()
cols = set(c.index.columns)
want = [x for x in ("Manufacturer", "ManufacturerModelName") if x in cols]
d2 = c.sql_query(f"""
  SELECT CAST(regexp_extract(PatientID,'([0-9]+)$',1) AS BIGINT) pid, right(StudyDescription,2) tp, SeriesDescription,
         {', '.join(want)}
  FROM index WHERE collection_id IN ('ispy2','acrin_6698') AND SeriesDescription LIKE '%VOLSER%original DCE'""")
d2 = d2[d2.tp.isin(["T0", "T3"])].copy()
d2["uni"] = d2.SeriesDescription.str.contains("uni-lateral")
d2 = d2.sort_values("uni", ascending=False).drop_duplicates(["pid", "tp"])
w2 = d2.pivot_table(index="pid", columns="tp", values=want, aggfunc="first")
w2.columns = [f"{a}_{b}" for a, b in w2.columns]
w2 = w2.reset_index().rename(columns={"pid": "patient_id"}).assign(cohort="ispy2")
m1 = c.index[(c.index.collection_id == "ispy1") & (c.index.Modality == "MR")][["PatientID", "StudyInstanceUID", "StudyDate"] + want]
st = m1.groupby(["PatientID", "StudyInstanceUID"]).StudyDate.first().dropna().reset_index()
st["visit"] = st.groupby("PatientID").StudyDate.rank(method="first").astype(int)
m1 = m1.merge(st[["StudyInstanceUID", "visit"]], on="StudyInstanceUID")
m1 = m1[m1.visit.isin([1, 4])].assign(tp=lambda x: x.visit.map({1: "T0", 4: "T3"}))
w1 = m1.groupby(["PatientID", "tp"])[want].agg(lambda x: x.mode().iloc[0] if len(x.mode()) else None).unstack("tp")
w1.columns = [f"{a}_{b}" for a, b in w1.columns]
w1 = w1.reset_index().rename(columns={"PatientID": "patient_id"}).assign(cohort="ispy1")
out = pd.concat([w2, w1], ignore_index=True)
out.to_csv(ROOT / "data/derived/scanner_table.csv", index=False)
print(out.groupby("cohort")[f"{want[0]}_T3"].value_counts().to_string())
