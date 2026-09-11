# Data Provenance

## Published source

Koh, D.-H., Duong, M., Kipshidze, N., Pitzer, V. E., & Kim, J.-H.

**Time series data on typhoid fever incidence during outbreaks from 2000 to 2022.**

Scientific Data 12, 94 (2025).

Article DOI:

`10.1038/s41597-024-04289-7`

Public data DOI:

`10.17605/OSF.IO/N9CKE`

## Dataset description

The article reports 39 typhoid outbreaks from 35 peer-reviewed studies with daily, weekly, or monthly time-series data.

The authors describe inclusion of outbreaks where *S. Typhi* was identified through blood or bone-marrow culture in at least a subset of reported cases.

The dataset includes outbreak summary, time-series and age-distribution information.

## Retrieval

`src/01_extract_osf.py` queries the public OSF API for:

`Typhoid_Outbreak_Time_Series_2000_2022.xlsx`

It records:

- retrieval timestamp in UTC;
- OSF API node;
- actual download URL;
- SHA-256 checksum;
- downloaded byte size;
- workbook sheet names;
- detected row/column counts.

## Data extraction note

The Scientific Data article explains that some epidemic-curve values were extracted from figures using WebPlotDigitizer.

The authors report technical validation of a subset against original data supplied by study authors.

## No synthetic source rows

The project does not fabricate outbreak records or case counts.

Derived metrics such as moving baselines, thresholds and alert flags are calculated from source curve counts and are clearly marked as analytical derivatives.
