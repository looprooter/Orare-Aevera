/**
 * UI contract (Phase 25.2).
 *
 * AstroApp screens/components are PURE RENDERERS.
 * They must not assume backend endpoints, network availability, or API shape.
 * All application state arrives via @/engine (embedded bridge or dev HTTP).
 */
export const UI_RENDERING_ONLY = true as const;

export const UI_DATA_SOURCE = "engine-transport-only" as const;
