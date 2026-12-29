# Agent Roundtable — Evaluation Protocol

## 1. Objective

This document defines a reproducible evaluation protocol for comparing role-based multi-agent discussions with simpler baseline configurations.

The evaluation is designed to measure answer quality, operational reliability, and execution cost.

No benchmark results are claimed in this document. Results must be collected through actual runs.

## 2. Experimental Conditions

Evaluate the following three configurations.

### A. Single-model baseline

One AI model receives the topic and produces the answer directly.

### B. Role-based roundtable

Three agents discuss the topic using distinct roles:

- Ideator
- Critic
- Fact-checker

A separate summarizer produces the final recommendation.

### C. No-role roundtable

The same number of agents and discussion rounds are used, but agents receive a neutral, identical role description.

The summarizer configuration must remain consistent with the role-based condition.

## 3. Benchmark Topics

Use the same 20 topics across all experimental conditions.

| ID | Topic |
|---|---|
| T01 | Should AI systems be used to grade student assignments? |
| T02 | Should remote work become the default for software companies? |
| T03 | What are the risks of using facial recognition in public spaces? |
| T04 | Should cities prioritize public transportation over private cars? |
| T05 | Is a four-day workweek practical for small businesses? |
| T06 | How should schools teach students to evaluate online information? |
| T07 | Should governments regulate generative AI training data? |
| T08 | What are the trade-offs of nuclear energy in climate policy? |
| T09 | Should open-source software be preferred for public infrastructure? |
| T10 | How can organizations reduce cybersecurity risks from employees? |
| T11 | Should companies use AI to screen job applicants? |
| T12 | What is the best approach to reducing food waste in cities? |
| T13 | Should digital identity systems be mandatory for public services? |
| T14 | How should hospitals evaluate AI-assisted diagnosis tools? |
| T15 | Should social media platforms limit recommendation algorithms for minors? |
| T16 | What policies can make housing more affordable in large cities? |
| T17 | Should governments subsidize electric vehicle adoption? |
| T18 | How can small businesses adopt AI without increasing operational risk? |
| T19 | Should universities require practical industry experience for graduation? |
| T20 | What are the benefits and risks of decentralized digital infrastructure? |

## 4. Experimental Controls

Keep the following settings consistent:

- Use the same underlying model/service whenever possible.
- Use the same benchmark topic wording.
- Keep the same model configuration and available context.
- Use the same evaluation criteria.
- Record any unavoidable differences between conditions.
- Do not selectively exclude weak outputs.

Record the model identity and date of each experiment.

## 5. Blind Evaluation

To reduce evaluator bias:

1. Collect outputs from all three conditions.
2. Assign anonymous identifiers to outputs.
3. Randomize their presentation order.
4. Have evaluators score outputs without knowing their condition.
5. Repeat the evaluation with the presentation order reversed.
6. Preserve both rounds of scores.

Use the same scoring rubric for all outputs.

## 6. Scoring Rubric

Score each dimension from 1 to 5.

| Score | Interpretation |
|---:|---|
| 1 | Very poor |
| 2 | Poor |
| 3 | Acceptable |
| 4 | Good |
| 5 | Excellent |

### Evaluation dimensions

**Correctness**

- Are factual claims accurate?
- Are unsupported claims avoided?
- Is uncertainty communicated appropriately?

**Risk coverage**

- Are important risks identified?
- Are relevant limitations and trade-offs considered?

**Reasoning**

- Is the argument logically consistent?
- Are assumptions made explicit?
- Are conclusions supported by the discussion?

**Practical usefulness**

- Are recommendations actionable?
- Are relevant constraints considered?

**Clarity**

- Is the output understandable and well organized?
- Are conclusions communicated clearly?

## 7. Operational Metrics

Record the following for each run:

| Metric | Description |
|---|---|
| Total execution time | Wall-clock time from start to completion |
| Model calls | Total number of submitted messages |
| Token usage | Input and output tokens, when reliably available |
| Estimated cost | Actual or estimated cost, when applicable |
| Failure rate | Failed or timed-out calls divided by attempted calls |
| Completion status | Whether the final report was generated |

Browser-based interfaces may not expose reliable token usage or pricing information. Mark unavailable values as `N/A`; do not invent estimates.

## 8. Browser-Specific Reliability Metrics

Record:

- Browser startup success rate
- Successful manual authentication rate
- Session expiration frequency
- Incomplete or truncated response frequency
- Selector failure frequency
- Website restriction or rate-limit events
- Total roundtable execution time
- Summary generation success rate
- Voting completion rate

Distinguish failures caused by the browser adapter from failures caused by the external service.

## 9. Run Record Template

Use one record per experimental run.

| Field | Value |
|---|---|
| Run ID | |
| Date | |
| Topic ID | |
| Condition | |
| Model/service | |
| Number of rounds | |
| Total execution time | |
| Number of model calls | |
| Input tokens | |
| Output tokens | |
| Estimated cost | |
| Failed calls | |
| Timed-out calls | |
| Summary fallback used | |
| Voting completed | |
| Browser startup successful | |
| Authentication successful | |
| Incomplete response observed | |
| Site restriction observed | |
| Notes | |

## 10. Blind Scoring Record

| Output ID | Correctness | Risk coverage | Reasoning | Practical usefulness | Clarity |
|---|---:|---:|---:|---:|---:|
| | | | | | |

Keep the mapping between anonymous output IDs and experimental conditions separate until scoring is complete.

## 11. Analysis

For each condition, report:

- Mean score for each evaluation dimension
- Overall mean score
- Execution time
- Failure rate
- Summary fallback frequency
- Browser reliability metrics, where applicable

Report variation across topics and evaluators when multiple observations are available.

Do not interpret a higher average score as proof of general superiority.

Discuss:

- Topics where role-based discussion helped
- Topics where role-based discussion did not help
- Repeated or redundant arguments
- Hallucinations and unsupported claims
- Added latency and execution cost
- Browser-specific failures and limitations

## 12. Reproducibility

Preserve:

- Original benchmark topics
- Raw outputs
- Anonymous output identifiers
- Scoring records
- Experiment settings
- Run dates
- Failure logs without credentials or private session data

Never include passwords, account information, browser profiles, or authentication tokens in evaluation artifacts.

## 13. Reporting

The final evaluation report should distinguish:

1. Observed measurements
2. Human evaluator judgments
3. Limitations
4. Unavailable metrics
5. Conclusions supported by the collected evidence

Do not publish fabricated benchmark results or claim that multi-agent discussion is inherently better than a single model.
