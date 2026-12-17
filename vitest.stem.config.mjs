import { defineConfig } from 'vitest/config';
export default defineConfig({test:{include:['apps/web/stem/src/*.spec.mjs'],environment:'jsdom',coverage:{provider:'v8',include:['apps/web/stem/src/stem-tutor.tsx'],reporter:['text','lcov','json-summary'],reportsDirectory:'.jp-evidence/stem/react-coverage',thresholds:{lines:80,branches:80,functions:80,statements:80}}}});
