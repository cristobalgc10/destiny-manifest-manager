// Server-renders SvelteKit route components under node:test by loading them
// through Vite's SSR pipeline (same plugins as the real build, no extra deps).
import { createServer } from 'vite';
import { readable } from 'svelte/store';

export async function createRenderer() {
  const server = await createServer({
    configFile: new URL('../../vite.config.js', import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1'),
    server: { middlewareMode: true, hmr: false, watch: null },
    appType: 'custom',
    logLevel: 'silent'
  });
  const context = (navigating = null) => new Map([['__svelte__', {
    page: readable({ url: new URL('http://localhost/'), params: {}, data: {}, form: null }),
    navigating: readable(navigating),
    updated: { ...readable(false), check: async () => false }
  }]]);
  return {
    async render(path, data, { navigating } = {}) {
      // Load svelte/server through Vite too, so it shares one Svelte instance with the component.
      const { render } = await server.ssrLoadModule('svelte/server');
      const module = await server.ssrLoadModule(path);
      return render(module.default, { props: { data }, context: context(navigating) });
    },
    close: () => server.close()
  };
}
