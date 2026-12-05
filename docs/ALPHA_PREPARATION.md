# Cooperative Alpha preparation — 2.5.0

This is a pre-alpha feasibility milestone, not a playable campaign release. There are two independent CI artifacts: Windows diagnostic/network prototype and SDK feasibility source kit. The latter contains original GSC source, offline trace review, a blank evidence record and documentation. No game executables, original assets, compiled GSC or SDK are bundled.

Download the SDK kit from the successful Validation run, extract it separately, and follow IW3_PROBE.md with an existing legally owned private developer map and the original local SDK. No stock files are replaced. Complete the blank record only from actual observations; compare two separate client traces from one map run using iw3_level_review.py. The source fingerprint identifies the exact reviewed script. A consistent reported result is not authenticated runtime proof.

## Acceptance gate

- Source kit integrity and CI: automated.
- SDK compilation and private map startup: manual, currently unverified.
- Two clients see identical complete neutral snapshots, join/leave and restart: manual, currently unverified.
- Actual supported campaign-level interfaces: unknown.
- Original campaign co-op: not implemented.

Do not mark 3.0.0 Cooperative Alpha as achieved from successful CI alone. Further engine work requires verified SDK behavior and a supported scope. If original campaign integration is not feasible, document the limitation rather than presenting a separate multiplayer map as the campaign.

Build the source kit locally with Python: `python tools/package_sdk.py --output dist/SDK-Feasibility.zip`. Verify with `python tools/package_sdk.py --verify dist/SDK-Feasibility.zip`. No local SDK is needed for packaging; actual SDK testing remains separate.
