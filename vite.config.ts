import { defineConfig } from 'vite';
export default defineConfig({ base: './', server: { port: 5240, strictPort: true, /* the rooms: npm run rooms */ proxy: { '/api': { target: 'http://localhost:8787', ws: true } } }, preview: { port: 5241 }, build: { target: 'es2022', assetsInlineLimit: 0, chunkSizeWarningLimit: 2000 } });
