# AI-Powered API Test Automation Workflow (High-Level)

This diagram is designed for leadership and cross-team reviews. It highlights:
- End-to-end flow from requirements to final knowledge updates
- Human approval gates that control risk
- Clear outputs per stage
- Ownership boundaries between AI agents and humans

## 1) Executive Workflow Diagram

```mermaid
flowchart TD
    A["Inputs<br/>- BE requirement<br/>- BE API doc (Confluence/text)<br/>- FE requirement (Jira/Confluence)"]

    S1["Stage 1: Analyze Agent<br/>Skill: review-be-api-doc<br/>Output: docs-review.md<br/>- Coverage table<br/>- Gaps/Risks<br/>- BE questions<br/>- Test focus<br/>- Decision recommendation"]
    G1{"Human Gate 1<br/>Resolve BE gaps<br/>Decision: PROCEED or HOLD"}

    S2["Stage 2: Test Design Agent<br/>Skill: plan-test-checklist<br/>Output: test-checklist.md<br/>- Named test functions<br/>- Fixtures/helpers/prereqs<br/>- Needed new artifacts<br/>- Assumptions"]
    G2{"Human Gate 2<br/>Review checklist<br/>Explicit approval to generate code"}

    S3["Stage 3: Script Generator Agent<br/>Skills:<br/>- generate-new-api-tests<br/>- update-existing-api-tests<br/>- self-review-api-work<br/>Output: test code + metadata<br/>(pytest marker, models/routes/schemas/tests/conftest/yaml/index)"]
    G3{"Human Gate 3<br/>Review generated code<br/>Confirm run-tests"}

    S4["Stage 4: Test Runner Agent<br/>Skill: run-allure-analyze-triage (P1-P2)<br/>Actions:<br/>- pytest -m AUT_xxxx<br/>- allure generate<br/>Output: allure-results + allure-report"}

    S5["Stage 5: Result Analyzer Agent<br/>Skills:<br/>- run-allure-analyze-triage (P3-P4)<br/>- verify-bug<br/>Outputs:<br/>- triage-report.md<br/>- verify-report.md<br/>- Jira bugs (Class A)"]
    G4{"Human Gate 4<br/>Confirm failure classification"}
    G5{"Human Gate 5<br/>Notify BE + confirm fixes<br/>Approve re-run and closure"}

    S6["Stage 6: Report Agent<br/>Skill: post-story-knowledge-update<br/>Outputs:<br/>- knowledge-report.md<br/>- optional framework updates<br/>(rules/skills/agents/api docs)"]
    G6{"Human Gate 6<br/>Review knowledge report<br/>Approve framework updates"}

    O["Final Outputs<br/>- Allure report<br/>- Test code committed<br/>- Bugs filed and tracked<br/>- Story artifacts archived"]

    A --> S1 --> G1
    G1 -- "HOLD" --> X["Stop pipeline"]
    G1 -- "PROCEED" --> S2 --> G2
    G2 -- "Not approved" --> S2
    G2 -- "Approved" --> S3 --> G3
    G3 -- "Revise code" --> S3
    G3 -- "Approved" --> S4 --> S5 --> G4
    G4 -- "Reclassify" --> S5
    G4 -- "Confirmed" --> G5
    G5 -- "Await BE fix / re-run" --> S5
    G5 -- "Verified" --> S6 --> G6
    G6 -- "Needs revision" --> S6
    G6 -- "Approved" --> O
```

## 2) Governance View (Who decides what)

- **AI agents** perform analysis, planning, generation, execution, triage, and reporting.
- **Humans** approve at each quality/risk gate before moving forward.
- **HOLD at Gate 1** prevents downstream waste when BE/FE contracts are unclear.
- **Gate 2 and Gate 3** prevent low-quality test generation and unsafe execution.
- **Gate 4 and Gate 5** ensure bug ownership is correct and verification is disciplined.
- **Gate 6** protects framework governance from uncontrolled changes.

## 3) Stage Exit Criteria (for high-level review)

- **Stage 1 exit**: Coverage map exists and decision recommendation is explicit.
- **Stage 2 exit**: Checklist is implementation-ready (functions, fixtures, assumptions).
- **Stage 3 exit**: Generated code passes self-review checklist.
- **Stage 4 exit**: Allure artifacts are generated and reproducible.
- **Stage 5 exit**: Every failure has a class (A/B/C) and a follow-up action.
- **Stage 6 exit**: Story summary and framework update plan are approved.

## 4) Suggested KPIs to track over time

- Gate pass-through rate by stage
- % failures correctly classified on first triage
- Mean re-run count before verification pass
- Test generation rework rate after Gate 3 review
- Defect leakage (post-release issues not covered by generated tests)

