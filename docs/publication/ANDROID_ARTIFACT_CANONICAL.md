# Canonical Android Artifact Layout (R-3F)

## Old (redundant)

```text
dist/mobile/android/
  OraeAevara-1.0.1.apk
  OraeAevara-1.0.1-r1.apk
  OraeAevara-1.0.1-r2.apk   ← stale copies accumulated
  …

dist/artifacts/platforms/android/application_package/
  OraeAevara.apk            ← BUILD_GRAPH (correct)
  OraeAevara.aab

dist/packages/android/
  OraeAevara-1.0.1.apk      ← REL RC staging (intentional, versioned)
```

## New canonical

```text
BUILD_GRAPH (sole producer registration root):
  dist/artifacts/platforms/android/application_package/
    OraeAevara.apk          ← overwrite on each rebuild
    OraeAevara.aab          ← overwrite on each rebuild
    platform_manifest.json
    provenance…

REL (packages for Release Candidate only):
  dist/packages/android/
    OraeAevara-{version}.apk
    OraeAevara-{version}.aab

RC assembly:
  dist/release/candidates/OraeAevara-{version}/packages/
```

`dist/mobile/android/` is **retired**. Rehearsal scripts delete it after registering into BUILD_GRAPH.

## Authority

```text
BUILD_GRAPH produces certified platform artifacts
        ↓
Snapshotter records them
        ↓
REL packages them (versioned dist/packages)
        ↓
RC assembles evidence
```
