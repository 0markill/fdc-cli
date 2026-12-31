---
title: Hosting these docs
description: Build the static documentation site and operate an optional release mirror.
---

## Build and verify

From the distribution repository root, enter `docs/` and run the build with a Node version supported by the locked Astro release. GitHub Actions and the container use current Node 22.

```sh
cd docs
npm ci
npm run build
npm run check:links
npm run preview
```

The output is `docs/dist/`. Serve that directory under `/fdc-cli/`. Use the preview URL under that prefix. Pagefind indexes the rendered site during the build. Keep its search files with the generated pages and asset directories. To change the canonical deployment URL and prefix, update `site` and `base` in `astro.config.mjs` and the explicit internal links.

## GitHub Pages

The repository’s `.github/workflows/docs.yml` installs from the lockfile, builds the site, uploads `docs/dist` as a Pages artifact and deploys it. Set the Pages source to GitHub Actions for the repository. The configured canonical URL is [0markill.github.io/fdc-cli](https://0markill.github.io/fdc-cli/).

## Self-hosted container

From the repository root, build and launch the Caddy image.

```sh
docker build -f deploy/docs-container/Dockerfile -t fdc-docs .
docker run --rm -p 8080:80 fdc-docs
```

Open `http://localhost:8080/fdc-cli/`. The container redirects `/` to the docs base and serves hashed assets separately from page content.

## Release mirror

Mount a read-only volume containing `download/v0.4.0/`, `latest/download/` and optional `latest.json` beneath the mirror root.

```sh
docker run --rm -p 8080:80 -v "$PWD/mirror:/srv/releases:ro" fdc-docs
```

Place the target archives and `SHA256SUMS` in each applicable download directory. Include signed `release-<target>.json` files or `release.json` for the updater. Preserve the signed manifest and verified archive bytes when mirroring an existing release. Publish the mirror through HTTPS for installer and updater use.

```sh
FDC_MIRROR=https://mirror.example.org/releases sh ./install.sh --version v0.4.0
FDC_RELEASE_URL=https://mirror.example.org/releases/latest/download fdc update --check
```

The installers expect a release root in `FDC_MIRROR`. The updater expects a download directory in `FDC_RELEASE_URL`. See [installation](/fdc-cli/getting-started/installation/#air-gapped-and-self-hosted-installs) and [release verification](/fdc-cli/releases/downloads/#verify-before-installing).
