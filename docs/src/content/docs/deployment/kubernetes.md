---
title: Kubernetes
description: Deploy the optional self-hosted relay and standalone gateway.
---

The distribution repository supplies one Deployment and Service for each optional component. Both run non-root with a read-only root filesystem, no service-account token and dropped capabilities. The sample images use `imagePullPolicy: Never`. Preload the exact image on each eligible node, or adapt the manifests to your own registry and pull policy. Apply the files from the distribution repository root after creating their configuration and Secret objects in the target namespace.

## Deploy the relay

Provide `relay.toml` and the cumulative revocation file through `fdc-relay-config`. Set the listener addresses to `0.0.0.0:7443` (bootstrap) and `0.0.0.0:7444` (inference). Mount certificates and the private key through `fdc-relay-tls` under `/run/fdc`, and point `[tls]` paths there. Configure the issuer keys and advertised address in the relay TOML.

```sh
kubectl apply -f deploy/k8s/relay-deployment.yaml
kubectl rollout status deployment/fdc-relay
kubectl get service fdc-relay
```

The sample runs one replica with `Recreate` and image `localhost/fdc-relay:0.1.0`. The Service exposes TCP 7443 and 7444. TCP probes verify the listeners. Keep both legs of each circuit on the same instance. See [relay architecture](/fdc-cli/networking-and-scale/self-hosted-relay/).

## Deploy the gateway

Provide `gateway.toml` and `directory.json` through `fdc-gateway-config` mounted at `/etc/fdc`. In the TOML, listen on `0.0.0.0:8443` and supply an HTTPS `admin_url` that matches the certificate. Mount `tls.crt`, `tls.key`, `ca.crt` and separate binary admin, ingress and delegation keys through `fdc-gateway-tls` at `/run/fdc`.

```sh
kubectl apply -f deploy/k8s/gateway-deployment.yaml
kubectl rollout status deployment/fdc-gateway
kubectl get service fdc-gateway
```

The sample runs three replicas of `localhost/fdc-gateway:0.1.0`. The Service maps 443 to 8443. The HTTPS probes query `/healthz` and `/readyz`. Check that each replica has a valid cell directory and that each cell can reach its authoritative control. See [gateway and federation](/fdc-cli/networking-and-scale/federation-and-gateway/).

The sample Services are cluster-internal. Provide a reachable listener that preserves the relay’s TLS and circuit affinity if peers connect from outside the cluster. Use an ingress arrangement consistent with gateway TLS configuration and authentication.
