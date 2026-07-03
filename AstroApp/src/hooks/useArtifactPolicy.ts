import { useSyncExternalStore } from "react";

import {
  getArtifactPolicyState,
  subscribeArtifactPolicy,
} from "@/engine/policy/artifactPolicy";

export function useArtifactPolicy() {
  return useSyncExternalStore(
    subscribeArtifactPolicy,
    getArtifactPolicyState,
    getArtifactPolicyState,
  );
}
