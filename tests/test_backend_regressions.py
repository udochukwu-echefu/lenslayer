from datetime import timedelta
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from docx import Document
from fastapi import HTTPException
from pypdf import PdfReader
from sqlalchemy import select

from backend.app import worker
from backend.app.config import Settings
from backend.app.database import Database
from backend.app.identity_provider import delete_identity
from backend.app.malware import scan_upload
from backend.app.models import (
    ApprovalRequest, Contract, ContractReview, EmailDelivery, IntegrationImport, LifecycleItem,
    Membership, Notification, Organization, PlatformAuditEvent, ProcessingJob, User,
    WebhookDelivery, WebhookSubscription, WorkflowTask, utcnow,
)
from backend.app.redline import build_redline
from backend.app.report_exports import build_pdf_report
from backend.app.services import PlatformService


class DocumentTests(unittest.TestCase):
    def test_redline_matches_distinct_clauses_after_blank_paragraph(self):
        document = Document()
        document.add_paragraph()
        clauses = ["Give thirty days notice.", "Invoices are due on receipt."]
        for clause in clauses:
            document.add_paragraph(clause)
        source = BytesIO()
        document.save(source)
        result, _ = build_redline(source.getvalue(), [
            {"quote": clause, "suggested_language": f"Change {i}"} for i, clause in enumerate(clauses)
        ])
        paragraphs = Document(BytesIO(result)).paragraphs
        self.assertNotIn("w:ins ", paragraphs[0]._p.xml)
        for i, clause in enumerate(clauses):
            self.assertIn(clause, paragraphs[i + 1]._p.xml)
            self.assertIn(f"Change {i}", paragraphs[i + 1]._p.xml)

    def test_pdf_renders_literal_markup(self):
        report = build_pdf_report({"title": "<b>Title</b>"}, "file.pdf", {}, "Unclosed <i> note")
        page = PdfReader(BytesIO(report)).pages[0].extract_text()
        self.assertIn("<b>Title</b>", page)
        self.assertIn("Unclosed <i> note", page)

    def test_empty_pdf_has_no_evidence_after_failed_ocr(self):
        from backend.app.document_intelligence.extraction import parse_document
        from pypdf import PdfWriter

        with TemporaryDirectory() as temp, patch("pdf2image.convert_from_path", side_effect=RuntimeError):
            path = Path(temp) / "empty.pdf"
            writer = PdfWriter()
            writer.add_blank_page(100, 100)
            writer.write(str(path))
            text, chunks, quality = parse_document(str(path))
            self.assertEqual((text, chunks, quality["characters"]), ("", [], 0))

    def test_mixed_case_configuration_guards(self):
        settings = Settings(_env_file=None, environment="test", auth_mode="LOCAL",
                            auth0_management_domain="test.invalid", auth0_management_client_id="id",
                            auth0_management_client_secret="synthetic")
        with patch("backend.app.identity_provider.httpx.Client") as client:
            self.assertFalse(delete_identity(settings, "local-user"))
            client.assert_not_called()
        settings = settings.model_copy(update={"environment": "Staging", "malware_scan_backend": "disabled"})
        with self.assertRaises(HTTPException) as error:
            scan_upload(settings, "file.txt", b"text")
        self.assertEqual(error.exception.status_code, 503)


class TransactionTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.settings = Settings(_env_file=None, environment="test",
            database_url=f"sqlite:///{temp.name}/test.db", email_backend="resend",
            resend_api_key="synthetic", resend_from_email="test@example.test", malware_scan_backend="signature")
        self.db = Database(self.settings)
        self.addCleanup(self.db.dispose)
        self.db.create_schema()
        self.session = self.db.session_factory()
        self.addCleanup(self.session.close)
        self.user = User(id="u", external_subject="test", email="test@example.test")
        self.session.add_all([self.user, Organization(id="o", slug="org", name="Org"),
                              Membership(id="m", user_id="u", organization_id="o", role="owner")])
        self.session.commit()
        self.service = PlatformService(self.session, self.settings, Mock())

    def ingest(self):
        return self.service.create_imported_contract("o", self.user, provider="public_api", source_type="file",
            original_name="contract.txt", content_type="text/plain", data=b"Agreement", title="")

    def test_import_failure_rolls_back_review_and_upload(self):
        with patch.object(self.service, "_notify_import", side_effect=RuntimeError("box unavailable")):
            with self.assertRaisesRegex(RuntimeError, "box unavailable"):
                self.ingest()
        self.service.object_store.put.assert_not_called()
        for model in (Contract, IntegrationImport, ProcessingJob, PlatformAuditEvent):
            self.assertIsNone(self.session.scalar(select(model.id)))

    def test_import_audit_and_passport_totals(self):
        record, contract, _, _ = self.ingest()
        audit = self.session.scalar(select(PlatformAuditEvent).where(PlatformAuditEvent.action == "integration.import_created"))
        self.assertEqual(json.loads(audit.detail_json)["import_id"], record.id)
        contract.status = "ready"
        self.session.add(ContractReview(organization_id="o", contract_id=contract.id,
            analysis_json=json.dumps({"risk_assessment": [{"risk_level": "high"}] * 4})))
        self.session.commit()
        passport = self.service.deal_passport("o", contract.id, self.user)
        self.assertEqual(len(passport.top_risks), 3)
        self.assertIn("4 high-priority", passport.readiness_reasons[0])

    def test_duplicate_connection_is_a_conflict(self):
        payload = {"provider": "google_drive", "display_name": "Drive"}
        self.service.create_integration_connection("o", self.user, payload)
        with self.assertRaises(HTTPException) as error:
            self.service.create_integration_connection("o", self.user, payload)
        self.assertEqual(error.exception.status_code, 409)

    def test_mark_all_is_scoped_and_unpaginated(self):
        self.session.add_all(Notification(organization_id=org, user_id=user, kind="review", title="Review", message="Ready")
            for org, user in [("o", "u")] * 101 + [("other", "u"), ("o", "other")])
        self.session.commit()
        self.service.mark_all_notifications_read("o", self.user)
        unread = select(Notification.organization_id, Notification.user_id).where(Notification.read_at.is_(None))
        self.assertCountEqual(self.session.execute(unread).all(), [("other", "u"), ("o", "other")])

    def test_expired_final_delivery_leases_are_closed_without_resending(self):
        old = utcnow() - timedelta(days=1)
        email = EmailDelivery(organization_id="o", kind="review", recipient=self.user.email, subject="Ready",
            text_body="", html_body="", status="sending", attempts=self.settings.email_max_attempts, updated_at=old)
        subscription = WebhookSubscription(id="w", organization_id="o", created_by_user_id="u",
            target_url="https://test.invalid", signing_secret_hash="synthetic")
        webhook = WebhookDelivery(organization_id="o", subscription=subscription, event_type="contract.created",
            status="sending", attempts=worker.WEBHOOK_MAX_ATTEMPTS, updated_at=old)
        self.session.add_all([email, webhook])
        self.session.commit()
        self.assertIsNone(worker.claim_next_email(self.db, self.settings))
        self.assertIsNone(worker.claim_next_webhook(self.db))
        for delivery in (email, webhook):
            self.session.refresh(delivery)
            self.assertEqual((delivery.status, delivery.last_error), ("failed", "delivery_outcome_unknown"))

    def test_stale_approval_cannot_overwrite_winning_decision(self):
        _, contract, _, _ = self.ingest()
        approval = ApprovalRequest(organization_id="o", contract_id=contract.id, requested_by_user_id="u", title="Review")
        self.session.add(approval)
        self.session.commit()
        with self.db.session_factory() as other:
            PlatformService(other, self.settings, Mock()).resolve_approval_request("o", contract.id,
                approval.id, self.user, {"status": "approved", "resolution_note": ""})
        with self.assertRaises(HTTPException) as error:
            self.service.resolve_approval_request("o", contract.id, approval.id, self.user,
                {"status": "changes_requested", "resolution_note": ""})
        self.assertEqual(error.exception.status_code, 409)
        self.session.rollback()
        self.assertEqual(approval.status, "approved")

    def test_replaying_task_completion_keeps_original_date(self):
        old = utcnow() - timedelta(days=60)
        task = WorkflowTask(organization_id="o", created_by_user_id="u", title="Review", status="done", completed_at=old)
        self.session.add(task)
        self.session.commit()
        self.service.update_task("o", task.id, self.user, {"status": "done"})
        self.assertEqual(task.completed_at.date(), old.date())

    def test_completed_recurrence_cannot_restart_the_chain(self):
        _, contract, _, _ = self.ingest()
        item = LifecycleItem(organization_id="o", contract_id=contract.id, created_by_user_id="u",
            title="Payment", kind="payment", recurrence="monthly", due_at=utcnow())
        self.session.add(item)
        self.session.commit()
        self.service.update_lifecycle_item("o", item.id, self.user, {"status": "completed"})
        with self.assertRaises(HTTPException) as error:
            self.service.update_lifecycle_item("o", item.id, self.user, {"status": "active", "recurrence": "none"})
        self.assertEqual(error.exception.status_code, 409)
