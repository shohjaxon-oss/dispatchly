# Golden Set Anonymisation & Consented Curation Protocol

* Version: 1.0.0
* Date: 2026-11-27
* Scope: Inbound freight emails, rate confirmation PDFs, electronic load tenders

## 1. Ethical Principles and Legal Basis

To evaluate and continuously benchmark AI extraction accuracy, YOLBARS maintains an offline evaluation suite ("Golden Set"). Live broker communication contains proprietary commercial rates, shipper facility addresses, and personal contact numbers.

Under our data ethics charter:
1. **Zero Raw PII in Repositories**: No real driver phone numbers, personal email addresses, or tax IDs may be committed to version control.
2. **Synthetic Substitution**: All real human names and phone numbers are replaced with realistic synthetic equivalents (e.g. `(555) 01X-XXXX`, `rep@synthetic-logistics.test`).
3. **Commercial Perturbation**: Linehaul rates are perturbed within +/- 2-5% of real market distributions to safeguard proprietary commercial negotiations.
4. **Tenant Segregation**: Golden set samples are isolated from live production databases and used strictly in offline CI evaluation harnesses (`make eval`).

## 2. Redaction Pipeline

Before any email or document enters `docs/eval/golden_set.jsonl`, it passes through the following automated redaction steps:
* **Driver & Rep Names**: Replaced with synthetic names from the US Census naming database.
* **Phone Numbers**: Normalised to the standard `555-01XX` fictional telephone exchange reserved under NANP.
* **Email Addresses**: Replaced with `@example.com` or `@yolbars.internal` test domains.
* **Carrier Dot/MC**: Replaced with randomised 6-digit test MC numbers.

## 3. Ground Truth Annotation Standard

Each annotated item in the Golden Set must be independently labeled or verified by two human reviewers (dispetchers) to establish ground truth annotations with Cohen's Kappa inter-annotator agreement $\kappa \ge 0.88$.
