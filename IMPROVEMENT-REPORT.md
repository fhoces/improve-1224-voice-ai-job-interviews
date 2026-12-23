# Improvement report: Voice AI in Firms

| | |
|---|---|
| Study | Voice AI in Firms: A Natural Field Experiment on Automated Job Interviews |
| Authors | Brian Jabarian and Luca Henkel, 2026 |
| Version used | arXiv 2607.28222, version 2, September 2026, https://arxiv.org/abs/2607.28222v2 |
| Census score before | 3 of 7: code and data not published; the data are a recruiting firm's records under a data-use agreement |
| Census score after | 4 of 7, mark "our code": code now exists, and it cannot run without the firm's records |
| Date | 23 December 2026 |
| Done by | Claude Opus 5.6, under the census project's improvement protocol |
| Cost | 4.84 dollars at API list prices: 3.27 for the searches, the code and its checks and 1.57 for the second check and this repository |

## 1. Summary
The authors published the paper, without code, and the applications are private records of a recruiting firm. This repository adds code, written from the paper, from those records to the job offers, job starts and retention under human and AI interviewers. The new score means that the calculation is now written down and tested on made-up files; the 8.70 and 9.73 percent have not been recomputed from the records.

## 2. What the authors published
The paper, its arXiv source (text, tables and figures), and the analysis plan they registered before the experiment (AEA RCT Registry, trial 15385). The registry page says that no public data are available and lists no program files.

Searched for more on 22 and 23 December 2026: the registry, DataCite (which covers Harvard Dataverse, openICPSR, Zenodo and Dryad), Zenodo, GitHub, Hugging Face, arXiv, the authors' pages and a companion paper. No code or data was found. OSF was not searched on 23 December, because it refuses scripts. The list is in `improved/out/places.tsv`.

## 3. What was improved
- The sample and the outcomes (`improved/code/records.py`): applications from 7 March to 7 June 2025 that were invited to an interview; offer, start, and employment after 30, 60, 90 and 120 days.
- The results of Section 3 (`improved/code/run.py`, `improved/code/stats.py`): Figures 1 and A.3 with their tests, Tables B.4, B.5, B.6 and 1, and the reasons for leaving. Each number stands beside the printed one, with a verdict on the main output.
- Checks of the paper's own numbers (`improved/code/printed_checks.py`, `improved/code/printed_values.py`).

## 4. How it was checked
- 52 tests on made-up files, all passed (`improved/test/RESULT.txt`). Tables B.5, B.6 and 1, and most p-values of Table B.4, equal a second calculation with statsmodels or scipy, on a sample built a second way. Planted effects come back. No number from these files is reported.
- Thirty-five deliberate errors were put into the code. Thirty were caught at once. Three were not (in the degrees of freedom, the levels of the stars and the verdict), so tests were added that catch them. Two change no result.
- A second check by another agent the same day. It ran everything again with the same results, compared the 300 printed values of the four tables with the authors' table files (all equal), and computed the columns without controls a second way. It found five cases of records that the code cut, dropped or accepted without saying so, such as a label with a # in it or a job that ended with no reason on record. These are now read whole, counted or refused, with five new tests. No number of the paper is touched.
- One run at about the full size, on random rows with no result kept: 6 seconds and 1.1 GB of memory.
- Checks of the paper's numbers (`improved/out/checks_printed.txt`). The two figures of outcomes are vector drawings, so the number of applicants behind each bar can be read. Of 88 comparisons, 85 agree.
  - The numbers read off Figure 1 equal the six printed in the text, among them 3,904 and 1,179 offers.
  - From these numbers, the code gives every column without controls of Tables B.5 and B.6: estimate, standard error, average, R2 and stars, for all outcomes. The counts do not say who applied twice, so each application is its own cluster here, where the paper clusters by applicant. The errors still agree to the printed digits.
  - The three that differ are differences of rounding. The text gives a gap of 1.03 points, the difference of the rounded shares; the exact one is 1.04, as in Table B.5 and in the authors' version of December 2026. Two ratios of retention, 6.37 and 6.27 percent, are 6.38 and 6.28 before rounding the shares.
- These counts are results of the authors, so the recomputed columns repeat the authors' own results. The agreement shows that the code does what the paper did for these columns. It is not a reproduction from data, and it adds no level to the score.
- The printed numbers settle one choice the paper leaves open, the form of the test of two proportions. All five p-values printed on Figure A.3 come from the test without continuity correction. The three for walk-in applicants in Table B.4 come from the test with it. No conclusion of the paper depends on this.

## 5. What it does not do
- It does not recompute the 8.70 and 9.73 percent from the records.
- The columns with controls, Table 1, most of Table B.4 and the reasons for leaving were tested only on made-up files. Nothing printed allows more.
- It does not cover the interview transcripts, the recruiters' scores and weights, the choice of interviewer or the surveys (Sections 4 to 6 of the paper).
- It does not judge the design. The applicants are in the Philippines, for client firms in the United States and Europe.

## 6. Choices the paper does not state
- The engagement score of walk-in applicants. The firm calculates none, yet these applicants are in the regressions with controls. The code uses 0. Table B.4 implies an average slightly below 0, so the authors' file may hold other values.
- Why 1,293 of 53,660 applications are left out of the columns with controls. The code leaves out those with a missing control and counts them by control.
- Who accepted an offer. The figures imply 53 people who started a job without an accepted offer on record. The code follows the record.
- None of these touches the main output, a comparison of two shares.
- All 20 choices are in `improved/out/choices.tsv`. Six can be changed with a switch.

## 7. How to get the data
- The applications and employment records: held by PSG Global Solutions, given to the authors under a data-use agreement. The paper names no way to ask for them. The registry page has a button to request information that is not public. Not requested in this work.
- The repository holds no data. The paper's tables are not copied: `improved/code/printed_values.py` reads them from the arXiv source, https://arxiv.org/src/2607.28222v2.

## 8. How to run it
Python 3.11, numpy 1.26.4, pandas 2.2.3, scipy 1.13.1; PyMuPDF for the checks of printed numbers and statsmodels 0.14.6 for the tests. From the folder `improved/`:

    python3 code/printed_values.py arxiv_source
    python3 code/printed_checks.py arxiv_source out/checks_printed.txt
    OMP_NUM_THREADS=1 python3 test/run_tests.py
    python3 code/run.py applications.csv result until=2026-01-31 performance=performance.csv

The first two lines need the paper's source, unpacked in `arxiv_source/`. The third needs no input. The last needs the firm's records; the layout of the two files is in `improved/README.md`.

## 9. Files
- Nothing of the authors is here: they published no code or data. The paper is at the address above.
- `improved/code/`: the scripts. `improved/test/`: the tests and their result. `improved/out/`: the checks of the paper's numbers, the choices and the places searched. `improved/inputs/`: the addresses of the files that were read, and the numbers printed in the text.
