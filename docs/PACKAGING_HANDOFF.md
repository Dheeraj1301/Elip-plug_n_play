# Packaging handoff

| System | When to use it |
|---|---|
| Python and GitHub | Core development, tests, and standalone integration demo. |
| Claude Code | Optional review of any pushed commit. The installed Claude Code client is needed later to verify its plugin adapter. |
| Codex | The installed Codex client is needed later to verify its plugin adapter. |
| Anthropic API | An explicitly approved live-model experiment only, after offline evidence identifies a case where reasoning may help. Keep credentials local and separate from the coding clients. |
| Docker-enabled machine | After the non-Docker integration demo is tested and pushed. Use it to build and smoke-test the container against the designated commit. |

Build both plugin adapters around the same CARL contract and verify them against the standalone simulator before submission. Determine the currently supported client integration formats in the packaging phase. Record the commit to pull and the expected local smoke-test result in the handoff. [Simulation acceptance criteria](../EVALUATION.md) govern the pre-submission checkpoint.
