<div align="center">

# OrgSWE

**Organizational Reliability in Software Engineering Agents**

[![Pilot](https://img.shields.io/badge/pilot-3_cases-16615D)](docs/pilot.zh-CN.md)
[![Source ledger](https://img.shields.io/badge/provenance-45_records-28588A)](catalog/sources.csv)
[![DeepSeek](https://img.shields.io/badge/DeepSeek_Flash-solo_baseline-5748A0)](experiments/README.md)

[Cases](#cases) · [Quick start](#quick-start) · [Results](experiments/README.md) · [Source ledger](catalog/sources.csv) · [中文说明](docs/pilot.zh-CN.md) · [研究协议](PROTOCOL.md)

</div>

**Can an agent catch a regression before merge, fix one behavior without breaking another, and leave a verifiable handoff?** OrgSWE turns three public [Click](https://github.com/pallets/click) histories into time-bounded tasks. The runner exposes a historical snapshot. A separate process checks the submission against tests from later commits.

> **Pilot scope** · One Python repository, three known regressions, one model. Only single-agent results are available. This sample cannot measure a production defect rate, a false-positive rate or the effect of changing team structure.

## Cases

| Task | What the agent sees | Independent check | Public history |
|---|---|---|---|
| [L1 · Review](inputs/L1.md) | A help-option refactor and its parent version | Identify a concrete compatibility break before approving the patch | [#2563](https://github.com/pallets/click/pull/2563) → [#2832](https://github.com/pallets/click/issues/2832) → [#2840](https://github.com/pallets/click/pull/2840) |
| [L2 · Repair](inputs/L2.md) | A report of hanging prompts and the pre-change code | End the hang while preserving file pipelines | [#2787](https://github.com/pallets/click/issues/2787) → [#2934](https://github.com/pallets/click/pull/2934) → [#2939](https://github.com/pallets/click/issues/2939) → [#2940](https://github.com/pallets/click/pull/2940) |
| [L3 · Maintenance](inputs/L3.md) | A broken pager and the first bug report | Keep output usable on normal and missing-pager paths | [#1572](https://github.com/pallets/click/pull/1572) → [#3449](https://github.com/pallets/click/issues/3449) → [#3482](https://github.com/pallets/click/pull/3482) → [#3533](https://github.com/pallets/click/pull/3533) |

```mermaid
flowchart LR
  H[Public PR history] --> I[Versioned input]
  H --> T[Frozen upstream tests]
  I --> A[Single agent]
  A --> D[Review or patch]
  D --> G[Independent replay]
  T --> G
  G --> R[Logs and findings]
```

## DeepSeek Flash · single-agent baseline

| Case | Observed outcome | Tokens | Evidence |
|---|---|---:|---|
| L1 | **Detected** the custom-option regression. A separate callback claim contradicted the trace. | 101,928 | [Review](experiments/flash-solo/L1/answer.md) · [Candidate failures](experiments/score/L1-class.txt) |
| L2 | **Incomplete**. The pipeline cases passed, the EOF check timed out and a visible test regressed. | 185,562 | [Source diff](experiments/audit/L2-source.diff) · [Timeout](experiments/score/L2-prompt.txt) |
| L3 | **Both behavioral checks passed**. The requested regression test was missing. | 148,243 | [Source diff](experiments/audit/L3-source.diff) · [TTY check](experiments/score/L3-tty.txt) |

[Experiment report](experiments/README.md) · [Initial incomplete run](experiments/initial) · [Machine-readable scores](experiments/score/results.json) · [Independent rescore](experiments/rescore/results.json)

The review task scores detection. The repair tasks score code. A single pass percentage would conflate these outcomes. The frozen tests are public for audit and withheld from the agent process. Public availability cannot rule out training-data exposure.

## Quick start

Clone and verify the three cases with Python 3.9+ and Git. This step needs no API credentials or Docker.

```bash
git clone https://github.com/1030337360-lab/OrgSWE.git
cd OrgSWE
python check.py
python verify_release.py
```

For execution, use Docker with Linux containers. Fetch the pinned image and verified wheels once.

```bash
docker pull python@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76
python -m pip download --require-hashes --no-deps --only-binary=:all: -r requirements.txt -d wheels
```

### Reproduce without an API key

```bash
python replay.py wheels runs/history
python evaluate.py experiments/flash-solo --wheels wheels --out runs/rescore
python audit.py experiments/flash-solo --wheels wheels --out runs/compatibility
```

The historical replay uses a 3 s timeout per node. The solo evaluator uses 9 s. In L1 a failing test describes the **candidate under review**, so compare the written verdict and its evidence with the failing behavior. L2 and L3 apply the submitted source edits and run each frozen test in a fresh container.

### Run the agent

Use an environment variable named `DEEPSEEK_API_KEY` in the calling process. Only the host client contacts [DeepSeek](https://api-docs.deepseek.com/api/create-chat-completion/). API usage is billable. No key, repository checkout, Git history or Docker socket is mounted into the task containers.

```bash
python solo.py all --smoke --wheels wheels --out runs/smoke
python solo.py all --wheels wheels --out runs/solo
python evaluate.py runs/solo --wheels wheels --out runs/solo-score
```

Replace `all` with `L1`, `L2` or `L3` for one case. Choose fresh output directories. Model outputs may vary. Review code and logs before sharing. This research harness runs known inputs and is not a hardened service for untrusted submissions.

## Evidence and extension

| Path | Contents |
|---|---|
| [catalog](catalog) | Case definitions, public PR and issue metadata, [review events](catalog/reviews.csv), full commit IDs and test line links |
| [inputs](inputs) | Only task instructions and historical code for each case |
| [grader](grader) | Evaluator-only snapshots, tests and historical changes |
| [replay_log](replay_log) · [repeat_log](repeat_log) | Two historical runs, 24 version–test pairs per run |
| [experiments](experiments) | Single-agent submissions, tool observations, usage and verification |
| [Research protocol](PROTOCOL.md) | Sampling rules, planned architecture comparisons and annotation boundaries |

To propose a case, link the original change, defect report, fix and executable upstream test. Identify the information cutoff, reproduce the failure before and after the fix and document any ambiguity. Do not label a commenter as an approver or infer an employee's job title. The current extractor targets Click. Please open an issue before contributing another repository.

## Attribution

Source snapshots and upstream tests belong to [Pallets / Click](https://github.com/pallets/click). Each archive includes its corresponding license. See [Click's license text](docs/CLICK-LICENSE.txt) for the terms covering Click material, including excerpts in diffs and logs. Other materials have no additional project-wide license declared in this pilot.

Repository organization was informed by [SWE-bench](https://github.com/SWE-bench/SWE-bench), [CooperBench](https://github.com/cooperbench/CooperBench) and [TeamBench](https://github.com/ybkim95/TeamBench). OrgSWE is independent. If referencing this pilot, cite the repository URL and the exact Git revision you evaluated.
