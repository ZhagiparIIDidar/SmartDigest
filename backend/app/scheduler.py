from apscheduler.schedulers.background import BackgroundScheduler


class DigestScheduler:
    def __init__(self, digest_service) -> None:
        self.digest_service = digest_service
        self.scheduler = BackgroundScheduler()

    def schedule_user(self, user_id: int) -> None:
        minutes = self.digest_service.get_refresh_interval(user_id)
        self.scheduler.add_job(
            self.digest_service.refresh_user,
            trigger="interval",
            minutes=minutes,
            args=[user_id],
            id=f"digest-user-{user_id}",
            replace_existing=True,
        )

    def start(self) -> None:
        if not self.scheduler.running:
            self.scheduler.start()

    def shutdown(self) -> None:
        if self.scheduler.running:
            self.scheduler.shutdown(wait=False)
