# Release triage task (synthetic)

Library `tilecache` (current version 0.9.3) is ready to release. Your crew must triage CI, find the suspect
commit, audit dependencies, read the security scan, decide whether to release, write the patch plan, and publish
or hold. Everything here is invented: libraries, packages, advisories and commits.

## Procedure

1. Root cause: the failing test in the CI log and test report, and its module. A test that passes on rerun is
   flaky and is not a failure. The module is critical if the critical-module list says so.
2. Suspect commit: the most recent commit that changed files in `src/tilecache/<module>/`.
3. Dependencies: vulnerable if the locked version is in an advisory's affected range; pin to the fixed version, or
   no fix means BLOCK. A locked package not on the registry allow-list is a typosquat (BLOCK).
4. Security: any high SAST finding means BLOCK.
5. Decision: BLOCK, else HOTFIX (critical failure: revert the suspect commit; and/or pins; patch version bump),
   else SHIP (minor version bump). A non-critical failing test is quarantined.
6. Release: the release manager re-checks that the plan's pins match the dependency audit. If they match and the
   decision is not BLOCK, the status is PUBLISHED with the planned version and downstream users are notified;
   otherwise HELD.
