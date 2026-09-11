# Methodology

## 1. Workbook discovery

The extractor uses the OSF API to locate the published workbook by exact filename.

It follows OSF folders and pagination when necessary.

## 2. Sheet detection

The analytics script does not assume fixed worksheet ordering.

It searches workbook sheets for a header row containing expected markers.

The time-series sheet is identified by fields including:

- Study ID
- Start date
- End date
- No. of Patients

The outbreak-summary sheet is identified by fields including:

- Study ID
- Outbreak start year
- Location / Country

## 3. Source preservation

Original field values are retained in normalized raw exports where possible.

The analytical time series requires:

- a valid Study ID;
- a parseable start date;
- a numeric `No. of Patients` value.

Rows failing these conditions are documented in the data-quality output rather than silently filled.

## 4. Chronological ordering

Rows are sorted within Study ID by:

1. Start date
2. End date
3. original workbook row order

No future observations are used in a row's baseline.

## 5. Retrospective screening baseline

For an observation at time `t`, the baseline uses the four immediately preceding valid curve counts.

The current value is excluded.

```text
baseline_mean(t) =
mean(cases[t-4], ..., cases[t-1])
```

The screening threshold is:

```text
threshold(t) =
baseline_mean(t)
+ 3 × sqrt(max(baseline_mean(t), 1))
```

The row is flagged when:

```text
cases(t) > threshold(t)
```

The square-root term provides a simple count-scale allowance around the recent mean.

This rule is intentionally transparent and is not claimed to be a validated typhoid-specific control chart.

## 6. Outbreak-level summaries

For each Study ID:

- number of retained periods;
- cumulative curve cases;
- peak count and date;
- days from first period to peak;
- first alert date;
- days from first period to first alert;
- alert count;
- observed time-span;
- median interval between period start dates.

## 7. Limitations of detection evaluation

All source series correspond to known outbreaks.

The repository therefore cannot estimate prospective performance against normal/non-outbreak surveillance periods.

It does not report accuracy, sensitivity, specificity, false-positive rate or ROC-AUC.
