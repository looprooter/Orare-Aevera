import { Redirect } from "expo-router";

/** Default route — Observatory is the primary UI surface (Phase 18B). */
export default function Index() {
  return <Redirect href="/observatory" />;
}
