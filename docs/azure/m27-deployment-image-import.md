# M27 deployment image import (Mac terminal → ACR)

**Status:** design-only — **not** live registry publication.

This procedure assumes a **successful** native AMD64 workflow run on branch `validation/m27-native-amd64` produced artifact `m27-deployment-candidate-image` containing:

- `nova-agent-workload-deployment-candidate.tar.gz`
- `nova-agent-workload-deployment-candidate.tar.gz.sha256`
- `deployment_candidate_provenance.json`

## 1. Download and verify archive integrity

```bash
# After downloading the GitHub Actions artifact to a local directory:
cd ~/Downloads/m27-deployment-candidate-image
sha256sum -c nova-agent-workload-deployment-candidate.tar.gz.sha256
```

Compare `archive_sha256` and `container_image_id` in `deployment_candidate_provenance.json` with workflow logs from the same run.

## 2. Import without rebuilding

```bash
gunzip -c nova-agent-workload-deployment-candidate.tar.gz | docker load
```

Tag locally for publication (use values from provenance JSON):

```bash
export DEPLOY_TAG='nova-agent-workload:m27-deploy-<short-sha>'
docker tag "$(jq -r .container_image_id deployment_candidate_provenance.json)" "${DEPLOY_TAG}"
docker image inspect "${DEPLOY_TAG}" --format '{{.Id}} {{.Os}}/{{.Architecture}}'
```

Confirm **linux/amd64** and that the configuration ID matches provenance **before** push.

## 3. Publish to ACR (when explicitly authorised)

```bash
export ACR_NAME='novam28m27demo'   # example — use approved registry name
export ACR_LOGIN_SERVER="${ACR_NAME}.azurecr.io"
az acr login --name "${ACR_NAME}"
docker tag "${DEPLOY_TAG}" "${ACR_LOGIN_SERVER}/nova-agent-workload:m27-deploy-<short-sha>"
docker push "${ACR_LOGIN_SERVER}/nova-agent-workload:m27-deploy-<short-sha>"
```

## 4. Resolve immutable registry manifest digest

```bash
az acr repository show-manifests \
  --name "${ACR_NAME}" \
  --repository nova-agent-workload \
  --orderby time_desc --top 5 -o table
```

Record the **manifest digest** (`sha256:…`) for the pushed tag.

## 5. Manifest / configuration continuity check

```bash
docker buildx imagetools inspect "${ACR_LOGIN_SERVER}/nova-agent-workload@sha256:<registry-manifest-digest>"
```

Bind Container Apps stage-2 deployment to **`@sha256:<registry-manifest-digest>`**, not the mutable tag alone. The local `container_image_id` from CI and the registry manifest digest are related but not interchangeable strings — continuity is proven by matching digest after push and imagetools inspect.

## 6. Continuity evidence

Store off-repository:

- Workflow run ID and commit SHA from `deployment_candidate_provenance.json`
- Archive SHA-256 verification output
- `docker image inspect` ID after import
- ACR manifest digest after push
- `imagetools inspect` snippet

Do not commit signing secrets, Entra client secrets or ephemeral delegation keys.

## Related

- Native AMD64 orchestration: `scripts/ci-native-amd64-container-validation.sh`
- Workflow: `.github/workflows/container-assurance-amd64.yml`
- Two-stage Azure deployment: [m27-two-stage-deployment.md](m27-two-stage-deployment.md)