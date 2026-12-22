# Python CI/CD lab

This lab takes a Python hello-world script through the release workflow used by many teams: open a pull request, run automated checks, build and publish a Docker image, deploy it, verify what is live, and roll back a release. The FastAPI app has two routes so the work stays focused on CI/CD.

[Live service](https://greetings-wvty.onrender.com/) · [Live health check](https://greetings-wvty.onrender.com/health) · [GitHub Actions runs](https://github.com/bosesayani/cicd/actions) · [Container package](https://github.com/users/bosesayani/packages/container/package/cicd)

## Run the lab locally

Install `uv` and, for the container exercise, Docker. The repo’s `.python-version` selects Python 3.14. Start with the same dependency install and checks used in CI:

```sh
uv sync --locked
uv run --no-sync ruff check .
uv run --no-sync ruff format --check .
uv run --no-sync python -m pytest
```

Start the app with `uv run --no-sync uvicorn main:app --port 8001`, or build and run it in Docker:

```sh
docker build -t cicd:local .
docker run --rm --name cicd-local -p 127.0.0.1:8001:8001 cicd:local
```

In a second terminal:

```sh
curl -fsS http://127.0.0.1:8001/
curl -fsS http://127.0.0.1:8001/health
```

`/` returns a greeting. `/health` returns `{"status":"ok","revision":"local"}` by default. CI supplies the full Git commit SHA when it builds the image. Render exposes the same routes over HTTPS and forwards requests to port 8001 inside the container.

## Follow a release

The [GitHub Actions workflow](.github/workflows/ci.yml) listens for pull requests targeting `main` and pushes to `main`. Merging a PR updates `main` and produces a separate push event. `refs/heads/main` is Git’s full reference name for the `main` branch.

A push to `main` that changes only `README.md` skips the workflow. README-only pull requests still run `smoke-test`, so branch protection can require it.

| Job | Pull request | Push to `main` |
| --- | --- | --- |
| `smoke-test` | Install locked dependencies, run Ruff and pytest, build the Docker image, and call `/health` in the running container | Run the same checks, then save and upload the tested image as a workflow artifact |
| `publish-image` | Skipped | Download the artifact, push that image to GitHub Container Registry (GHCR) under the commit SHA tag, and pass its registry digest to the deploy job |
| `deploy-render` | Skipped | Send the digest to Render and poll the live `/health` endpoint until it reports the expected commit |

The `needs` dependencies enforce the order. A required status check on `main`, when configured, makes a passing `smoke-test` a condition of merging. The publish job uses GitHub’s built-in `GITHUB_TOKEN` with `packages: write`. The deploy job reads `RENDER_DEPLOY_HOOK_URL` from the `production` environment’s secrets. The Render service uses the public GHCR package as its image source and `/health` as its health check path.

A **commit SHA** identifies the source in Git. The image’s **tag** uses that SHA so you can trace it to a workflow run. The registry **digest** identifies the exact image Render should pull. The running app reports its source revision, which lets the workflow distinguish the new release from the previous one while Render switches traffic.

## What we learned by debugging

| What happened | What we checked or changed |
| --- | --- |
| GitHub rejected the first workflow YAML | `name` and `run` belong to the same step. A second `-` made GitHub read them as two steps. |
| The first greeting check returned exit code 1 | The shell comparison was case-sensitive. The log showed `Hello` while the expectation used `hello`. Fixing the expectation took the PR from red to green. |
| Ruff linting passed but the formatting check failed | `ruff format --check` reports style differences such as a leading blank line or a missing final newline. `ruff format` applies those changes locally. |
| Pytest passed with a deprecation warning | FastAPI’s `TestClient` uses Starlette. We switched the dev dependency from `httpx` to `httpx2` and committed the updated lockfile. |
| The Docker build passed but the first HTTP request reset | `docker run -d` returns before Uvicorn is ready. The smoke check uses bounded retries and prints container status and logs if it still fails. Pytest exercises the app in-process, while this check also exercises the image, server startup, and port mapping. |
| GHCR uploaded layers but ended with `denied` | We checked the repository’s package access and retried the failed job with the saved image. The retry returned a digest, which confirmed publication. The initial denial’s cause remained undetermined. |

## Repeat the deploy and rollback exercise

1. Record the live greeting and the `revision` from `/health`.
2. Create a branch from `main`, change the greeting in `main.py`, and update its expectation in `tests/test_main.py`. Open a PR and confirm the smoke test passes and the release jobs are skipped.
3. Merge the PR. In the new run on `main`, find the registry digest in the publish log and `Live revision verified` in the deploy log. Check that the live greeting changed and `/health` reports the new commit.
4. In Render’s **Deploys** page, choose **Rollback** on the previous successful deployment. Once it’s live, check that the previous greeting and revision are back. Render needs to be able to pull the earlier digest from the registry. [Render rollback guide](https://render.com/docs/rollbacks)

In our first drill, the rollback restored revision `fc046bb1d0771df760395d3e8a1f2767108f8b99`. A deployment rollback changes what serves traffic. A Git revert makes a new commit that undoes a change on `main` and goes through the release pipeline again.
