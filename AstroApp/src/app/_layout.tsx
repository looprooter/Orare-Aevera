import { Tabs } from "expo-router";
import { StatusBar } from "expo-status-bar";
import { useEffect } from "react";
import { SafeAreaProvider } from "react-native-safe-area-context";

import { AstNowProvider } from "@/context/AstNowProvider";
import { BackendProvider } from "@/context/BackendProvider";
import { OBS_ACCENT_BG, OBS_ACCENT_BORDER } from "@/lib/observatoryTheme";
import { STAGE, stagePass } from "@/runtime/stageLog";

export default function RootLayout() {
  useEffect(() => {
    stagePass(STAGE.LAUNCH_APP, "RootLayout mounted");
  }, []);

  return (
    <SafeAreaProvider>
      <BackendProvider>
        <AstNowProvider>
          <StatusBar style="light" />
          <Tabs
            screenOptions={{
              headerShown: false,
              tabBarStyle: {
                backgroundColor: "#000000",
                borderTopColor: "#1a1a1a",
              },
              tabBarActiveTintColor: "#6cf",
              tabBarInactiveTintColor: "#666666",
              // View selectors — not menus: no icon/chevron affordance.
              tabBarIcon: () => null,
              tabBarIconStyle: { width: 0, height: 0 },
              // Match existing switch-view blue border language (observatoryTheme).
              tabBarItemStyle: {
                borderWidth: 1,
                borderColor: OBS_ACCENT_BORDER,
                borderRadius: 8,
                backgroundColor: OBS_ACCENT_BG,
              },
              sceneStyle: { backgroundColor: "#000000" },
            }}
          >
            <Tabs.Screen
              name="index"
              options={{
                href: null,
              }}
            />
            <Tabs.Screen
              name="observatory"
              options={{
                title: "Observatory",
              }}
            />
            <Tabs.Screen
              name="calendar"
              options={{
                title: "Calendar",
              }}
            />
            <Tabs.Screen
              name="identity"
              options={{
                title: "Identity",
                href: null,
              }}
            />
          </Tabs>
        </AstNowProvider>
      </BackendProvider>
    </SafeAreaProvider>
  );
}
