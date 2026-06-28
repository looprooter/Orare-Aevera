package expo.modules.oraeengine

import android.content.Context
import expo.modules.kotlin.Promise
import expo.modules.kotlin.modules.Module
import expo.modules.kotlin.modules.ModuleDefinition
import java.io.File

class OraeEngineModule : Module() {
  override fun definition() = ModuleDefinition {
    Name("OraeEngine")

    AsyncFunction("query") { request: String, promise: Promise ->
      Thread {
        try {
          val context = appContext.reactContext?.applicationContext
            ?: throw IllegalStateException("Application context unavailable")
          val python = resolvePython(context)
          val cwd = resolveEngineRoot(context)
          val processBuilder = ProcessBuilder(python, "-m", "engine.query")
            .directory(cwd)
            .redirectErrorStream(true)
          processBuilder.environment()["ORACLE_CALENDAR_MODE"] = "artifact"
          processBuilder.environment()["ORAE_PRODUCT_RUNTIME"] = "release"
          processBuilder.environment()["PYTHONPATH"] = cwd.absolutePath
          val process = processBuilder.start()
          process.outputStream.use { it.write(request.toByteArray(Charsets.UTF_8)) }
          val output = process.inputStream.bufferedReader().readText()
          val code = process.waitFor()
          if (code != 0) {
            promise.reject("ENGINE_QUERY_FAILED", output, null)
          } else {
            promise.resolve(output)
          }
        } catch (e: Exception) {
          promise.reject("ENGINE_QUERY_ERROR", e.message, e)
        }
      }.start()
    }
  }

  private fun resolveEngineRoot(context: Context): File {
    val staged = File(context.filesDir, "orae-engine/runtime")
    if (staged.isDirectory) return staged
    val envRoot = System.getenv("ORAE_PACKAGE_ROOT")
    if (!envRoot.isNullOrBlank()) {
      val fromEnv = File(envRoot)
      if (fromEnv.isDirectory) return fromEnv
    }
    throw IllegalStateException(
      "Orae engine runtime not staged. Run scripts/stage_mobile_engine.py before release APK build.",
    )
  }

  private fun resolvePython(context: Context): String {
    val staged = File(context.filesDir, "orae-engine/python/bin/python3")
    if (staged.canExecute()) return staged.absolutePath
    val stagedWin = File(context.filesDir, "orae-engine/python/python")
    if (stagedWin.canExecute()) return stagedWin.absolutePath
    System.getenv("ORAE_ENGINE_PYTHON")?.takeIf { it.isNotBlank() }?.let { return it }
    return "python3"
  }
}
