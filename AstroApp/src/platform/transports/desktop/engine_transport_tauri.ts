/** Desktop (Tauri) Reference Transport Layer — WASM forward only (parity/simulation; not production runtime). */
import { createPlatformWasmTransport } from "@/engine/transport/wasmTransportCore";

export const engineTransportTauri = createPlatformWasmTransport("desktop");
