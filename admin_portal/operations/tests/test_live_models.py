from datetime import date

from django.db import IntegrityError, transaction
from django.test import TestCase

from admin_portal.operations.models import LiveCycle, LiveObservation


class LiveModelTests(TestCase):
    def test_one_cycle_and_one_source_scope_per_day(self):
        cycle = LiveCycle.objects.create(reset_day=date(2026, 9, 25))
        LiveObservation.objects.create(cycle=cycle, source="milestones", scope_key="public")
        with self.assertRaises(IntegrityError), transaction.atomic():
            LiveCycle.objects.create(reset_day=cycle.reset_day)
        with self.assertRaises(IntegrityError), transaction.atomic():
            LiveObservation.objects.create(cycle=cycle, source="milestones", scope_key="public")
