# Regulatory, ethical, data-protection and societal considerations

FUTURE-AI **General 2** (data protection), **5** (regulation), **6** (ethics), **7** (society). This is a project-level scoping note, **not legal advice**. Every statement about the law must be confirmed by the deploying institution's regulatory, legal and ethics offices before any use. Sources were checked on 13 Nov 2026.

## Regulation (General 5)

- **India, devices.** The CDSCO issued a final *Guidance Document on Medical Device Software* under the Medical Devices Rules, 2017 (document CDSCO/MD/GD/MDSW/01/2026, dated 21 July 2026, 62 pages), covering software as a medical device and keeping the four risk classes A to D. A tool that informs who is offered a post-chemotherapy biopsy instead of direct surgery is software that informs a clinical decision; its class and the route (licence, clinical evidence) are to be decided with the regulator. Until then the project is **research use only**. Sources: [Mondaq summary](https://www.mondaq.com/india/healthcare/1826286/cdsco-publishes-guidance-on-medical-device-software-under-mdr-2017), [Cyril Amarchand Mangaldas note](https://corporate.cyrilamarchandblogs.com/2026/01/medical-device-as-software-has-cdsco-guidance-changed-the-rules/).
- **India, AI in biomedical research and healthcare.** The ICMR *Ethical Guidelines for Application of Artificial Intelligence in Biomedical Research and Healthcare* (2023) set principles (autonomy, safety, trustworthiness: valid, explainable, transparent), a review process and governance for AI tools; ethics committee review applies. Source: [ICMR](https://www.icmr.gov.in/ethical-guidelines-for-application-of-artificial-intelligence-in-biomedical-research-and-healthcare).
- **EU and other markets (for reference).** The EU AI Act treats medical AI as high risk (conformity assessment); not applicable to the current plan.

## Data protection (General 2)

- **Law.** The Digital Personal Data Protection Act, 2023 and the DPDP Rules, 2025 (notified 13 Nov 2025). Research with health data is subject to conditions; the research exemption is conditional (the data must be used only for the research purpose and the Rules' second schedule applies) and does not cover using results to make decisions about identifiable people. Sources: [Hogan Lovells](https://www.hoganlovells.com/en/publications/indias-digital-personal-data-protection-act-2023-brought-into-force-), [KPMG India](https://kpmg.com/in/en/insights/2025/12/the-privacy-prescription-impact-of-dpdp-act-and-rules-in-healthcare-and-life-sciences-sector.html). The hospital's legal office decides how this applies.
- **Design choices already made:** processing on site; de-identification at the hospital before any data leaves it, as the clinical partner requested; no identifiable data in logs (HMAC case reference, no free text); aggregate audit reports only; no patient-level data in this repository (only aggregate QC ranges); public trial data used for development under the TCIA / IDC terms.
- **To do at a site:** a data protection impact assessment; a data-sharing agreement; retention and deletion rules; role-based access; protection of the deployment against malicious access (cybersecurity review by the hospital IT).
- **De-identification of DICOM** (scanner headers, burned-in text, dates, free-text fields, and the risk of re-identification from the images themselves) needs its own tool and validation; it is **not yet built** (`reports/future_ai_checklist.md`).

## Ethics (General 6)

| Issue | Position |
|---|---|
| Harm from a wrong "clear" | Cleared patients go to biopsy; the miss rate is monitored; no deployment without a prospective silent phase |
| Autonomy and consent | The patient's choice of surgery stays; the tool is not shown to patients as a risk score; consent for research data use is a matter for the ethics committee |
| Transparency | Leaflet, technical document and known limits are available to users |
| Equity | Uneven protection across subtypes, ages and scanners is disclosed; local validation before use; no use where unvalidated |
| Overclaiming | The poster, paper and leaflet avoid "guarantee" and state targets and intervals |
| Use of public data | Developed on public, de-identified trial data; no new patient contact |

## Social and societal issues (General 7)

- **Workforce.** Positioned as a second reader to support, not replace, the radiologist; risk of deskilling and automation bias noted (R2, R17) and to be studied.
- **Access and cost.** Runs on one GPU in about a minute per patient; the aim is to reduce unneeded surgery, but any benefit depends on a biopsy pathway being available and affordable.
- **Environmental cost.** Not measured. Inference takes about a minute per patient on one GPU; the training energy was not recorded and should be if a deployment is planned.
- **Public trust.** Honest statements about limits matter more than headline numbers; the poster and leaflet follow that rule.

## Engagement needed that has not happened

Clinicians (radiologists, surgeons, oncologists), patient representatives, an ethicist and legal advice have not been engaged beyond the first exchange with the clinical partner (`stakeholder_log.md`).
