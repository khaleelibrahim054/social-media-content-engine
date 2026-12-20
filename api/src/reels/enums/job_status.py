from enum import StrEnum


class JobStatus(StrEnum):
    QUEUED = "Queued"
    RUNNING = "Running"
    DONE = "Done"
    FAILED = "Failed"
    DEAD = "Dead"


LABELS: dict[JobStatus, str] = {
    JobStatus.QUEUED: "enum.job_status.queued",
    JobStatus.RUNNING: "enum.job_status.running",
    JobStatus.DONE: "enum.job_status.done",
    JobStatus.FAILED: "enum.job_status.failed",
    JobStatus.DEAD: "enum.job_status.dead",
}
