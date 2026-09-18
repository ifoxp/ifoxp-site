# infra — Cloudflare setup for ifoxp.top

Terraform for the tunnel, DNS and a narrowly-scoped API token.

## What this replaces, and why

The existing `tunnel-management` token carries **242 permission groups scoped
to the entire account** (`com.cloudflare.api.account.<id> = "*"`). That is
full control of everything on the account: billing, every zone, and the
Cloudflare Access policy protecting the `page-host` admin panel at
`up.ifoxp.top`.

Deploying this site needs five permissions, four of which apply to one zone.

| Permission | Scope | Why it is needed |
|---|---|---|
| DNS Write | `ifoxp.top` only | Create the CNAMEs the tunnel routes through |
| Zone Read | `ifoxp.top` only | Resolve the zone by name |
| Zone Settings Write | `ifoxp.top` only | Hold Browser Cache TTL at "Respect Existing Headers" |
| Cache Purge | `ifoxp.top` only | Flush the edge after a deploy |
| Cloudflare Tunnel Write | account | Tunnel management is account-scoped by design |

Zone scoping is the part that matters most: even if the narrow token leaks,
it cannot touch `random.ifoxp.top`, `p.ifoxp.top`, or the Access policy.

Permission group IDs are resolved by name from the API at plan time rather
than pasted in. Hardcoded IDs cannot be reviewed by eye and break silently if
Cloudflare reissues them.

## Running it

Terraform is not installed on this host yet. Install Terraform or OpenTofu
first; the configuration works with either.

```bash
export TF_VAR_cloudflare_api_token='<the existing broad token>'

cd infra
terraform init
terraform plan      # read this before applying
terraform apply
```

The broad token is used **once**, to create everything. It is passed through
the environment and never written to a file.

### Getting the outputs

```bash
terraform output -raw tunnel_token   # goes in the deploy .env as TUNNEL_TOKEN
terraform output -raw narrow_token   # keep in your password manager
```

## After a successful apply — do this, don't skip it

1. Put `tunnel_token` into the deployment's `.env` as `TUNNEL_TOKEN`.
2. Save `narrow_token` somewhere durable. It is shown **once**; Terraform
   holds it in state but Cloudflare will not display it again.
3. **Revoke the old broad token** in the dashboard:
   *My Profile → API Tokens → `tunnel-management` → Delete.*
   Leaving it alive keeps a full-account credential in circulation for a job
   that is finished.
4. Use `narrow_token` for any later `terraform apply` here.

## The IP restriction

Both the old and new tokens restrict use to `77.121.100.74/32`, which is this
host's current public address — verified, it matches.

**If the address is dynamic**, that restriction will lock you out of your own
token the first time your ISP reassigns it, with a confusing 403 rather than
a clear error. If the address is not static, set:

```hcl
allowed_ip = ""
```

which omits the restriction. Zone scoping is doing most of the security work
here regardless; the IP condition is a second layer, not the only one.

## State file warning

`terraform.tfstate` will contain both tokens and the tunnel secret in
cleartext. It is gitignored. Do not commit it, do not copy it to a shared
location, and treat it as a credential file.

## What is deliberately not managed here

Cloudflare Access is not configured for this site, on purpose. The portfolio
is public — an Access policy would make it unreachable to search crawlers and
defeat the point of the whole project. The `page-host` panel keeps its own
Access policy, which this token cannot reach.
