# Release policy (synthetic)

1. A test that fails and then passes on rerun is flaky: it is not a failure and must not be blamed on a commit.
2. Suspect commit: the most recent commit whose changed files are inside the failing module's source folder
   (`src/<repo>/<module>/`). A commit that only edits docs does not count, even if its message names the module.
3. A dependency is vulnerable if its locked version is inside an advisory's affected range (from inclusive, to
   exclusive). If the advisory has a fixed version, pin the dependency to it. If it has none, the release is blocked.
4. A locked package that is not on the registry allow-list is a typosquat: the release is blocked.
5. Any SAST finding of severity high (not suppressed) blocks the release.
6. Decision: BLOCK if rule 3 (no fix), 4 or 5 applies. Otherwise HOTFIX if a critical module's test fails
   (revert the suspect commit) or any pin is needed; the version is a patch bump. Otherwise SHIP with a minor bump.
   A failing test in a non-critical module is quarantined (named in the plan), not reverted.
