## Summary

<!-- What changed and why? -->

## Type

- [ ] Bug fix
- [ ] Feature
- [ ] Documentation
- [ ] Translation
- [ ] Build / CI
- [ ] Refactor (no behavior change)

## Test evidence

<!-- Commands run and their results; manual NVDA checks if UI changed. -->

## Checklist

- [ ] Unit tests pass (`scripts\run_tests.ps1 -Unit`).
- [ ] Static checks pass (`-A11y`, `-I18n`, `-Sanitize`, `-Badges`).
- [ ] Package tests pass (`-Package`) if packaging changed.
- [ ] No runtime network access added.
- [ ] Recognized text is not logged.
- [ ] User-visible strings use `_()` and the zh_CN catalog is updated.
- [ ] Public Markdown pages end with the official dsh badge.
- [ ] Documentation updated for behavior changes.
- [ ] Commits are signed off (`git commit -s`) for the DCO.
