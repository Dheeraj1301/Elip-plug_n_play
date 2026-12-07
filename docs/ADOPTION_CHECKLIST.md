# CARL adoption checklist

## Release verification

- [ ] Freeze an independently labeled suite with correct responses, malformed input, partial and conflicting evidence, conditional eligibility, and provider failures. Keep it separate from development cases.
- [ ] Verify that a correct response passes through, a supported numeric correction revalidates, and an unsupported conclusion remains unresolved.
- [ ] Run the release candidate in a clean Python 3.12 environment. Record the Git commit, commands, test and replay results, supported input shapes, and known limitations. Publish the package and sample requests alongside that commit.
- [ ] Assign an owner for each release issue. Prioritize false interventions, unsupported eligibility passes, evidence provenance, timeout handling, and sensitive data in logs.

## Host rollout

- [ ] Identify the service owner and an authorized post-processing boundary. Agree on which claims, metadata, and versioned evidence Elip can provide. Test the mapper with representative request and response shapes.
- [ ] Agree on a latency budget, timeout behavior, evidence retention, and access control. Set timeouts on every provider I/O call. Define the host's display behavior for unresolved results and outages.
- [ ] Run a shadow pilot on authorized response copies. Disable corrections and external model calls. Compare findings with independent human labels, broken down by scenario, and review every false intervention and unsupported eligibility pass. Record provenance validity and added p95 latency.
- [ ] Agree on promotion and rollback criteria before enabling corrections. Use a small opt-in cohort, scoped correction types, a kill switch, metrics ownership, and a rollback drill. Record incidents and false positives without copying candidate data into ordinary logs.

The host service owner signs off on production use after the shadow pilot meets the agreed acceptance and rollback criteria.
