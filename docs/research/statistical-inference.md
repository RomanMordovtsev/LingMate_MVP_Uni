# Research notes: Methods of Statistical Inference (LAMS, UPV/EHU, 2026–27, 2nd semester)

Course by Vicente Núñez-Antón (Quantitative Methods, UPV/EHU), 3 ECTS. Distilled from the programme, the student teaching guide, the course book (chapters: why statistics in language acquisition; describing variables; relations and contingency tables; multiple regression, ANOVA, MANOVA, repeated measures; estimation, hypothesis tests, nonparametrics; software) and the SPSS / MINITAB command sheets. Key texts: Larson-Hall (2010), Baayen (2008), Mackey & Gass (2005), Moore (1991), Conover (1980). Statistical tables (tablas002) are scanned tables only; datasets (.sav/.mtw) and homeworks hw1–hw5 are not distilled.
Full annotated list: Roman's Notion → "Чтения" (Курс = Statistical Inference).

## Principles for LingMate

### 1. Robust description first
- The course: median, IQR and trimmed means resist outliers, mean and SD do not; boxplot outliers beyond 1.5 × IQR (extreme beyond 3 × IQR); log or square-root transforms for right-skewed data; never read Pearson r without the scatterplot.
- **Design rule:** skewed measures in reports (latency, session length, response time, words per turn) are shown as median and IQR, with outliers marked, not as means. Correlations (minutes studied vs accuracy) are never presented as causes.

### 2. Simpson's paradox and regression to the mean
- Worked examples (Moore 1991, admissions by department): a pooled rate can reverse once a third variable is controlled. Galton's regression to the mean: extreme scores tend to be followed by less extreme ones.
- **Design rule:** eval and weekly reports always show per-category / per-task-type rates next to the pooled rate and flag disagreements (an "improvement" may only be a different exercise mix, research-methods §9). An unusually bad week followed by a better one is not credited to a new feature (research-methods §7).

### 3. Paired data need paired tests
- The course stresses that the two-independent-proportions formula is invalid for dependent samples; paired means use the paired t-test or Wilcoxon signed-rank, independent groups Mann–Whitney, one median the sign test.
- **Design rule:** two models run on the same eval cases are paired. Compare them per case: count b (A right, B wrong) and c (A wrong, B right) and test b vs b + c with an exact binomial test (McNemar; beyond the course but its logic). Report b, c and the CI of the difference, never two separate accuracies alone. Before/after on the same items for one learner: sign test or Wilcoxon.

### 4. Intervals, not bare percentages
- 95% CIs for a mean, two means, a proportion and two proportions; the normal approximation for a proportion is trusted only when n·p̂ is large enough (the course uses ≥ 18), otherwise an exact interval (García-Pérez 2005).
- **Design rule:** every precision / recall / false-positive rate in `eval/reports` gets a 95% Wilson or Clopper–Pearson interval and shows its denominator (for precision: predicted positives, often small). With few cases the report says "underpowered" instead of ranking models.

### 5. Hypotheses before data; effect size next to p
- Hypotheses, one- or two-sided direction and α are fixed before looking at the data; Bonferroni / Tukey for many comparisons; Cohen's d (0.2 / 0.5 / 0.8) and r (0.1 / 0.3 / 0.5) answer "how much", not only "whether".
- **Design rule:** a model or prompt switch is decided by a pre-written rule (metric, direction, minimum meaningful difference) logged before the run; many categories → Bonferroni. Non-significant means "inconclusive", not "equal" (the slides' "statistically equal" wording is avoided), unless the CI lies within the pre-set margin.

### 6. Small counts and contingency tables
- Pearson χ² of independence needs expected counts ≥ 5 per cell; df = (R − 1)(C − 1).
- **Design rule:** category × week tables of one learner's errors are usually too sparse for χ²; describe counts with intervals and trends instead (research-methods §13).

## Course caution
Assessment is 80% homework (five sets) and 20% participation; EHU rules forbid AI in assessed work unless allowed. The agent uses these notes only for LingMate's eval and reports and never solves the homeworks or works with their datasets.
