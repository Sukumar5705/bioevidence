# BioEvidence — Verification Examples

These examples are selected from actual development-set predictions.

Potential conflicts require contextual human review.

## Example 1

**Claim ID:** 51

**Category:** POTENTIAL_CONFLICT

**Experiment:** Phase_05

**Claim:** ALDH1 expression is associated with better breast cancer outcomes.

**Gold label:** CONTRADICT

**TF-IDF verdict:** CONTRADICT

**After verdict:** NOINFO

### Baseline evidence

- Document: 2140497
- Title: Independent Association of Lobular Involution and Mammographic Breast Density With Breast Cancer Risk
- Stance: CONTRADICT
- Sentence index: 6
> RESULTS After adjustment for MBD, having no or partial lobular involution was associated with a higher risk of breast cancer than having complete involution (none: HR of breast cancer incidence = 2.62, 95% CI = 1.39 to 4.94; partial: HR of breast cancer incidence = 1.61, 95% CI = 1.03 to 2.53; P(trend) = .002).

- Document: 2140497
- Title: Independent Association of Lobular Involution and Mammographic Breast Density With Breast Cancer Risk
- Stance: CONTRADICT
- Sentence index: 7
> Similarly, after adjustment for involution, having dense breasts was associated with higher risk of breast cancer than having nondense breasts (for DY: HR of breast cancer incidence = 1.67, 95% CI = 1.03 to 2.73; for P2: HR of breast cancer incidence = 1.96, 95% CI = 1.20 to 3.21; for P1: HR of breast cancer incidence = 1.23, 95% CI = 0.67 to 2.26; P(trend) = .02).

### After verification

- Document: 45638119
- Title: ALDH1 is a marker of normal and malignant human mammary stem cells and a predictor of poor clinical outcome.
- Stance: CONTRADICT
- Sentence index: 4
> In a series of 577 breast carcinomas, expression of ALDH1 detected by immunostaining correlated with poor prognosis.

- Document: 8963413
- Title: PD-L1 expression in human cancers and its association with clinical outcomes
- Stance: SUPPORT
- Sentence index: 2
> In contrast, PD-L1 expression correlates with better clinical outcomes in breast cancer and merkel cell carcinoma.

### Authority and conflict information

- Document 45638119: authority=0.5, temporal=0.5, study=unknown
- Document 43385013: authority=0.5, temporal=0.5, study=unknown
- Document 8963413: authority=0.5, temporal=0.5, study=unknown

Conflict detected: True

---

## Example 2

**Claim ID:** 54

**Category:** POTENTIAL_CONFLICT

**Experiment:** Phase_05

**Claim:** AMP-activated protein kinase (AMPK) activation increases inflammation-related fibrosis in the lungs.

**Gold label:** CONTRADICT

**TF-IDF verdict:** NOINFO

**After verdict:** NOINFO

### Baseline evidence

No accepted evidence.
### After verification

- Document: 3619931
- Title: Thyroid hormone inhibits lung fibrosis in mice by improving epithelial mitochondrial function
- Stance: SUPPORT
- Sentence index: 2
> We also found that Dio2-knockout mice exhibited enhanced bleomycin-induced lung fibrosis.

- Document: 3619931
- Title: Thyroid hormone inhibits lung fibrosis in mice by improving epithelial mitochondrial function
- Stance: SUPPORT
- Sentence index: 6
> TH did not blunt fibrosis in Ppargc1a- or Pink1-knockout mice, suggesting dependence on these pathways.

- Document: 49556906
- Title: Metformin reverses established lung fibrosis in a bleomycin model
- Stance: CONTRADICT
- Sentence index: 5
> Pharmacological activation of AMPK in myofibroblasts from lungs of humans with IPF display lower fibrotic activity, along with enhanced mitochondrial biogenesis and normalization of sensitivity to apoptosis.

- Document: 49556906
- Title: Metformin reverses established lung fibrosis in a bleomycin model
- Stance: CONTRADICT
- Sentence index: 6
> In a bleomycin model of lung fibrosis in mice, metformin therapeutically accelerates the resolution of well-established fibrosis in an AMPK-dependent manner.

- Document: 49556906
- Title: Metformin reverses established lung fibrosis in a bleomycin model
- Stance: CONTRADICT
- Sentence index: 7
> These studies implicate deficient AMPK activation in non-resolving, pathologic fibrotic processes, and support a role for metformin (or other AMPK activators) to reverse established fibrosis by facilitating deactivation and apoptosis of myofibroblasts.

### Authority and conflict information

- Document 49556906: authority=0.5, temporal=0.5, study=unknown
- Document 3973445: authority=0.5, temporal=0.5, study=unknown
- Document 3619931: authority=0.5, temporal=0.5, study=unknown

Conflict detected: True

---

## Example 3

**Claim ID:** 53

**Category:** CORRECTED_SUPPORT

**Experiment:** Phase_06_combined

**Claim:** ALDH1 expression is associated with poorer prognosis in breast cancer.

**Gold label:** SUPPORT

**TF-IDF verdict:** NOINFO

**After verdict:** SUPPORT

### Baseline evidence

No accepted evidence.
### After verification

- Document: 45638119
- Title: ALDH1 is a marker of normal and malignant human mammary stem cells and a predictor of poor clinical outcome.
- Stance: SUPPORT
- Sentence index: 4
> In a series of 577 breast carcinomas, expression of ALDH1 detected by immunostaining correlated with poor prognosis.

### Authority and conflict information

- Document 45638119: authority=0.5, temporal=0.5666666666666667, study=unknown
- Document 43385013: authority=1.0, temporal=0.7333333333333333, study=review
- Document 24349992: authority=0.5, temporal=0.5, study=unknown

Conflict detected: False

---

## Example 4

**Claim ID:** 113

**Category:** CORRECTED_SUPPORT

**Experiment:** Phase_06_combined

**Claim:** Angiotensin converting enzyme inhibitors are associated with increased risk for functional renal insufficiency.

**Gold label:** SUPPORT

**TF-IDF verdict:** NOINFO

**After verdict:** SUPPORT

### Baseline evidence

- Document: 1759213
- Title: The effect of combination treatment with aliskiren and blockers of the renin-angiotensin system on hyperkalaemia and acute kidney injury: systematic review and meta-analysis
- Stance: SUPPORT
- Sentence index: 6
> Combination therapy with aliskiren and angiotensin converting enzyme inhibitors or angiotensin receptor blockers significantly increased the risk of hyperkalaemia compared with monotherapy using angiotensin converting enzymes or angiotensin receptor blockers (relative risk 1.58, 95% confidence interval 1.24 to 2.02) or aliskiren alone (1.67, 1.01 to 2.79).

- Document: 26199970
- Title: Blockade of the angiotensin system improves mental health domain of quality of life: A meta-analysis of randomized clinical trials
- Stance: CONTRADICT
- Sentence index: 9
> When compared with placebo or other antihypertensive medications, AT1R blockers and angiotensin converting enzyme inhibitors were associated with improved overall quality of life (standard mean difference = 0.11, 95% confidence interval = [0.08, 0.14], p < 0.0001), positive wellbeing (standard mean difference = 0.11, 95% confidence interval = [0.05, 0.17], p < 0.0001), mental (standard mean difference = 0.15, 95% confidence interval = [0.06, 0.25], p < 0.0001), and anxiety (standard mean difference = 0.08, 95% confidence interval = [0.01, 0.16], p < 0.0001) domains of QoL. No significant difference was found for the depression domain (standard mean difference = 0.05, 95% confidence interval = [0.02, 0.12], p = 0.15).

### After verification

- Document: 6157837
- Title: Renal considerations in angiotensin converting enzyme inhibitor therapy: a statement for healthcare professionals from the Council on the Kidney in Cardiovascular Disease and the Council for High Blood Pressure Research of the American Heart Association.
- Stance: SUPPORT
- Sentence index: 2
> Although ACE inhibitor therapy usually improves renal blood flow (RBF) and sodium excretion rates in CHF and reduces the rate of progressive renal injury in chronic renal disease, its use can also be associated with a syndrome of “functional renal insufficiency” and/or hyperkalemia.

- Document: 6157837
- Title: Renal considerations in angiotensin converting enzyme inhibitor therapy: a statement for healthcare professionals from the Council on the Kidney in Cardiovascular Disease and the Council for High Blood Pressure Research of the American Heart Association.
- Stance: SUPPORT
- Sentence index: 7
> Understanding the pathophysiological mechanisms and the common risk factors for ACE inhibitor–induced functional ARF is critical, because preventive strategies for ARF exist, and if effectively used, they may permit use of these compounds in a less restricted fashion.  

- Document: 1759213
- Title: The effect of combination treatment with aliskiren and blockers of the renin-angiotensin system on hyperkalaemia and acute kidney injury: systematic review and meta-analysis
- Stance: SUPPORT
- Sentence index: 6
> Combination therapy with aliskiren and angiotensin converting enzyme inhibitors or angiotensin receptor blockers significantly increased the risk of hyperkalaemia compared with monotherapy using angiotensin converting enzymes or angiotensin receptor blockers (relative risk 1.58, 95% confidence interval 1.24 to 2.02) or aliskiren alone (1.67, 1.01 to 2.79).

### Authority and conflict information

- Document 6157837: authority=0.5, temporal=0.5, study=unknown
- Document 25816994: authority=0.95, temporal=0.5, study=rct
- Document 1759213: authority=1.0, temporal=0.5, study=review

Conflict detected: False

---

## Example 5

**Claim ID:** 185

**Category:** CORRECTED_CONTRADICT

**Experiment:** Phase_06_combined

**Claim:** Breast cancer development is determined exclusively by genetic factors.

**Gold label:** CONTRADICT

**TF-IDF verdict:** NOINFO

**After verdict:** CONTRADICT

### Baseline evidence

No accepted evidence.
### After verification

- Document: 23557241
- Title: Intrauterine factors and risk of breast cancer: a systematic review and meta-analysis of current evidence.
- Stance: CONTRADICT
- Sentence index: 6
> Increased risk of breast cancer was noted with increased birthweight (relative risk [RR] 1.15 [95% CI 1.09-1.21]), birth length (1.28 [1.11-1.48]), higher maternal age (1.13 [1.02-1.25]), and paternal age (1.12 [1.05-1.19]).

### Authority and conflict information

- Document 23557241: authority=1.0, temporal=0.5666666666666667, study=review
- Document 2015126: authority=0.5, temporal=0.6, study=unknown
- Document 27123743: authority=0.5, temporal=0.5333333333333333, study=unknown

Conflict detected: False

---

## Example 6

**Claim ID:** 452

**Category:** CORRECTED_CONTRADICT

**Experiment:** Phase_06_combined

**Claim:** Gene expression does not vary appreciably across genetically identical cells.

**Gold label:** CONTRADICT

**TF-IDF verdict:** NOINFO

**After verdict:** CONTRADICT

### Baseline evidence

No accepted evidence.
### After verification

- Document: 16237005
- Title: Single-RNA counting reveals alternative modes of gene expression in yeast
- Stance: CONTRADICT
- Sentence index: 3
> We found that expression levels for particular genes are higher than initially reported and can vary substantially among cells.

### Authority and conflict information

- Document 12804937: authority=0.5, temporal=0.6, study=unknown
- Document 4378885: authority=0.5, temporal=0.6666666666666666, study=unknown
- Document 464511: authority=0.5, temporal=0.7666666666666667, study=unknown
- Document 16237005: authority=0.5, temporal=0.6, study=unknown

Conflict detected: False

---

## Example 7

**Claim ID:** 36

**Category:** CORRECTED_NOINFO

**Experiment:** Phase_06_combined

**Claim:** A deficiency of vitamin B12 increases blood levels of homocysteine.

**Gold label:** NOINFO

**TF-IDF verdict:** CONTRADICT

**After verdict:** NOINFO

### Baseline evidence

- Document: 33409100
- Title: Effect of homocysteine lowering on mortality and vascular disease in advanced chronic kidney disease and end-stage renal disease: a randomized controlled trial.
- Stance: CONTRADICT
- Sentence index: 8
> RESULTS Mean baseline homocysteine level was 24.0 micromol/L in the vitamin group and 24.2 micromol/L in the placebo group.

### After verification

No accepted evidence.
### Authority and conflict information

- Document 3215494: authority=0.5, temporal=0.26666666666666666, study=unknown
- Document 21636085: authority=0.95, temporal=0.4, study=rct
- Document 37424881: authority=1.0, temporal=0.8333333333333334, study=review

Conflict detected: False

---

## Example 8

**Claim ID:** 261

**Category:** EVIDENCE_IMPROVEMENT

**Experiment:** Phase_06_combined

**Claim:** Chronic aerobic exercise alters endothelial function, improving vasodilating mechanisms mediated by NO.

**Gold label:** SUPPORT

**TF-IDF verdict:** SUPPORT

**After verdict:** SUPPORT

### Baseline evidence

- Document: 32322418
- Title: Moderate regular exercise increases basal production of nitric oxide in elderly women.
- Stance: SUPPORT
- Sentence index: 11
> The present study suggests that even a mild regular aerobic-endurance exercise increases NO production in previously sedentary older humans, which may have beneficial effects (i.e., antihypertensive and antiatherosclerotic effects by endogenous NO) on the cardiovascular system.

- Document: 46743299
- Title: Chronic Exercise Increases Both Inducible and Endothelial Nitric Oxide Synthase Gene Expression in Endothelial Cells of Rat Aorta
- Stance: SUPPORT
- Sentence index: 7
> We found that (1) expression of iNOS and eNOS mRNA in endothelial cells was increased by chronic exercise and (2) chronic exercise blunted phenylephrine-induced vascular responses, probably by increasing NO release via iNOS.

- Document: 46743299
- Title: Chronic Exercise Increases Both Inducible and Endothelial Nitric Oxide Synthase Gene Expression in Endothelial Cells of Rat Aorta
- Stance: SUPPORT
- Sentence index: 9
> These alterations may be partially responsible for the change in vascular response after exercise.

### After verification

- Document: 1122279
- Title: Endothelium-mediated relaxation of porcine collateral-dependent arterioles is improved by exercise training.
- Stance: SUPPORT
- Sentence index: 10
> CONCLUSIONS These data indicate that exercise training enhances bradykinin-mediated relaxation of collateral-dependent LCx arterioles isolated after chronic coronary occlusion, most likely because of effects on ecNOS mRNA expression and increased production of NO.

### Authority and conflict information

- Document 1122279: authority=0.5, temporal=0.36666666666666664, study=unknown
- Document 25822299: authority=0.5, temporal=0.5, study=unknown
- Document 35271381: authority=0.5, temporal=0.26666666666666666, study=unknown

Conflict detected: False

---

## Example 9

**Claim ID:** 501

**Category:** EVIDENCE_IMPROVEMENT

**Experiment:** Phase_06_combined

**Claim:** Headaches are not correlated with cognitive impairment.

**Gold label:** SUPPORT

**TF-IDF verdict:** NOINFO

**After verdict:** NOINFO

### Baseline evidence

No accepted evidence.
### After verification

- Document: 17930286
- Title: Headache, migraine, and structural brain lesions and function: population based Epidemiology of Vascular Ageing-MRI study
- Stance: SUPPORT
- Sentence index: 12
> Evidence was lacking for cognitive impairment for any headache type with or without brain lesions.   


- Document: 24865781
- Title: A comparison of pharmacological (amitriptyline HCL) and nonpharmacological (cognitive-behavioral) therapies for chronic tension headaches.
- Stance: CONTRADICT
- Sentence index: 1
> Cognitive-behavioral therapy and amitriptyline each yielded clinically significant improvements in headache activity, both when improvement was assessed with patient daily recordings (56% and 27% reduction in headache index, respectively), and when improvement was assessed with neurologist ratings of clinical improvement (94% and 69% of patients rated at least moderately improved, respectively).

### Authority and conflict information

- Document 17930286: authority=0.5, temporal=0.7, study=unknown
- Document 24865781: authority=0.95, temporal=0.03333333333333333, study=rct
- Document 27024392: authority=0.5, temporal=0.5, study=unknown

Conflict detected: True

---

## Example 10

**Claim ID:** 72

**Category:** REGRESSION

**Experiment:** Phase_06_combined

**Claim:** Activator-inhibitor pairs are provided dorsally by Admpchordin.

**Gold label:** NOINFO

**TF-IDF verdict:** NOINFO

**After verdict:** CONTRADICT

### Baseline evidence

No accepted evidence.
### After verification

- Document: 6076903
- Title: Regulation of ADMP and BMP2/4/7 at Opposite Embryonic Poles Generates a Self-Regulating Morphogenetic Field
- Stance: CONTRADICT
- Sentence index: 3
> ADMP transcription in the Spemann organizer is activated at low BMP levels.

- Document: 6076903
- Title: Regulation of ADMP and BMP2/4/7 at Opposite Embryonic Poles Generates a Self-Regulating Morphogenetic Field
- Stance: CONTRADICT
- Sentence index: 6
> It is unable to signal dorsally because of inhibition by Chordin.

### Authority and conflict information

- Document 6076903: authority=0.5, temporal=0.5, study=unknown
- Document 1031534: authority=0.5, temporal=0.5, study=unknown
- Document 39291138: authority=0.5, temporal=0.5, study=unknown

Conflict detected: False

---
