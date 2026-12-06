# Cumulative releases — one active archive
Destination: the maintainer's authorized release location. For the public Git repository, maintain the unpacked `kits/STAICE/` directory; never upload ZIPs or delete private Drive releases without authorization.
1. Identify current STAICE archive and preserve its working contents; increment X.Y.Z (0 during alpha/beta), retaining the suffix unless release maturity is intentionally advanced. A beta may be locally verified but not runtime-certified. Stable 1.0 requires recorded native acceptance for supported deployment paths; do not promote solely on unit-test counts. See NATIVE_ACCEPTANCE.md.
2. Implement changes; run regressions and integrity checks; update changelog, version markers and manifest.
3. For Git distribution, review and commit the complete updated directory and verify its member manifest. For legacy private archive distribution, verify the distinct new release before any cleanup.
4. Preserve version history through Git commits. Never delete unrelated files or private releases; do not remove an existing active release on validation failure.
5. Read back the target directory; report the new release and any validation failure. Keep prior changes in the cumulative release and changelog, not duplicate active distributions.
