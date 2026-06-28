# Orae Aevara — Engine Contract v1

**Status:** Frozen specification (Option C architecture)  
**Entry point:** `python -m engine.query` (stdin JSON → stdout JSON)  
**Contract version:** `v1` (`engine.engine_version.ENGINE_CONTRACT_VERSION`)

---

## Purpose

Engine Contract v1 is the **only** allowed production interface between:

- UI layers (desktop / mobile)
- Python reference runtime (development + embedded subprocess)
- Future WASM production runtime

All computation flows through:

```
engine.query(input_json) → output_json
```

Direct access to COSMOLOGY, CALENDAR, or FastAPI bypassing this contract is **forbidden in release mode**.

---

## A. Input schema (strict JSON)

### Contract v1 form (canonical)

```json
{
  "operation": "cosmology.live",
  "timestamp": 631152000.0,
  "context": {}
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `operation` | string (enum) | yes | Operation identifier (see below) |
| `timestamp` | number \| null | no | Mayan atomic seconds override (`t`) |
| `context` | object | no | Deterministic parameters only (no secrets, no I/O hints) |

### Supported operations (v1)

| Operation | Description |
|-----------|-------------|
| `health` | Engine liveness and version probe |
| `calendar.now` | Authoritative calendar “now” state |
| `calendar.snapshot` | Calendar snapshot at `timestamp` |
| `calendar.month` | Month panel (via `context.zodiac_window_index` or `timestamp`) |
| `calendar.registry` | Artifact registry summary |
| `calendar.zodiac` | Zodiac month panel at `timestamp` (required) |
| `cosmology.live` | Live cosmology view model (Observatory) |
| `cosmology.state` | Raw cosmology state at `timestamp` |
| `state.query` | Alias for `cosmology.state` (future extensibility) |
| `cosmology.metadata.fields` | Static field metadata registry |

Additional bridge operations (legacy compatibility, not in minimal WASM surface):

`calendar`, `calendar.navigate.month`, `calendar.navigate.year`, `validation.snapshot`

### Legacy bridge form (Phase 25)

Still accepted for Tauri / mobile native bridges:

```json
{"op": "health", "params": {}}
```

### Context rules

- `context` MUST contain only deterministic, serializable values.
- NO network endpoints, file paths for write, or environment-dependent secrets.
- Optional seeded randomness MUST be declared in `context.seed` (integer); default is no randomness.

---

## B. Output schema (strict JSON)

### Success

```json
{
  "status": "ok",
  "result": { },
  "metadata": {
    "engine_contract_version": "v1",
    "engine_version": "3.0.0",
    "deterministic_flag": true,
    "artifact_version": "calendar_v1-1-1"
  },
  "ok": true
}
```

| Field | Type | Description |
|-------|------|-------------|
| `status` | `"ok"` \| `"error"` | Contract status |
| `result` | object | Operation-specific payload |
| `metadata.engine_contract_version` | string | Always `v1` |
| `metadata.engine_version` | string | Implementation version |
| `metadata.deterministic_flag` | boolean | Always `true` for certified ops |
| `metadata.artifact_version` | string | Present when calendar artifact is read (`calendar_v1-1-1`) |

Legacy field `ok: true` is retained for existing native bridges until Contract v2.

### Error

```json
{
  "status": "error",
  "result": {},
  "metadata": { "deterministic_flag": true, "engine_contract_version": "v1", "engine_version": "3.0.0" },
  "ok": false,
  "error": "human-readable message"
}
```

---

## C. Determinism rules

1. **No unseeded randomness** — outputs depend only on operation, timestamp, context, and frozen engine code.
2. **No external API calls** — no HTTP, DNS, or remote ephemeris fetch in production runtime.
3. **No filesystem writes** in production WASM runtime (Python reference may read artifact/data read-only).
4. **COSMOLOGY and CALENDAR are frozen** — contract consumers treat them as read-only deterministic libraries.
5. **Certified artifact** — calendar operations resolve against `calendar_v1-1-1` only in production.
6. **Contract normalization** — the engine layer strips volatile wall-clock metadata keys (`utc_iso`, `computed_at`, …) from results before envelope emission; COSMOLOGY/CALENDAR code is unchanged.

---

## D. Execution guarantees

For any fixed `(operation, timestamp, context)`:

- Python reference engine (`engine.query`) MUST return identical `result` on repeated invocation.
- Future WASM engine MUST produce byte-identical `result` JSON (canonical serialization) for the same input.
- Test vectors live in `tests/engine_contract/v1_vectors.json` and are enforced by `tests/test_engine_contract_v1.py`.

---

## E. Dev vs release

| Mode | `ORAE_PRODUCT_RUNTIME` | Behavior |
|------|--------------------------|----------|
| Dev | `dev` | FastAPI allowed for debugging; direct engine module calls log **warnings** |
| Release | `release` | **Only** `engine.query`; HTTP/API modules blocked |

---

## F. Version registry

Implemented in `engine/engine_version.py`:

- `ENGINE_CONTRACT_VERSION = "v1"`
- `ENGINE_IMPLEMENTATION_VERSION = "3.0.0"`
- `CERTIFIED_ARTIFACT_ID = "calendar_v1-1-1"`
