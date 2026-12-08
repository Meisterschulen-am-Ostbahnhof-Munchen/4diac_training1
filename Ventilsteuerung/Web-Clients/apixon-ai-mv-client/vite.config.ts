import { defineConfig } from 'vitest/config'
import vue from '@vitejs/plugin-vue'
import { viteSingleFile } from 'vite-plugin-singlefile'

/* Zwei Seiten aus derselben Quelle:
 * - Standard: InputOutputTesterButton_AI_MV_OPC_UA.html (nur mV)
 * - --mode scaled: InputOutputTesterButton_AI_Scaled_OPC_UA.html (mV + umgerechneter Wert) */
export default defineConfig(({ mode }) => ({
  plugins: [vue(), viteSingleFile()],
  define: {
    global: 'globalThis',
  },
  build: {
    outDir: 'dist',
    emptyOutDir: mode !== 'scaled',
    rollupOptions: {
      input:
        mode === 'scaled'
          ? 'InputOutputTesterButton_AI_Scaled_OPC_UA.html'
          : 'InputOutputTesterButton_AI_MV_OPC_UA.html',
    },
  },
  test: {
    environment: 'jsdom',
    coverage: {
      provider: 'v8',
      reporter: ['cobertura'],
      reportsDirectory: 'coverage',
    },
  },
}))
