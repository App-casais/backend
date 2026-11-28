from datetime import date

from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone

from apps.core.models import (Answer, Couple, CoupleMember, Level, Question, Round, RoundQuestion, Track, TrackEnrollment, User)


def make_user(email):
    return User.objects.create(email=email, password_hash="x", display_name=email[:1], birth_date=date(1990, 1, 1), terms_accepted_at=timezone.now())


def make_question(qid, position=1, active=True):
    return Question.objects.create(question_id=qid, model_id=1, level_number=1, position=position, prompt="p", option_a="a", option_b="b",
                                   option_c="c", option_d="d", theme="t", intimacy_level=1, active=active)


class ConstraintTests(TestCase):
    def assertIntegrity(self, fn):
        with self.assertRaises(IntegrityError), transaction.atomic():
            fn()

    def test_email_unique_and_lowercased(self):
        make_user("A@Example.com")
        self.assertEqual(User.objects.get().email, "a@example.com")
        self.assertIntegrity(lambda: make_user("a@example.com"))

    def test_one_active_couple_per_user(self):
        user, c1, c2 = make_user("a@x.com"), Couple.objects.create(), Couple.objects.create()
        member = CoupleMember.objects.create(couple=c1, user=user)
        self.assertIntegrity(lambda: CoupleMember.objects.create(couple=c2, user=user))
        member.left_at = timezone.now()
        member.save()
        CoupleMember.objects.create(couple=c2, user=user)
        self.assertIntegrity(lambda: CoupleMember.objects.create(couple=c2, user=user))

    def test_active_question_position_unique_but_inactive_allowed(self):
        make_question("Q1")
        self.assertIntegrity(lambda: make_question("Q2"))
        make_question("Q3", active=False)
        make_question("Q4", position=2)

    def test_level_unique_per_track(self):
        track = Track.objects.create(id=1, name="t", profile="p")
        Level.objects.create(track=track, number=1, theme="x")
        self.assertIntegrity(lambda: Level.objects.create(track=track, number=1, theme="y"))

    def test_round_unique_per_enrollment_level_and_answers(self):
        u1, u2 = make_user("a@x.com"), make_user("b@x.com")
        couple = Couple.objects.create()
        track = Track.objects.create(id=1, name="t", profile="p")
        enrollment = TrackEnrollment.objects.create(couple=couple, track=track, status="ACTIVE", proposed_by=u1)
        rnd = Round.objects.create(couple=couple, enrollment=enrollment, level_number=1, j1_user=u1, j2_user=u2)
        self.assertIntegrity(lambda: Round.objects.create(couple=couple, enrollment=enrollment, level_number=1, j1_user=u1, j2_user=u2))
        Round.objects.create(couple=couple, enrollment=enrollment, level_number=2, j1_user=u1, j2_user=u2)
        q = make_question("Q1")
        RoundQuestion.objects.create(round=rnd, question=q, content_version=1, position=1)
        self.assertIntegrity(lambda: RoundQuestion.objects.create(round=rnd, question=q, content_version=1, position=1))
        Answer.objects.create(round=rnd, user=u1, question=q, content_version=1, selected_option="A")
        self.assertIntegrity(lambda: Answer.objects.create(round=rnd, user=u1, question=q, content_version=1, selected_option="B"))
        Answer.objects.create(round=rnd, user=u2, question=q, content_version=1, selected_option="B")
