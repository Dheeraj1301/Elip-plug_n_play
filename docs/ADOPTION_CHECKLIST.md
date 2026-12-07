# CARL adoption checklist

## Before submission

- [ ] Ask a reviewer to write an independent synthetic suite with expected outcomes before running CARL. Include correct answers, malformed requests, partial evidence, conflicting sources, conditional eligibility, and evidence-provider failures. Keep the suite separate from development cases.
- [ ] Record a short demo that shows a correct answer passing unchanged, a verified numeric correction, and an unsupported conclusion flagged for review.
- [ ] Run the release candidate in a clean Python 3.12 environment. Record the Git commit, commands, test and replay results, supported input shapes, and known limitations. Publish the package and sample requests alongside that commit.
- [ ] Assign an owner for each release issue. Prioritize false interventions, unsupported eligibility passes, evidence provenance, timeout handling, and sensitive data in logs.

## With Elip's engineering team

- [ ] Identify the service owner and an authorized post-processing boundary. Agree on which claims, metadata, and versioned evidence Elip can provide. Test the mapper with representative request and response shapes.
- [ ] Agree on a latency budget, timeout behavior, evidence retention, and access control. Set timeouts on every provider I/O call. Define the host's display behavior for unresolved results and outages.
- [ ] Run a shadow pilot on authorized response copies. Disable corrections and external model calls. Compare findings with independent human labels, broken down by scenario, and review every false intervention and unsupported eligibility pass. Record provenance validity and added p95 latency.
- [ ] Agree on promotion and rollback criteria before enabling corrections. Use a small opt-in cohort, scoped correction types, a kill switch, metrics ownership, and a rollback drill. Record incidents and false positives without copying candidate data into ordinary logs.

The standalone simulation supports submission and an engineering review. Host-specific production readiness requires acceptance evidence from the shadow pilot and sign-off by the service owner.
