import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  test: {
    environment: 'jsdom',
    globals: true,
    setupFiles: './src/test/setup.js',
    // O CSS não muda o que os testes verificam e processá-lo só deixa a
    // suíte mais lenta.
    css: false,
  },
});
