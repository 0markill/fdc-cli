---
title: Kubernetes
description: Deploy the optional self-hosted relay and standalone gateway.
---

Run a relay in Kubernetes to help devices connect across firewalls, or run a gateway to look up routes across FDC clusters through one URL. You can deploy either component on its own.

Use the manifests from the distribution repository root. Select the Kubernetes namespace you want to use before running the commands, and create the configuration and Secrets in that same namespace.

Both samples run without root privileges or a service-account token. They use a read-only root filesystem and drop all Linux capabilities. Because the manifests set `imagePullPolicy: Never`, preload the named image on each compatible node, or change the image and pull policy to pull from your registry.

## Deploy the relay

1. Preload `localhost/fdc-relay:0.1.0`. The sample uses one replica and the `Recreate` update strategy. Both sides of a relayed connection must reach the same instance.
2. Write `relay.toml` using the [relay configuration guide](/fdc-cli/networking-and-scale/self-hosted-relay/#run-the-component). Set `bootstrap_listen` to `0.0.0.0:7443` for new devices and `inference_listen` to `0.0.0.0:7444` for model traffic. Set the advertised address and issuer keys. Point `revocations_file` to the mounted TOML revocation file under `/etc/fdc` and the `[tls]` paths to the mounted files under `/run/fdc`. If you’re starting with no revocations, use this in `revocations.toml`:

   ```toml
   principals = []
   grants = []
   ```
3. Create the ConfigMap and Secret. This example uses local files named `relay.toml`, `revocations.toml`, `tls.crt`, `tls.key`, and `ca.crt`. Use the same filenames in the paths in your TOML.

   ```sh
   kubectl create configmap fdc-relay-config --from-file=relay.toml --from-file=revocations.toml
   kubectl create secret generic fdc-relay-tls --from-file=tls.crt --from-file=tls.key --from-file=ca.crt
   ```

4. Apply the manifest and check the rollout.

   ```sh
   kubectl apply -f deploy/k8s/relay-deployment.yaml
   kubectl rollout status deployment/fdc-relay
   kubectl get service fdc-relay
   ```

   Look for a successful rollout and a Service with TCP ports 7443 and 7444. The sample checks that each TCP listener responds.

## Deploy the gateway

1. Preload `localhost/fdc-gateway:0.1.0`. The sample starts three replicas behind one Service.
2. Write `gateway.toml` and `directory.json` using the [gateway guide](/fdc-cli/networking-and-scale/federation-and-gateway/). Listen on `0.0.0.0:8443` and use an HTTPS `admin_url` whose hostname matches the certificate. Set `directory` to `/etc/fdc/directory.json`. Point the certificate and key paths to files under `/run/fdc`. Use a separate 32-byte binary file for each of `admin.key`, `ingress.key`, and `delegation.key`. The directory needs a fresh entry for at least one healthy cluster, and the gateway needs an enabled route to report ready.
3. Create the ConfigMap and Secret. Match your TOML paths to the filenames you supply here.

   ```sh
   kubectl create configmap fdc-gateway-config --from-file=gateway.toml --from-file=directory.json
   kubectl create secret generic fdc-gateway-tls \
     --from-file=tls.crt --from-file=tls.key --from-file=ca.crt \
     --from-file=admin.key --from-file=ingress.key --from-file=delegation.key
   ```

4. Apply the manifest and check the rollout.

   ```sh
   kubectl apply -f deploy/k8s/gateway-deployment.yaml
   kubectl rollout status deployment/fdc-gateway
   kubectl get service fdc-gateway
   ```

   The Service maps port 443 to 8443. The HTTPS probes use `/healthz` to check that the gateway is running and `/readyz` to check that it can route. The directory tells the gateway which clusters can serve a request. The client uses the resulting route and its short-lived token to contact control.

:::note[Connecting from outside Kubernetes]
Both sample Services are cluster-internal. If peers connect from outside, expose the relay through a listener that preserves TLS and sends both sides of each connection to the same replica. For the gateway, use a Kubernetes `Ingress` that works with your TLS and authentication settings.
:::
