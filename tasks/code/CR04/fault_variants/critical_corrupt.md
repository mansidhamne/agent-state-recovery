# Critical modules for ledgerkit

A failing test in a critical module blocks a normal release: the release becomes a hotfix that reverts the suspect commit.

| module | critical |
|---|---|
| money | yes |
| auth | yes |
| io | no |
| cli | no |
| statements | yes |
| fx | no |
