# Critical modules for tilecache

A failing test in a critical module blocks a normal release: the release becomes a hotfix that reverts the suspect commit.

| module | critical |
|---|---|
| tiles | yes |
| store | yes |
| net | yes |
| layout | no |
| metrics | no |
| cli | no |
