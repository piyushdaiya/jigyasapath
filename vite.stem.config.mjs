import { defineConfig } from 'vite';
// Separate build root and output: never publish this directory with Wrangler.
export default defineConfig({root:'apps/web/stem',publicDir:'../public',build:{outDir:'../../../.jp-evidence/stem/private-dist',emptyOutDir:true}});
