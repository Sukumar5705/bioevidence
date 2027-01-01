# BioEvidence | Technical evaluation report

E. Sukumar · ASPIRE10X · 1 January 2027

## 1. Executive summary

BioEvidence adapts the LexGraph architecture to biomedical claim verification using SciFact. It combines FAISS dense retrieval, BM25 sparse retrieval, a MedCPT cross-encoder, study-design/temporal authority scoring, sentence-level rationale selection, document stance prediction, citation checks and potential inter-study conflict detection. The system serves previously unseen claims through CPU FastAPI.

**Verified outcomes.** Historical full top-3 retrieval returns 179/209 gold documents versus 145/209 for TF-IDF. The corrected live full system with the locked policy achieved 0.571429 official abstract+rationale F1 and 0.6718 claim macro F1 across 300 development claims. Corrected CPU Docker passed 40 fast tests and 5 live tests (45/45).

**Interpretation.** The 0.5714 result is exploratory development evidence, not an independent test score. Under the same raw evidence policy, corrected full achieved 0.5225 vs 0.5202 for hybrid+CE and 0.5000 for TF-IDF. raw claim macro F1 remained slightly below baseline. Authority and conflict handling provide evidence assessment, not a guarantee of higher accuracy.



## 2. Dataset, baseline and experimental protocol

- SciFact: 5,183 abstracts, 809 training claims, 300 labeled development claims. 1,109 labeled claims total. Train/dev claim ID overlap is zero. The unlabeled test split is not scored.
- Original VeriSci: TF-IDF (unigrams/bigrams, English stopwords, top 3), RoBERTa-large rationale selection, RoBERTa-large FEVER/SciFact label prediction, merge and official verisci/evaluate/pipeline.py. Historical baseline prediction and metric parity passed on all 300 claims.
- Phase 5 compares six retrieval variants with a shared verifier. Phase 11I fixes live formatting and evaluates each retrieval variant under raw and locked policies separately.
- Five-fold protocol: 1,109 labeled claims, 5 disjoint outer folds, 10 independently trained rationale/label models, fixed final epoch, 2 epochs, seed 42, reduced budget, FP16, effective batch size 32, max length 512, no outer-fold training per manifest. Separate CV on combined labeled pool, not exact published training recipe. Six methods x 1,109 = 6,654 OOF predictions.
- Later refinements reuse the inspected development split. Phase 11I selects formatting using 40 claim IDs against historical model outputs (not gold labels) and checks the remaining 260. final evaluation uses all 300. This is a reproduction check, not independent validation.

**Metrics.** Abstract retrieval F1 is micro F1 of retrieved top-3 IDs versus annotated evidence document IDs, ignoring stance. Official abstract label-only F1 requires correct document and label. abstract+rationale additionally requires rationale coverage. Sentence selection F1 scores sentence identification. sentence+label F1 scores evidence sentences with stance. Claim macro F1 separately averages SUPPORT, CONTRADICT, NOINFO. empty/mixed evidence is mapped to NOINFO. A potential conflict is not itself a gold label.

## 3. Architecture and engineering

**Retrieval.** MedCPT Query and Article Encoders produce 768-dimensional vectors. FAISS IndexFlatIP performs inner-product search. BM25 k1=1.5, b=0.75. Each branch retrieves 50 candidates. Equal-weight reciprocal rank fusion (k=60) combines them. MedCPT cross-encoder reranks the top 20 fused candidates. Three documents advance to verification.

**Authority ranking.** Full score = 0.7 x normalized CE relevance + 0.2 x study-design authority + 0.1 x temporal authority. Favor stronger designs such as reviews and randomized trials when identifiable. Unknown metadata has neutral score 0.5. Runtime reports 2,803/5,183 abstracts with available metadata. Temporal-only ranking matched CE historically. authority is an imperfect heuristic, not clinical certainty.

**Verification.** RoBERTa selects sentences (threshold 0.5). label model consumes selected sentences in corpus order joined by spaces, paired with claim. Correct format: evidence first, claim second. Labels: CONTRADICT, NOINFO (NOT_ENOUGH_INFO in VeriSci), SUPPORT. No threshold tuning against development gold for Phase 11I.

**Citation and conflict policy.** Citations preserve document ID, zero-based sentence index, original text and hash. Locked policy rejects invalid citations, missing rationale, NOINFO, retraction flags or insufficient confidence/coverage/marker alignment. Opposing accepted evidence from distinct publications triggers a potential conflict and NOINFO abstention. Shared terms are context signals, not proof of comparable study population/intervention/outcome.

**Service.** FastAPI exposes live inference, schema validation, readiness/capabilities and bounded concurrency. CPU Docker packages pinned dependencies, read-only runtime mount, and non-root user. Gold annotations and stored predictions are for evaluation only, not inference.

## 4. Historical 300-claim ablation

| Method | Retrieval F1 | Sentence F1 | Sentence+label | Abstract label | Abstract+rationale | Claim macro F1 |
| --- | --- | --- | --- | --- | --- | --- |
| TF-IDF + RoBERTa | 0.2615 | 0.4825 | 0.4310 | 0.5206 | 0.5000 | 0.6588 |
| FAISS + BM25 + RRF | 0.3120 | 0.4880 | 0.4373 | 0.5289 | 0.5067 | 0.6575 |
| Hybrid + CE | 0.3210 | 0.5020 | 0.4456 | 0.5348 | 0.5079 | 0.6467 |
| Authority only | 0.3228 | 0.5054 | 0.4489 | 0.5393 | 0.5124 | 0.6493 |
| Temporal only | 0.3210 | 0.5020 | 0.4456 | 0.5348 | 0.5079 | 0.6467 |
| Full BioEvidence | 0.3228 | 0.5047 | 0.4483 | 0.5381 | 0.5112 | 0.6457 |

| Method | Recall@3 micro | Evidence-claim hit rate | Gold hits / 209 | Retrieved docs |
| --- | --- | --- | --- | --- |
| TF-IDF + RoBERTa | 0.6938 | 0.7553 | 145 | 900 |
| FAISS + BM25 + RRF | 0.8278 | 0.8883 | 173 | 900 |
| Hybrid + CE | 0.8517 | 0.9149 | 178 | 900 |
| Authority only | 0.8565 | 0.9149 | 179 | 900 |
| Temporal only | 0.8517 | 0.9149 | 178 | 900 |
| Full BioEvidence | 0.8565 | 0.9149 | 179 | 900 |

Original full improves abstract retrieval F1 by 6.13 percentage points and abstract+rationale F1 by 1.12 points versus TF-IDF. Recall rises from 69.38% to 85.65%. original full claim macro F1 declines 1.30 points. Authority-only slightly improves development F1 over CE, while temporal-only matches CE.

All 1,800 historical development rows (6 x 300) are included. The retrieval-only metric uses original top-3 candidates. The Phase 11I import script calculates corrected retrieval-only F1 separately from live candidates and gold annotations.

## 5. Corrected live 300-claim ablation (11I)

| Method | Policy | Sentence F1 | Sentence+label | Abstract label | Abstract+rationale | Claim macro F1 | Accuracy |
| --- | --- | --- | --- | --- | --- | --- | --- |
| TF-IDF + RoBERTa | raw | 0.4825 | 0.4310 | 0.5206 | 0.5000 | 0.6588 | 0.6833 |
| TF-IDF + RoBERTa | locked | 0.4750 | 0.4234 | 0.5210 | 0.5030 | 0.6365 | 0.6533 |
| Hybrid + CE | raw | 0.5087 | 0.4525 | 0.5471 | 0.5202 | 0.6467 | 0.6667 |
| Hybrid + CE | locked | 0.5295 | 0.4690 | 0.5858 | 0.5646 | 0.6708 | 0.6867 |
| Full BioEvidence | raw | 0.5121 | 0.4555 | 0.5495 | 0.5225 | 0.6475 | 0.6667 |
| Full BioEvidence | locked | 0.5366 | 0.4756 | 0.5926 | 0.5714 | 0.6718 | 0.6867 |

| Method | Top-3 exact order | Mean overlap /3 | Raw evidence parity | Raw stance parity |
| --- | --- | --- | --- | --- |
| TF-IDF + RoBERTa | 100.00% | 3.0000 | 100.00% | 100.00% |
| Hybrid + CE | 84.00% | 2.9000 | 97.00% | 99.33% |
| Full BioEvidence | 84.67% | 2.9033 | 96.67% | 98.33% |

Raw evidence retains non-NOINFO labels with selected rationales. Locked evidence applies acceptance rules. Compare methods within the same policy: raw full abstract+rationale F1 0.5225 vs raw TF-IDF 0.5000 (+2.25 pp). locked full 0.5714 vs locked TF-IDF 0.5030 (+6.84 pp), and vs locked CE 0.5646 (+0.68 pp). Locked full macro F1 0.6718 vs locked TF-IDF 0.6365 (+3.53 pp). Not independently validated clinical accuracy.

TF-IDF raw exactly reproduces historical evidence for 300/300. Full raw evidence parity is 96.67% (290/300) and stance parity 98.33% (295/300). CE 97% (291/300) and 99.33% (298/300). Full exact top-3 order is 84.67%, CE 84%. Exact numerical end-to-end parity is not established. The corrected CPU Docker path was validated, but 300-claim accuracy is measured in the GPU notebook, not HTTP Docker.

The corrected top-3 retrieval micro F1 was 26.15% for TF-IDF and 32.64% for both hybrid variants (+6.49 percentage points). Each hybrid found 181 of 209 annotated documents versus 145 for TF-IDF. Equal hit counts can include different documents. The locked policy flagged 2 TF-IDF claims and 5 claims per hybrid method for review. These counts measure potential conflicts, with no independent conflict labels.


## 6. Five-fold cross-validation and exploratory refinements

| Method | Sentence F1 | Sentence+label | Abstract label | Abstract+rationale |
| --- | --- | --- | --- | --- |
| Authority only | 0.4688 ± 0.0111 | 0.4214 ± 0.0086 | 0.5473 ± 0.0124 | 0.4941 ± 0.0321 |
| Full BioEvidence | 0.4665 ± 0.0123 | 0.4191 ± 0.0112 | 0.5448 ± 0.0100 | 0.4917 ± 0.0318 |
| Hybrid + CE | 0.4717 ± 0.0108 | 0.4238 ± 0.0081 | 0.5469 ± 0.0137 | 0.4947 ± 0.0338 |
| FAISS + BM25 + RRF | 0.4553 ± 0.0124 | 0.4087 ± 0.0078 | 0.5371 ± 0.0151 | 0.4818 ± 0.0279 |
| Temporal only | 0.4717 ± 0.0108 | 0.4238 ± 0.0081 | 0.5469 ± 0.0137 | 0.4947 ± 0.0338 |
| TF-IDF + RoBERTa | 0.4371 ± 0.0129 | 0.3888 ± 0.0166 | 0.5152 ± 0.0155 | 0.4664 ± 0.0330 |

| Phase | Configuration | Sentence F1 | Sentence+label | Abstract label | Abstract+rationale |
| --- | --- | --- | --- | --- | --- |
| Phase_04B | design | 0.5291 | 0.4679 | 0.5851 | 0.5638 |
| Phase_04B | full | 0.5291 | 0.4679 | 0.5851 | 0.5638 |
| Phase_04B | hybrid_5c | 0.5386 | 0.4781 | 0.5910 | 0.5699 |
| Phase_04B | previous_full_5c | 0.5341 | 0.4734 | 0.5895 | 0.5684 |
| Phase_04B | tfidf_original | 0.4825 | 0.4310 | 0.5206 | 0.5000 |
| Phase_04B | year | 0.5364 | 0.4758 | 0.5873 | 0.5661 |
| Phase_06 | combined | 0.5329 | 0.4731 | 0.5833 | 0.5625 |
| Phase_06 | guarded_authority | 0.5386 | 0.4781 | 0.5910 | 0.5699 |
| Phase_06 | hybrid_5c | 0.5386 | 0.4781 | 0.5910 | 0.5699 |
| Phase_06 | previous_full_5c | 0.5341 | 0.4734 | 0.5895 | 0.5684 |
| Phase_06 | recovery_only | 0.5329 | 0.4731 | 0.5833 | 0.5625 |
| Phase_06 | tfidf_original | 0.4825 | 0.4310 | 0.5206 | 0.5000 |

Five-fold mean evidence metrics improve with Hybrid+CE and full vs baseline. full authority ranking slightly trails CE. Phase 5C hybrid 0.5699 and full 0.5684 development abstract+rationale F1 demonstrate potential policy gains. Phase 6 combined 0.5625 regresses vs 5C. These refinements are exploratory and not independent test results.

## 7. Statistical error analysis

Historical error counts (same convention):

| Method | False SUPPORT / 112 | Missed CONTRADICT rationale / 71 |
| --- | --- | --- |
| Authority only | 25 (22.32%) | 39 (54.93%) |
| Full BioEvidence | 25 (22.32%) | 39 (54.93%) |
| Hybrid + CE | 25 (22.32%) | 39 (54.93%) |
| FAISS + BM25 + RRF | 23 (20.54%) | 38 (53.52%) |
| Temporal only | 25 (22.32%) | 39 (54.93%) |
| TF-IDF + RoBERTa | 14 (12.50%) | 45 (63.38%) |

| Method vs TF-IDF | Macro F1 delta (pp) | 95% CI (pp) | Corrected / regressed | McNemar p |
| --- | --- | --- | --- | --- |
| Hybrid + CE | -1.21 | [-5.42, 2.88] | 18/23 | 0.5327 |
| Full BioEvidence | -1.30 | [-5.57, 2.75] | 18/23 | 0.5327 |

Paired bootstrap: 5,000 repetitions, seed 42. Original McNemar exact p=0.5327 for both comparisons. intervals include zero. No significant original claim-level improvement is demonstrated.

Corrected Phase 11I error counts:
| Method | Policy | False SUPPORT / 112 | Missed CONTRADICT rationale / 71 | Empty evidence / 300 |
| --- | --- | --- | --- | --- |
| TF-IDF + RoBERTa | raw | 14 (12.50%) | 44 (61.97%) | 152 |
| TF-IDF + RoBERTa | locked | 8 (7.14%) | 44 (61.97%) | 181 |
| Hybrid + CE | raw | 25 (22.32%) | 38 (53.52%) | 123 |
| Hybrid + CE | locked | 15 (13.39%) | 39 (54.93%) | 147 |
| Full BioEvidence | raw | 25 (22.32%) | 38 (53.52%) | 124 |
| Full BioEvidence | locked | 15 (13.39%) | 39 (54.93%) | 148 |

Locked full false SUPPORT is 15/112 compared with raw full 25/112. missed contradiction rationales are 39/71 vs 38/71. Locked full produces more false SUPPORT than locked TF-IDF (15 vs 8). Historical missed-rationale and Phase 11I subset-rule counts differ: raw TF-IDF 44 vs historical 45 despite exact evidence parity. Compare within each convention, not across these counts directly. Ten original potential-conflict claims were recorded. independent conflict labels and contextual validation are unavailable. The paired tests apply only to the original predictions.

## 8. Runtime correction and latency

Earlier full live GPU produced 258/300 empty-evidence claims and macro F1 0.3099, despite exact TF-IDF retrieval. Original VeriSci source used evidence/claim. runtime used claim/evidence. Both rationale and label input orders were fixed without retraining. On the 260-claim replication portion, rationale exact agreement 69.54% → 99.92% (1,274 document pairs). label agreement 47.23% → 100% (379 active pairs). confidence MAE 0.171731 → 0.000371. Full locked macro F1 reached 0.6718 and empty evidence fell to 148. Versions and batch settings also changed across notebooks. not every difference can be attributed solely to input order.

Phase 11I: Tesla T4, FP32, batch 16, PyTorch 2.11.0+cu130, Transformers 4.57.6. 900 calls / 300 claims / 3 methods. Timing includes live retrieval, verification, both raw and locked output construction, excludes warmup and network.
| Method | 11I GPU mean s | Median s | P95 s |
| --- | --- | --- | --- |
| TF-IDF + RoBERTa | 0.6361 | 0.5704 | 1.1308 |
| Hybrid + CE | 1.2913 | 1.2064 | 1.9721 |
| Full BioEvidence | 1.3006 | 1.2022 | 2.0193 |


Phase 11H earlier comparison on the same 30 stratified CPU/GPU claims (CPU batch 4, GPU batch 8, older mismatched verifier). Configuration speedups, not isolated hardware effects:
| Method | 11H CPU mean s (n=30) | 11H GPU mean s (n=30) | Speedup |
| --- | --- | --- | --- |
| TF-IDF + RoBERTa | 13.1111 | 0.5251 | 24.97x |
| Hybrid + CE | 28.9124 | 1.0403 | 27.79x |
| Full BioEvidence | 27.5677 | 1.0544 | 26.15x |

Corrected CPU Docker: scripted smoke request 38.68 s (SUPPORT). manual request claim 51 23.36 s (CONTRADICT). Individual measurements, not dataset means. No benchmark-wide corrected CPU/GPU speedup is claimed.

## 9. Ten before-and-after verification examples

Historical examples span corrected stances, evidence changes, errors and potential conflicts. Phase 05 examples use original full. Phase 06 examples use exploratory combined refinement, not final 11I. Brackets are zero-based sentence indices. Correct stance does not always mean correct gold citation.
| ID / phase | Gold | Before → after | Before evidence | After evidence |
| --- | --- | --- | --- | --- |
| 51 / 05 | CONTRADICT | CONTRADICT → NOINFO | 2140497 [6, 7] | 45638119 [4]. 8963413 [2] |
| 54 / 05 | CONTRADICT | NOINFO → NOINFO | None | 3619931 [2, 6]. 49556906 [5, 6, 7] |
| 53 / 06 | SUPPORT | NOINFO → SUPPORT | None | 45638119 [4] |
| 113 / 06 | SUPPORT | NOINFO → SUPPORT | 1759213 [6]. 26199970 [9] | 6157837 [2, 7]. 1759213 [6] |
| 185 / 06 | CONTRADICT | NOINFO → CONTRADICT | None | 23557241 [6] |
| 452 / 06 | CONTRADICT | NOINFO → CONTRADICT | None | 16237005 [3] |
| 36 / 06 | NOINFO | CONTRADICT → NOINFO | 33409100 [8] | None |
| 261 / 06 | SUPPORT | SUPPORT → SUPPORT | 32322418 [11]. 46743299 [7, 9] | 1122279 [10] |
| 501 / 06 | SUPPORT | NOINFO → NOINFO | None | 17930286 [12]. 24865781 [1] |
| 72 / 06 | NOINFO | NOINFO → CONTRADICT | None | 6076903 [3, 6] |

**51 — ALDH1 expression is associated with better breast cancer outcomes.**
Gold: CONTRADICT. baseline: CONTRADICT. after: NOINFO. Potential Conflict.

**54 — AMP-activated protein kinase (AMPK) activation increases inflammation-related fibrosis in the lungs.**
Gold: CONTRADICT. baseline: NOINFO. after: NOINFO. Potential Conflict.

**53 — ALDH1 expression is associated with poorer prognosis in breast cancer.**
Gold: SUPPORT. baseline: NOINFO. after: SUPPORT. Corrected Support.

**113 — Angiotensin converting enzyme inhibitors are associated with increased risk for functional renal insufficiency.**
Gold: SUPPORT. baseline: NOINFO. after: SUPPORT. Corrected Support.

**185 — Breast cancer development is determined exclusively by genetic factors.**
Gold: CONTRADICT. baseline: NOINFO. after: CONTRADICT. Corrected Contradict.

**452 — Gene expression does not vary appreciably across genetically identical cells.**
Gold: CONTRADICT. baseline: NOINFO. after: CONTRADICT. Corrected Contradict.

**36 — A deficiency of vitamin B12 increases blood levels of homocysteine.**
Gold: NOINFO. baseline: CONTRADICT. after: NOINFO. Corrected Noinfo.

**261 — Chronic aerobic exercise alters endothelial function, improving vasodilating mechanisms mediated by NO.**
Gold: SUPPORT. baseline: SUPPORT. after: SUPPORT. Evidence Improvement.

**501 — Headaches are not correlated with cognitive impairment.**
Gold: SUPPORT. baseline: NOINFO. after: NOINFO. Evidence Improvement.

**72 — Activator-inhibitor pairs are provided dorsally by Admpchordin.**
Gold: NOINFO. baseline: NOINFO. after: CONTRADICT. Regression.

Claims 185 and 452 have corrected stances but non-gold evidence IDs. 261 improves document alignment but not necessarily full rationale. 501 remains wrong. 72 regresses. Full text and titles: docs/VERIFICATION_EXAMPLES.md. Separate corrected CPU API example: claim 51 ALDH1 expression and better outcomes returned CONTRADICT, accepted doc 45638119, no detected conflict, consistent with gold stance. Not a general clinical conclusion.

## 10. Deployment, reproducibility and limitations

Google Cloud Shell CPU Docker, 1 January 2027: build passed, 40 fast tests (1 warning, 1.79 s), 5 model-backed tests (5 warnings, 120.02 s), total 45/45, exit code 0. Four models loaded, 5,183 corpus abstracts, 36 runtime files verified. cleanup successful. First manual health request arrived during startup and failed, subsequent capability/verification requests succeeded. 

GET /health, GET /ready, GET /api/v1/capabilities, POST /api/v1/verify. Methods bioevidence and cross_encoder, optional retrieval trace. Baseline is notebook benchmark only, not a separate API method. API returns real citations, scores, verdict, decision status and conflict context. Research prototype, not clinical advice.



Runtime weights and indexes are distributed separately through Kaggle. Access requires permission to download the matching 3.6 GB runtime. See docs/REPRODUCIBILITY.md for the manifest hash, environment and evaluation commands.

## 11. Evidence and references

- Historical: evaluation/historical/benchmarks/complete_ablation.csv, official metrics, cross_validation/cv_summary.csv, cv_integrity.csv, error_analysis and predictions.
- Phase 11H: evaluation/phase11h/benchmarks/gpu_latency_summary.csv, cpu_gpu_comparison.csv, validation/gpu_prediction_parity.csv and complete old GPU JSONL.
- Phase 11I: evaluation/phase11i/official_ablation_console.csv, live_parity_summary_console.csv, replication_stage_parity_console.csv, phase11i_summary_console.json, transcribed from supplied output. The import utility validates the original checkpoint and computes retrieval-only F1 from its document IDs.
- Phase 11J: validation/phase11j/validation_status.json, docker-validation-summary.txt, api-response.json, extracted from supplied Cloud Shell transcript.
- Upstream SciFact/VeriSci: https://github.com/allenai/scifact . MedCPT model cards: https://huggingface.co/ncbi/MedCPT-Query-Encoder . https://huggingface.co/ncbi/MedCPT-Article-Encoder . https://huggingface.co/ncbi/MedCPT-Cross-Encoder .
