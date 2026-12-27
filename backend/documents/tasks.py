"""Celery tasks for document ingestion and deferred vision review."""

from __future__ import annotations

from celery import shared_task

from .ingestion import process_ingestion, process_vision


@shared_task(name="documents.tasks.run_ingestion_job", bind=True, max_retries=0)
def run_ingestion_job(self, job_id: int):
    return process_ingestion(job_id)


@shared_task(name="documents.tasks.resume_vision", bind=True, max_retries=0)
def resume_vision(
    self, job_id: int, run_id: int, approved: bool, reservation_id: int | None = None
):
    reservation = None
    if reservation_id:
        from billing.models import CreditReservation

        reservation = CreditReservation.objects.filter(pk=reservation_id).first()
    return process_vision(job_id, run_id, approved, reservation=reservation)
