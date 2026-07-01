/**
 * Presentation-only Mayan epoch helpers for UI formatting.
 * Engine authority: COSMOLOGY/time/atomic_time.py — not duplicated here.
 */

/** Matches COSMOLOGY.utils.constants.MAYAN_EPOCH (2012-12-21 11:11:37 UTC). */
export const MAYAN_EPOCH_MS = Date.UTC(2012, 11, 21, 11, 11, 37, 0);

export function mayanAtomicSecondsToDate(mayanAtomicS: number): Date {
  return new Date(MAYAN_EPOCH_MS + mayanAtomicS * 1000);
}
