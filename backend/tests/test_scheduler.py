from backend.app.scheduler import DigestScheduler


class FakeDigestService:
    def get_refresh_interval(self, user_id: int) -> int:
        return 15

    def refresh_user(self, user_id: int) -> int:
        return 0


def test_scheduler_uses_profile_refresh_interval() -> None:
    scheduler = DigestScheduler(FakeDigestService())

    scheduler.schedule_user(42)
    job = scheduler.scheduler.get_job("digest-user-42")

    assert job is not None
    assert job.trigger.interval.total_seconds() == 15 * 60
    scheduler.shutdown()
