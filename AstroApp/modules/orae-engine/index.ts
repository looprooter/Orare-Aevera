import { requireNativeModule } from "expo-modules-core";

export type OraeEngineNative = {
  query(request: string): Promise<string>;
};

export const OraeEngine = requireNativeModule<OraeEngineNative>("OraeEngine");
