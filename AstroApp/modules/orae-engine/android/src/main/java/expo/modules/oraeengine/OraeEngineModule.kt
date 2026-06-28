package expo.modules.oraeengine

import expo.modules.kotlin.Promise
import expo.modules.kotlin.modules.Module
import expo.modules.kotlin.modules.ModuleDefinition

/**
 * Phase 26B — mobile Python subprocess engine removed.
 * Production mobile builds use bundled engine.wasm via wasmMobileRuntime.
 */
class OraeEngineModule : Module() {
  override fun definition() = ModuleDefinition {
    Name("OraeEngine")

    AsyncFunction("query") { _: String, promise: Promise ->
      promise.reject(
        "ENGINE_DEPRECATED",
        "Mobile Python engine removed (Phase 26B). Set EXPO_PUBLIC_RUNTIME_MODE=wasm.",
        null,
      )
    }
  }
}
