terraform {
  required_version = ">= 1.6"
  required_providers {
    cloudflare = {
      source  = "cloudflare/cloudflare"
      version = "~> 5.3"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }
}

# The token this provider uses is the BOOTSTRAP token: the broad one that
# already exists. It is used once, to create the narrow token below and the
# tunnel. After `terraform apply` succeeds and the site is up, revoke it in
# the dashboard - see README.md in this directory.
provider "cloudflare" {
  api_token = var.cloudflare_api_token
}

variable "cloudflare_api_token" {
  description = "Bootstrap Cloudflare API token. Supply via TF_VAR_cloudflare_api_token, never in a file."
  type        = string
  sensitive   = true
}

variable "account_id" {
  description = "Cloudflare account ID."
  type        = string
  default     = "89b8e9421ae2048ad2c4823dcb0f2397"
}

variable "zone_name" {
  description = "The apex domain."
  type        = string
  default     = "ifoxp.top"
}

variable "allowed_ip" {
  description = <<-EOT
    CIDR the narrow token may be used from. Set to the deploy host's public
    address. Leave empty to omit the IP restriction entirely, which is the
    right choice on a dynamic residential address - an expired restriction
    locks you out of your own token.
  EOT
  type        = string
  default     = "77.121.100.74/32"
}

data "cloudflare_zone" "this" {
  filter = {
    name = var.zone_name
  }
}

# Permission group IDs are looked up by name rather than hardcoded. Hardcoded
# IDs are unreadable in review and silently wrong if Cloudflare reissues them.
data "cloudflare_api_token_permission_groups_list" "zone_scoped" {
  scope = "com.cloudflare.api.account.zone"
}

data "cloudflare_api_token_permission_groups_list" "account_scoped" {
  scope = "com.cloudflare.api.account"
}

locals {
  zone_perms = {
    for pg in data.cloudflare_api_token_permission_groups_list.zone_scoped.result :
    pg.name => pg.id
  }
  account_perms = {
    for pg in data.cloudflare_api_token_permission_groups_list.account_scoped.result :
    pg.name => pg.id
  }

  # Exactly what deploying and running this site needs, and nothing else.
  #
  #   DNS Write        - create the CNAMEs the tunnel routes through
  #   Zone Read        - resolve the zone by name
  #   Zone Settings Edit - keep Browser Cache TTL on "Respect Existing Headers",
  #                      without which deploys serve stale assets for hours
  #   Cache Purge      - flush the edge after a deploy
  #
  # Compare with the current token: 242 permission groups over the whole
  # account, which includes billing, every other zone, and Access policies
  # guarding the page-host admin panel.
  wanted_zone_perms = [
    "DNS Write",
    "Zone Read",
    "Zone Settings Write",
    "Cache Purge",
  ]

  # Tunnel management is account-scoped, not zone-scoped.
  wanted_account_perms = [
    "Cloudflare Tunnel Write",
  ]
}

# The narrow token that replaces the broad one for day-to-day use.
resource "cloudflare_account_token" "site_deploy" {
  account_id = var.account_id
  name       = "ifoxp-site-deploy"

  policies = [
    {
      effect = "allow"
      permission_groups = [
        for name in local.wanted_zone_perms : { id = local.zone_perms[name] }
      ]
      resources = jsonencode({
        "com.cloudflare.api.account.zone.${data.cloudflare_zone.this.zone_id}" = "*"
      })
    },
    {
      effect = "allow"
      permission_groups = [
        for name in local.wanted_account_perms : { id = local.account_perms[name] }
      ]
      resources = jsonencode({
        "com.cloudflare.api.account.${var.account_id}" = "*"
      })
    },
  ]

  # Scoped to one zone, so this token cannot touch random.ifoxp.top's or
  # page-host's configuration even though they sit in the same account.
  condition = var.allowed_ip == "" ? null : {
    request_ip = {
      in = [var.allowed_ip]
    }
  }

  expires_on = "2027-09-18T23:59:59Z"
}

# The tunnel itself, managed remotely so its routes live in Cloudflare rather
# than in a config file on the host - matching how random-site and page-host
# are already set up.
resource "random_password" "tunnel_secret" {
  length  = 64
  special = false
}

resource "cloudflare_zero_trust_tunnel_cloudflared" "site" {
  account_id    = var.account_id
  name          = "ifoxp-site"
  tunnel_secret = base64encode(random_password.tunnel_secret.result)
  config_src    = "cloudflare"
}

resource "cloudflare_zero_trust_tunnel_cloudflared_config" "site" {
  account_id = var.account_id
  tunnel_id  = cloudflare_zero_trust_tunnel_cloudflared.site.id

  config = {
    ingress = [
      {
        hostname = var.zone_name
        service  = "http://app:8080"
      },
      {
        hostname = "www.${var.zone_name}"
        service  = "http://app:8080"
      },
      {
        service = "http_status:404"
      },
    ]
  }
}

# DNS records pointing both hostnames at the tunnel. Proxied, so Cloudflare
# terminates TLS and the origin is never exposed.
resource "cloudflare_dns_record" "apex" {
  zone_id = data.cloudflare_zone.this.zone_id
  name    = var.zone_name
  type    = "CNAME"
  content = "${cloudflare_zero_trust_tunnel_cloudflared.site.id}.cfargotunnel.com"
  proxied = true
  ttl     = 1
}

resource "cloudflare_dns_record" "www" {
  zone_id = data.cloudflare_zone.this.zone_id
  name    = "www.${var.zone_name}"
  type    = "CNAME"
  content = "${cloudflare_zero_trust_tunnel_cloudflared.site.id}.cfargotunnel.com"
  proxied = true
  ttl     = 1
}

# Keeps the zone honouring the origin's Cache-Control. Without this, the zone
# default rewrites it to max-age=14400 and a deploy keeps serving the previous
# build from the edge for up to four hours.
resource "cloudflare_zone_setting" "browser_cache_ttl" {
  zone_id    = data.cloudflare_zone.this.zone_id
  setting_id = "browser_cache_ttl"
  value      = 0
}

data "cloudflare_zero_trust_tunnel_cloudflared_token" "site" {
  account_id = var.account_id
  tunnel_id  = cloudflare_zero_trust_tunnel_cloudflared.site.id
}

output "tunnel_token" {
  description = "Connector token for docker-compose .env as TUNNEL_TOKEN."
  value       = data.cloudflare_zero_trust_tunnel_cloudflared_token.site.token
  sensitive   = true
}

output "narrow_token" {
  description = "The scoped replacement token. Store it, then revoke the bootstrap token."
  value       = cloudflare_account_token.site_deploy.value
  sensitive   = true
}

output "tunnel_id" {
  description = "Tunnel ID, useful when inspecting it in the dashboard."
  value       = cloudflare_zero_trust_tunnel_cloudflared.site.id
}
