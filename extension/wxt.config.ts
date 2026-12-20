import { defineConfig } from 'wxt';

export default defineConfig({
  modules: ['@wxt-dev/module-react'],
  webExt: {
    disabled: process.env.WXT_NO_BROWSER === '1',
  },
  manifest: {
    name: 'Auto Form',
    description: 'Fill forms with values from your Auto Form web app.',
    permissions: ['storage', 'scripting'],
    host_permissions: ['<all_urls>', 'http://127.0.0.1/*', 'http://localhost/*'],
  },
});
