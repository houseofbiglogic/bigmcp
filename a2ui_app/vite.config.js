import {defineConfig} from 'vite';
import {viteSingleFile} from 'vite-plugin-singlefile';

// The host loads the app into a sandboxed iframe without a base URL, so nothing external can be
// resolved: scripts and styles are inlined into one HTML file, which resources/read then serves.
export default defineConfig({
  plugins: [viteSingleFile()],
  build: {
    target: 'esnext',
    outDir: '../static/a2ui',
    emptyOutDir: true,
  },
});
