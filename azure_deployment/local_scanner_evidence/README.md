# Local scanner evidence (not in Git by default)

Raw Trivy, Syft and evaluation JSON outputs are stored here **outside** the Docker build context (`azure_deployment/**` is excluded from images). Do not commit large scan blobs unless explicitly authorised.