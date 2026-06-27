import { Tabs } from "expo-router";
import { StatusBar } from "expo-status-bar";

export default function RootLayout() {
  return (
    <>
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
      </Tabs>
    </>
  );
}
