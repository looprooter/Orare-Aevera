/**
 * R-2 — Embedded Chromium WebView that runs the canonical Pyodide host.
 *
 * Hidden UI surface. Owns nothing scientific except message transport.
 */

import { useCallback, useEffect, useRef, useState } from "react";
import { StyleSheet, View } from "react-native";
import { WebView, type WebViewMessageEvent } from "react-native-webview";

import { HostBridge } from "./HostBridge";
import { materializePyodideHostAssets } from "./materializePyodideHostAssets";
import { STAGE, stageBegin, stageFail, stagePass } from "./stageLog";

type PyodideHostProps = {
  /** Optional: bump to force remount from outside. */
  remountKey?: number;
};

export function PyodideHost(_props: PyodideHostProps) {
  const webRef = useRef<WebView>(null);
  const [uri, setUri] = useState<string | null>(null);
  const [instanceKey, setInstanceKey] = useState(0);
  const [bootError, setBootError] = useState<string | null>(null);

  const recover = useCallback(() => {
    console.warn("[Orae] PyodideHost recover — remounting WebView");
    HostBridge.detach();
    setInstanceKey((k) => k + 1);
  }, []);

  useEffect(() => {
    let cancelled = false;
    stageBegin(STAGE.ASSETS_MATERIALIZED);
    void (async () => {
      try {
        const paths = await materializePyodideHostAssets();
        if (!cancelled) {
          setUri(paths.hostHtmlURL);
          setBootError(null);
          stagePass(STAGE.ASSETS_MATERIALIZED, paths.hostHtmlURL);
        }
      } catch (error) {
        const message = error instanceof Error ? error.message : String(error);
        stageFail(STAGE.ASSETS_MATERIALIZED, message);
        if (!cancelled) {
          setBootError(message);
        }
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [instanceKey]);

  useEffect(() => {
    if (!uri) {
      return;
    }
    HostBridge.attach({
      postMessage: (json: string) => {
        webRef.current?.postMessage(json);
      },
      recover,
    });
    return () => {
      HostBridge.detach();
    };
  }, [uri, instanceKey, recover]);

  const onMessage = useCallback((event: WebViewMessageEvent) => {
    HostBridge.handleMessage(event.nativeEvent.data);
  }, []);

  if (bootError || !uri) {
    return <View style={styles.hidden} collapsable={false} />;
  }

  return (
    <View style={styles.hidden} collapsable={false} pointerEvents="none">
      <WebView
        key={`orae-pyodide-host-${instanceKey}`}
        ref={webRef}
        source={{ uri }}
        onMessage={onMessage}
        onLoadEnd={() => {
          stagePass(STAGE.WEBVIEW_CREATED, uri);
          stagePass(STAGE.HOST_HTML_LOADED, uri);
        }}
        style={styles.webview}
        originWhitelist={["*"]}
        allowFileAccess
        allowFileAccessFromFileURLs
        allowUniversalAccessFromFileURLs
        javaScriptEnabled
        domStorageEnabled
        mixedContentMode="always"
        setSupportMultipleWindows={false}
        webviewDebuggingEnabled={typeof __DEV__ !== "undefined" && __DEV__}
        onError={(synthetic) => {
          const desc = synthetic.nativeEvent.description;
          stageFail(STAGE.WEBVIEW_CREATED, desc);
          HostBridge.recover(desc || "WebView error");
        }}
        onHttpError={(synthetic) => {
          stageFail(
            STAGE.HOST_HTML_LOADED,
            `HTTP ${synthetic.nativeEvent.statusCode}`,
          );
        }}
        onContentProcessDidTerminate={() => {
          stageFail(STAGE.WEBVIEW_CREATED, "content process terminated");
          HostBridge.recover("WebView content process terminated");
        }}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  hidden: {
    position: "absolute",
    width: 1,
    height: 1,
    opacity: 0,
    overflow: "hidden",
  },
  webview: {
    width: 1,
    height: 1,
    opacity: 0,
  },
});
