"""Workflow state enum for report processing jobs."""

from enum import Enum


class WorkflowState(str, Enum):
    RECEIVED = "RECEIVED"
    EXTRACTING = "EXTRACTING"
    NORMALIZING = "NORMALIZING"
    VALIDATING = "VALIDATING"
    ANALYZING = "ANALYZING"
    REQUIRES_REVIEW = "REQUIRES_REVIEW"
    APPROVED = "APPROVED"
    REPORT_READY = "REPORT_READY"
    FAILED = "FAILED"
