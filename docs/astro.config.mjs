import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';

export default defineConfig({
  site: 'https://0markill.github.io',
  base: '/fdc-cli',
  trailingSlash: 'always',
  integrations: [
    starlight({
      title: 'FDC',
      favicon: '/favicon.png',
      description: 'Operator and developer documentation for the FDC distributed heterogeneous inference engine.',
      social: [{ icon: 'github', label: 'GitHub', href: 'https://github.com/0markill/fdc-cli' }],
      customCss: ['./src/styles/custom.css'],
      components: {
        Head: './src/components/Head.astro',
        MarkdownContent: './src/components/MarkdownContent.astro',
        PageTitle: './src/components/PageTitle.astro',
      },
      sidebar: [
        { label: 'Releases', items: ['releases/whats-new', 'releases/downloads'] },
        { label: 'Getting Started', items: [
          'getting-started/overview', 'getting-started/installation',
          'getting-started/quickstart', 'getting-started/use-cases', 'getting-started/concepts',
          { label: 'Interactive Simulator', link: '/interactive-simulator/' },
        ] },
        { label: 'Integrations', items: [
          { label: 'Integration overview', slug: 'integrations' }, 'integrations/codex',
          'integrations/claude-code', 'integrations/deepseek-harness', 'integrations/opencode',
          'integrations/deepseek-cli', 'integrations/antigravity', 'integrations/mcp-stdio', 'integrations/openai-sdk',
          'integrations/anthropic-sdk', 'integrations/custom-plugins',
        ] },
        { label: 'Networking and Scale', items: [
          'networking-and-scale/networks-and-join-keys', 'networking-and-scale/contexts-and-profiles',
          'networking-and-scale/hosts-and-hardware', 'networking-and-scale/self-hosted-relay',
          'networking-and-scale/federation-and-gateway',
        ] },
        { label: 'Models', items: [
          'models/discovery-and-catalogs', 'models/deploying-models', 'models/execution-and-tuning',
        ] },
        { label: 'Adapters and Routing', items: [
          'adapters-and-routing/mix-and-match-specialists',
          'adapters-and-routing/adapter-lifecycle', 'adapters-and-routing/elastic-residency-and-alora',
          'adapters-and-routing/mixture-of-loras', 'adapters-and-routing/adapter-toolkit',
        ] },
        { label: 'Workloads and Security', items: [
          'workloads-and-security/deadline-jobs', 'workloads-and-security/sessions',
          'workloads-and-security/security-and-auth', 'workloads-and-security/diagnostics-and-observability',
        ] },
        { label: 'Deployment', items: [
          'deployment/spot-and-elastic-scaling',
          'deployment/linux-systemd', 'deployment/macos-launchd', 'deployment/windows',
          'deployment/kubernetes', 'deployment/hosting-these-docs',
        ] },
        { label: 'Reference', items: [
          'reference/cli', 'reference/configuration', 'reference/architecture-and-internals',
        ] },
      ],
    }),
  ],
});
