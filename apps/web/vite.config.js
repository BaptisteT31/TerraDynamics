import { cp, mkdir } from "node:fs/promises";
import { resolve } from "node:path";
import { defineConfig } from "vite";

export default defineConfig({
  define: { CESIUM_BASE_URL: JSON.stringify("/cesium/") },
  plugins: [{
    name: "local-cesium-resources",
    async closeBundle() {
      const source = resolve("node_modules/cesium/Build/Cesium");
      const target = resolve("dist/cesium");
      await mkdir(target, { recursive: true });
      await Promise.all(["Assets", "Widgets", "Workers", "ThirdParty"].map(
        name => cp(resolve(source, name), resolve(target, name), { recursive: true }),
      ));
    },
  }],
});
