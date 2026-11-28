# Release process

## Versioning

- `1.0.x`: bug fixes and documentation updates.
- `1.x.0`: new features, additive API changes.
- A breaking change to the service API requires a new `apiVersion` and a major
  release.

`addon/manifest.ini`, `CHANGELOG.md`, and the Git tag must agree.

## Checklist

1. Update `addon/manifest.ini` (`version`, `lastTestedNVDAVersion`, short
   `changelog`) and `CHANGELOG.md`.
2. Run the full local suite:
   ```powershell
   powershell -ExecutionPolicy Bypass -File tools\run_tests.ps1 -All
   ```
3. Build the standard package:
   ```powershell
   python tools\build_addon.py
   ```
4. Run the real-NVDA self-test and the manual checklist in `testing.md`.
5. Commit, tag `vX.Y.Z`, push.
6. The release workflow builds the package, runs the package tests, writes
   `SHA256SUMS.txt`, and creates a **draft** GitHub Release.
7. Review the draft, then publish it. Do not replace or delete release assets
   after publication; downstream checks pin the SHA-256.
8. (Optional) submit the package to the NVDA Add-on Store.

## Add-on Store notes

- The store requires public source, an `https://` `url` in the manifest, a
  documentation file, and a `.nvda-addon` URL plus SHA-256.
- `minimumNVDAVersion` and `lastTestedNVDAVersion` must be valid API versions.
  Verify them against `nvdaAPIVersions.json` at submission time.
- Packages containing `.pyd`/`.dll` files are scanned and may need manual
  review.
- Do not submit two profiles (standard/service) with the same version; only the
  standard package is published.

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
