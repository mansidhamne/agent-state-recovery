# Critical modules for verdant

A failing test in a critical module blocks a normal release: the release becomes a hotfix that reverts the suspect commit.

| module | critical |
|---|---|
| parse | yes |
| render | yes |
| plugins | yes |
| cache | no |
| cli | no |
| i18n | no |
