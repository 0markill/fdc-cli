---
title: Hosting these docs
description: Build the static documentation site and operate an optional release mirror.
---

Build these docs to preview your edits or host your own copy of the FDC site. If you also distribute FDC releases, the site container can serve them from a read-only directory.

## Build and verify

Start in the distribution repository root and use a Node version supported by the locked dependencies. The docs workflow and container use Node 22. See the minimum version in `docs/package.json`.

```sh
cd docs
npm ci
npm run build
npm run check:links
npm run preview
```

The build writes the site to `docs/dist/`. The link check verifies pages and anchors. When preview starts, open the printed address under `/fdc-cli/`.

Serve the entire output directory under `/fdc-cli/`. Keep the Pagefind search index and assets with the pages so search and styling work. If you change the site’s public URL or path, update `site` and `base` in `docs/astro.config.mjs` and update the explicit internal links.

## GitHub Pages

In your repository’s Pages settings, choose **GitHub Actions** as the source. The workflow in `.github/workflows/docs.yml` installs the locked dependencies, builds the site, and publishes `docs/dist/`.

Once the workflow finishes, open the deployment URL it reports. The configured public site is [0markill.github.io/fdc-cli](https://0markill.github.io/fdc-cli/).

## Self-hosted container

From the repository root, build the Caddy image and run it on port 8080.

```sh
docker build -f deploy/docs-container/Dockerfile -t fdc-docs .
docker run --rm -p 8080:80 fdc-docs
```

Open `http://localhost:8080/fdc-cli/`. Visiting `/` redirects you there. Caddy serves the generated assets with longer cache lifetimes than the pages.

## Release mirror

1. Create a `mirror/` directory with `download/v0.4.3/` for the pinned release and `latest/download/` for the latest release. You can also put `latest.json` at the top level.
2. Put the platform archives and `SHA256SUMS` in each applicable download directory. For the updater, include the signed `release-<target>.json` files or `release.json`. Keep the original signed manifests and verified archives when mirroring a release.
3. Mount the directory read-only in the site container.

   ```sh
   docker run --rm -p 8080:80 -v "$PWD/mirror:/srv/releases:ro" fdc-docs
   ```

   The container serves the files under `/releases/`. Publish the mirror through HTTPS for installers and updaters.

Give the installer the release root in `FDC_MIRROR`. Give the updater a specific download directory in `FDC_RELEASE_URL`. Replace the example domain with your own.

```sh
FDC_MIRROR=https://mirror.example.org/releases sh ./install.sh --version v0.4.3
FDC_RELEASE_URL=https://mirror.example.org/releases/latest/download fdc update --check
```

The first command installs the pinned version. The second verifies the signed manifest and reports version information. See [offline and mirror installs](/fdc-cli/getting-started/installation/#air-gapped-and-self-hosted-installs) and [release verification](/fdc-cli/releases/downloads/#verify-before-installing).
