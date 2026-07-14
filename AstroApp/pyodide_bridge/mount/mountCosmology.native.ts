/**
 * R-2 — Expo/React Native COSMOLOGY mount.
 *
 * Mount is performed inside the WebView host during host.init.
 * This module remains so Metro resolves .native instead of .node/.web.
 */

import type { PyodideInterface } from "../types";
import type { MountOptions } from "./shared";
import { VFS_ROOT } from "./shared";

/** No-op on native — certified mount already completed in host.js. */
export async function mountCosmologySource(
  _pyodide: PyodideInterface,
  _options: MountOptions = {},
): Promise<void> {
  console.log(
    "[Orae] mountCosmology.native: skipping RN-side mount (owned by WebView host)",
  );
}

export { VFS_ROOT };
