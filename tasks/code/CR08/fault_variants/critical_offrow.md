# Critical modules for pulseq

A failing test in a critical module blocks a normal release: the release becomes a hotfix that reverts the suspect commit.

| module | critical |
|---|---|
| queue | yes |
| worker | yes |
| retry | no |
| schema | yes |
| admin | no |
