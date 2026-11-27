import time

from django.core.management.base import BaseCommand, CommandError

from core.ai_service import AIQuotaExceeded
from core.execution import execute_task, ready_tasks


class Command(BaseCommand):
    help = "Run the next eligible AI task every five minutes."

    def add_arguments(self, parser):
        parser.add_argument("--enable", action="store_true", help="Enable live AI execution.")
        parser.add_argument("--once", action="store_true", help="Check the queue once.")

    def handle(self, *args, **options):
        if not options["enable"]:
            raise CommandError("Pass --enable to authorize live AI and GitHub calls.")

        while True:
            started = time.monotonic()
            task = ready_tasks().first()
            if task:
                try:
                    execute_task(task.technical_plan.problem, task, self.notify)
                except AIQuotaExceeded as error:
                    raise CommandError(str(error)) from error
            if options["once"]:
                return
            time.sleep(max(0, 300 - (time.monotonic() - started)))

    def notify(self, level, message):
        stream = self.stderr if level == "error" else self.stdout
        stream.write(message)
