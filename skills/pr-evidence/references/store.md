# The R2 store

Where screenshots go, for a project whose config sets `store: r2`. GitHub has no API to upload images into a PR, so files go to a Cloudflare R2 bucket with a public domain, and the "Evidence block" workflow writes them into the PR. One bucket serves every project: `keyPrefix` (`<owner>/<repo>`) keeps them apart.

Each step below is done once per bucket or once per environment. Report each as done or pending.

1. **Bucket.** An R2 bucket (for example `pr-evidence`) with a public custom domain connected (for example `evidence.example.com`), or its `r2.dev` URL. That domain is `r2.publicUrl`. URLs are public but unguessable: each publish adds a random path part.
2. **Token.** An R2 API token with Object Read & Write on that bucket only. It gives the three values the config names: the account id, the access key id and the secret access key (by default `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`).
3. **Where agents run.** Set the three variables in each environment that publishes, never in the repository:
   - A Claude cloud environment: add them as the environment's secrets, and allow the upload host `<account id>.r2.cloudflarestorage.com` in its network policy.
   - A local machine: export them in the shell profile or a secrets manager.
   `publish_evidence.py --check` reports each as present or missing, never its value.
4. **Merge.** GitHub dispatches a workflow only from the default branch, so "Evidence block" works once the setup PR is merged.
5. **Retention**, optional. An R2 lifecycle rule can delete objects after some months; PRs older than that lose their images.

## The block

The workflow writes the images between `<!-- evidence:start -->` and `<!-- evidence:end -->` under `## Evidence`: before and after pairs side by side, other images alone, videos as links, headed by the commit they show. It accepts only URLs under `r2.publicUrl`, so a PR can embed the project's own store and nothing else. A body edit made with the workflow's token starts no workflow, so it re-runs the `evidence` check itself; if that re-run cannot happen, marking the PR ready for review runs the check again.
