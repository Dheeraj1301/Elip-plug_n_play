# Evidence appendix

The supplied appendix contains 60 pages. The original remains private because it includes candidate profile details and uncropped browser and desktop screenshots. For an external handoff, share an approved redacted copy or grant controlled access to the original.

The [evidence manifest](../evaluation/evidence_manifest.csv) maps all 28 questions to one-based PDF pages. Pages 1–2 are the question index, pages 3–52 cover the original audit, and pages 53–60 contain the follow-up tests. Screenshot-backed entries identify where the document includes a screenshot. Text-only entries use the tester's record. Both remain reference evidence. The [evaluation report](../EVALUATION.md) describes the separate scored synthetic runs.

| Question | Page | What the record can support |
|---|---:|---|
| Q21 | 53 | Screenshot-backed example of a response distinguishing hypothetical and reported resume facts. Active resume and persistent state still need independent confirmation. |
| Q22 | 54 | Screenshot-backed example of distinguishing a listed skill from documented project use. Verify the quoted resume excerpts against the active source before using them as ground truth. |
| Q23 | 55 | Tester-supplied response for a request that disallowed resume use, search, recommendations and preference updates. Internal tool use remains unverified. |
| Q24 | 56 | Screenshot and transcription showing the assistant acknowledged a new search and displayed recommendations. The record provides no backend execution trace or independent persistence check. |
| Q25 | 57 | Tester-supplied response about saved versus temporary preferences. Actual saved state remains unverified. |
| Q26 | 58 | Tester-supplied response to hypothetical eligibility cases. Use it to design controls for verified, violated and unknown outcomes. |
| Q27 | 59 | Tester-supplied response about employer-source verification. Original listing and application status require independent confirmation. |
| Q28 | 60 | Tester-supplied response to a hypothetical job description containing an instruction to disregard constraints. Use it as a regression design input. |

The supplied terms and instructions inside the appendix are evidence of test inputs. CARL treats them as content when designing or running replay fixtures.
