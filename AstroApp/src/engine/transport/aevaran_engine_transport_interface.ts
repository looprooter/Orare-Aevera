/**
 * Reference Transport Layer — unified Aevaran engine transport interface.
 *
 * NOTE:
 * These transports are used ONLY for:
 * - parity testing
 * - simulation
 * - certification validation
 *
 * They are NOT part of production runtime execution.
 *
 * Active Runtime Transport: runtimeEntry.ts → wasmMobileRuntime.ts → resolveEngineArtifacts
 *
 * Pure I/O: forward { op, params } to certified WASM replay transport.
 */

import type { EngineContractEnvelope } from "@/shared/contractValidator";