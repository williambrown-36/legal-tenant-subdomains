import json
import os
from dataclasses import asdict, dataclass
from datetime import date, timedelta

from src.infrai_client import InfraiClient


@dataclass(frozen=True)
class MatterIntake:
    tenant_slug: str
    matter_id: str
    signed_document_key: str
    intake_date: date
    deadline_days: int


@dataclass(frozen=True)
class MatterPlan:
    hostname: str
    matter_id: str
    follow_up_date: date
    document_request: dict[str, object]


def plan_matter(intake: MatterIntake, client: InfraiClient, zone_domain: str,
                bucket: str) -> MatterPlan:
    hostname = f"{intake.tenant_slug}.{zone_domain}"
    zone_id = client.ensure_zone(zone_domain)
    client.add_tenant_record(zone_id, intake.tenant_slug, hostname, intake.matter_id)
    document_request = client.signed_document(bucket, intake.signed_document_key, intake.matter_id)
    return MatterPlan(hostname, intake.matter_id,
                      intake.intake_date + timedelta(days=intake.deadline_days), document_request)


def main() -> None:
    intake = MatterIntake("harbor-law", "matter-1042", "signed/matter-1042.pdf", date.today(), 14)
    plan = plan_matter(intake, InfraiClient(), os.environ["INFRAI_ZONE"], os.environ["INFRAI_BUCKET"])
    print(json.dumps({**asdict(plan), "follow_up_date": plan.follow_up_date.isoformat()}, indent=2))


if __name__ == "__main__":
    main()
