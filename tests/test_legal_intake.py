from datetime import date

from src.legal_intake import MatterIntake, MatterPlan, plan_matter


class FakeClient:
    def ensure_zone(self, domain: str) -> str:
        assert domain == "example.test"
        return "zone-7"

    def add_tenant_record(self, zone_id: str, hostname: str, target: str, request_id: str) -> None:
        assert (zone_id, hostname, target, request_id) == ("zone-7", "harbor-law", "harbor-law.example.test", "m-1")

    def signed_document(self, bucket: str, key: str, request_id: str) -> dict[str, str]:
        return {"url": "https://storage.example/signed/m-1.pdf"}


def test_matter_plan_makes_tenant_hostname_and_deadline():
    result = plan_matter(MatterIntake("harbor-law", "m-1", "signed/m-1.pdf", date(2026, 1, 2), 14), FakeClient(), "example.test", "legal-documents")
    assert result == MatterPlan("harbor-law.example.test", "m-1", date(2026, 1, 16), {"url": "https://storage.example/signed/m-1.pdf"})
