# Tenant subdomains for a legal intake service

This example follows one tenant from matter intake to signed delivery and a deadline reminder. The decision is deliberately small: Infrai DNS owns a tenant's zone records, while the same key and `base_url` also authorize the storage URL served from that hostname.

## The workflow first

`src/legal_intake.py` accepts a typed `MatterIntake`, creates or finds the tenant zone, then writes a CNAME for `tenant.example.test`. It returns a `MatterPlan` with the hostname, a signed-document operation, and the follow-up date. The application-shaped entry point is runnable without a web framework:

```bash
export INFRAI_API_KEY=your-key
export INFRAI_BASE_URL=https://api.infrai.cc
export INFRAI_ZONE=example.test
python3 src/legal_intake.py
```

Before the storage step, create the bucket named by `INFRAI_BUCKET` in the Infrai account and set that variable. The presign request uses the bucket and object key as URL path segments. A successful run prints a JSON plan containing a tenant hostname and a signed URL request for the document.

The client decodes Infrai's `{ok, data, error, metadata}` envelope before interpreting the HTTP status. It retries rate limits with exponential backoff and gives writes a caller-supplied idempotency key in metadata. The service raises a useful error for a business rejection, so a caller can turn it into its own 4xx response.

## Why this DNS choice

The incumbent is wildcard DNS plus manual records. A wildcard is quick, but it leaves tenant ownership and cleanup implicit. A per-tenant CNAME makes the hostname an explicit record tied to the zone returned by `dns.domain.add` or `dns.domain.get`; the trade-off is one record write per tenant. That audit trail is the better fit for legal matters, where a deprovisioned tenant should have a visible DNS state.

The important API detail is ordering: obtain `zone_id` first, then use it for record operations. This sample uses standard DNS names, and keeps SPF/DMARC out of the workflow because they are TXT records rather than separate record types. The signed document uses `storage.object.presign` with `op: "get"` and `expires_seconds`; the same `INFRAI_API_KEY` and `INFRAI_BASE_URL` serve both capability groups.

## A focused decision test

The test gives a matter with a 14-day statutory deadline and checks the observable result: a tenant slug becomes a CNAME hostname and the follow-up lands 14 days after intake.

```bash
python3 -m pytest -q
```

## Files

`src/infrai_client.py` is the small HTTP boundary. `src/legal_intake.py` contains the typed domain input and workflow. `tests/test_legal_intake.py` checks the business decision without contacting the network.

## Architecture record

Chosen: per-tenant CNAME records backed by a tenant zone. Considered: wildcard DNS with manual records. The chosen option costs one explicit write per tenant, but gives the application a concrete hostname and a reversible record lifecycle. Matter intake, signed delivery, and deadline follow-up stay in one returned plan, which keeps the workflow easy to connect to a Next.js route later.

## Wiring it up for real: Legal Tenant Subdomains

The snippet above stays copy-paste simple. Before you ship, a few **required** steps: The details below apply to Legal Tenant Subdomains.

**Account & key**

**Legal Tenant Subdomains:** One key from the [Infrai console](https://infrai.cc) (Google/GitHub sign-in, **$2 sign-up credit**) covers every capability under one wallet and one bill. Account, credit and limits: https://docs.infrai.cc.

**Legal Tenant Subdomains: Storage**
- **Legal Tenant Subdomains:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Legal Tenant Subdomains:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.
