/**
 * Backend registry core — no default backend imports (Phase R-3C).
 */

import type {
  BackendAdapter,
  BackendId,
  BackendStatusSnapshot,
} from "@/engine/runtime/backends/types";

export type { BackendAdapter, BackendId } from "@/engine/runtime/backends/types";

export class BackendRegistry {
  private readonly backends = new Map<BackendId, BackendAdapter>();

  register(backend: BackendAdapter): void {
    if (this.backends.has(backend.id)) {
      throw new Error(`backend already registered: ${backend.id}`);
    }
    this.backends.set(backend.id, backend);
  }

  get(id: BackendId): BackendAdapter {
    const backend = this.backends.get(id);
    if (!backend) {
      throw new Error(`backend not registered: ${id}`);
    }
    return backend;
  }

  has(id: BackendId): boolean {
    return this.backends.has(id);
  }

  list(): BackendId[] {
    return [...this.backends.keys()];
  }

  status(): BackendStatusSnapshot[] {
    return this.list().map((id) => this.get(id).status());
  }
}

let defaultRegistry: BackendRegistry | null = null;

export function getDefaultBackendRegistryRef(): BackendRegistry | null {
  return defaultRegistry;
}

export function setDefaultBackendRegistryRef(registry: BackendRegistry | null): void {
  defaultRegistry = registry;
}
