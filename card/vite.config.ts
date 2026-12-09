import { defineConfig } from "vite";

export default defineConfig({
  build: {
    outDir: "../custom_components/plum_ecovent/www",
    emptyOutDir: false,
    target: "es2022",
    minify: true,
    sourcemap: false,
    lib: {
      entry: "src/plum-ecovent-card.ts",
      formats: ["es"],
      fileName: () => "plum-ecovent-card.js",
    },
  },
});
