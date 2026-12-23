# Code for the employment results of "Voice AI in Firms: A Natural Field Experiment on Automated Job Interviews"

Jabarian and Henkel, arXiv 2607.28222, version 2 (September 2026), https://arxiv.org/abs/2607.28222v2.
The authors published the paper. The data are private records of a recruiting firm, and the code is not published. This folder holds code written from the paper.
**It has never run on the firm's data.** It ran only on made-up files that test it, and on numbers printed or drawn in the paper. What was improved and how it was checked: [IMPROVEMENT-REPORT.md](../IMPROVEMENT-REPORT.md).

Main output: 9.73 percent of applicants get a job offer when an AI voice agent interviews them, against 8.70 percent with a human interviewer, 12 percent more (Table B.5).

## What each file does

- `code/records.py`: reads the firm's records, keeps the applications of the experiment, builds the outcomes.
- `code/stats.py`: the test of two proportions, the t-test, and least squares with clustered errors.
- `code/run.py`: Section 3 of the paper: Figures 1 and A.3, Tables B.4, B.5, B.6 and 1, and the reasons for leaving.
- `code/printed_checks.py`: checks of the paper's numbers against each other. Needs no data. Result: `out/checks_printed.txt`.
- `test/`: the tests, on made-up files that are deleted at the end. Result: `test/RESULT.txt`.
- `code/printed_values.py`: reads the paper's four tables from its arXiv source, so that each result can stand beside the printed number. The tables are not copied here.
- `inputs/printed_text.csv`: numbers printed in the text and on Figure A.3, with PDF pages. `inputs/SOURCES.tsv`: what was read, and where.
- `out/choices.tsv`: every choice the paper leaves open. `out/places.tsv`: where materials were searched for.

## Run

Python 3.11 with numpy 1.26.4, pandas 2.2.3 and scipy 1.13.1. The checks of printed numbers also need PyMuPDF, and the tests statsmodels 0.14.6. From this folder:

    python3 code/printed_values.py arxiv_source
    python3 code/printed_checks.py arxiv_source out/checks_printed.txt
    OMP_NUM_THREADS=1 python3 test/run_tests.py
    python3 code/run.py applications.csv result until=2026-01-31 performance=performance.csv

- `arxiv_source` is the unpacked source of the paper, to download (`inputs/SOURCES.tsv`). The first line writes `inputs/printed_values.csv`. Without it `run.py` compares only the numbers of the text.
- `until` is the day the employment records were drawn. `performance` can be left out; Table 1 is then left out too.
- `run.py` writes `result/results.csv` (each number beside the printed one) and `result/run.txt` (the verdict on the main output, the switches, the applications left after each step, the records left out).

## The two input files

The firm's own layout is not known here. Rename its columns to these. Dates are written YYYY-MM-DD. An empty cell means not known, unless said otherwise.

`applications.csv`, one line per application:

| Column | Content |
|---|---|
| application_id, applicant_id, recruiter_id, site_id, posting_id | any labels |
| received | date of the application |
| mode | `walk-in` or `remote` |
| arm | group drawn at random: `human`, `ai` or `choice`; empty if the applicant was not invited |
| city | city of the application site |
| female | 1 or 0 |
| source | `referral`, `digital ad`, or any other label |
| engagement_score | the firm's score before the interview |
| repeat_applicant | 1 if the person applied more than once from six months before the experiment to its end, else 0 |
| offer, accepted | 1 or 0 |
| start_date | first day of the job; empty if the person never started |
| end_date | last day of the job; empty if still employed |
| separation | `voluntary` or `involuntary`; empty if still employed |

`performance.csv`, one line per worker, client and month: `application_id`, `client_id`, `month`, `tenure_month`, `handle_time` (minutes), `quality` and `satisfaction` (0 to 100, empty if not observed). The first four must be filled.

In both files, a first line that starts with # is taken as a comment. A reason in `separation` needs an `end_date`.

## Switches

`switch=value` after the output folder. The first value is the default. Reasons are in `out/choices.tsv`.

- `figure_test=plain` or `corrected`: continuity correction in the tests of the figures.
- `table_test=corrected` or `plain`: the same in Table B.4 and for the reasons for leaving.
- `month=reached` or `passed`: whether a worker whose last day is day 30 counts as employed after one month.
- `week=calendar` or `seven`: calendar weeks, or blocks of seven days from 7 March.
- `site=site` or `city`: the fixed effect of the place.
- `walkin_score=zero` or `flag`: engagement score of walk-in applicants who have none: 0, or 0 and an indicator.

## How to get the data

PSG Global Solutions gave its records to the authors under a data-use agreement with the University of Chicago. The paper names no way to ask for them. The page of the trial (https://www.socialscienceregistry.org/trials/15385) says that no public data are available, and has a button to request information that is not public.
