import uuid

from django.db import models
from django.db.models import Q
from django.utils import timezone


class BaseModel(models.Model):
    """Base abstracta com identificador público e datas em UTC."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Ping(BaseModel):
    message = models.CharField(max_length=140)
    class Meta:
        ordering = ["-created_at"]
    def __str__(self):
        return self.message


class User(BaseModel):
    class Role(models.TextChoices):
        USER = "user", "User"
        ADMIN = "admin", "Admin"
    email = models.EmailField(unique=True)
    password_hash = models.CharField(max_length=255)
    display_name = models.CharField(max_length=120)
    birth_date = models.DateField()
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.USER)
    terms_accepted_at = models.DateTimeField()
    deleted_at = models.DateTimeField(null=True, blank=True)
    class Meta:
        db_table = "users"
    def save(self, *args, **kwargs):
        self.email = self.email.lower().strip()
        super().save(*args, **kwargs)


class RefreshToken(BaseModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="refresh_tokens")
    token_hash = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    revoked_at = models.DateTimeField(null=True, blank=True)
    replaced_by = models.UUIDField(null=True, blank=True)
    class Meta:
        db_table = "refresh_tokens"
        indexes = [models.Index(fields=["user", "expires_at"])]


class Device(BaseModel):
    class Platform(models.TextChoices):
        IOS = "ios", "iOS"
        ANDROID = "android", "Android"
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="devices")
    push_token = models.CharField(max_length=512)
    platform = models.CharField(max_length=10, choices=Platform.choices)
    last_seen_at = models.DateTimeField(default=timezone.now)
    class Meta:
        db_table = "devices"
        constraints = [models.UniqueConstraint(fields=["user", "push_token"], name="unique_user_push_token")]


class Couple(BaseModel):
    linked_at = models.DateTimeField(default=timezone.now)
    unlinked_at = models.DateTimeField(null=True, blank=True)
    purge_after = models.DateTimeField(null=True, blank=True)
    class Meta:
        db_table = "couples"


class CoupleMember(BaseModel):
    couple = models.ForeignKey(Couple, on_delete=models.CASCADE, related_name="members")
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="couple_memberships")
    left_at = models.DateTimeField(null=True, blank=True)
    class Meta:
        db_table = "couple_members"
        constraints = [models.UniqueConstraint(fields=["couple", "user"], name="unique_couple_member"), models.UniqueConstraint(fields=["user"], condition=Q(left_at__isnull=True), name="one_active_couple_per_user")]


class CoupleInvite(BaseModel):
    code_hash = models.CharField(max_length=64, unique=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name="created_invites")
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)
    used_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="used_invites")
    cancelled_at = models.DateTimeField(null=True, blank=True)
    class Meta:
        db_table = "couple_invites"


class Track(models.Model):
    id = models.PositiveSmallIntegerField(primary_key=True)
    name = models.CharField(max_length=120)
    profile = models.CharField(max_length=200)
    class Meta:
        db_table = "tracks"


class Level(models.Model):
    track = models.ForeignKey(Track, on_delete=models.CASCADE, related_name="levels")
    number = models.PositiveSmallIntegerField()
    theme = models.CharField(max_length=120)
    class Meta:
        db_table = "levels"
        constraints = [models.UniqueConstraint(fields=["track", "number"], name="unique_track_level")]
        ordering = ["track_id", "number"]


class Question(models.Model):
    question_id = models.CharField(primary_key=True, max_length=32)
    model_id = models.PositiveSmallIntegerField()
    level_number = models.PositiveSmallIntegerField()
    round_number = models.PositiveSmallIntegerField(default=1)  # 1ª ou 2ª tentativa do nível
    position = models.PositiveSmallIntegerField()
    prompt = models.CharField(max_length=400)
    option_a = models.CharField(max_length=200)
    option_b = models.CharField(max_length=200)
    option_c = models.CharField(max_length=200)
    option_d = models.CharField(max_length=200)
    theme = models.CharField(max_length=120)
    intimacy_level = models.PositiveSmallIntegerField()
    content_version = models.PositiveIntegerField(default=1)
    active = models.BooleanField(default=True)
    class Meta:
        db_table = "questions"
        constraints = [models.UniqueConstraint(fields=["model_id", "level_number", "round_number", "position"], condition=Q(active=True), name="unique_active_question_position")]
        indexes = [models.Index(fields=["model_id", "level_number", "active"])]
    @property
    def options(self):
        return {"A": self.option_a, "B": self.option_b, "C": self.option_c, "D": self.option_d}


class QuestionVersion(BaseModel):
    question = models.ForeignKey(Question, on_delete=models.PROTECT, related_name="versions")
    content_version = models.PositiveIntegerField()
    snapshot = models.JSONField()
    class Meta:
        db_table = "question_versions"
        constraints = [models.UniqueConstraint(fields=["question", "content_version"], name="unique_question_version")]


class CatalogImport(BaseModel):
    class Status(models.TextChoices):
        DRY_RUN = "DRY_RUN", "Dry run"
        APPLIED = "APPLIED", "Applied"
        REJECTED = "REJECTED", "Rejected"
    admin = models.ForeignKey(User, on_delete=models.PROTECT, related_name="catalog_imports")
    file_hash = models.CharField(max_length=64)
    payload = models.JSONField()
    status = models.CharField(max_length=12, choices=Status.choices)
    created_count = models.PositiveIntegerField(default=0)
    updated_count = models.PositiveIntegerField(default=0)
    unchanged_count = models.PositiveIntegerField(default=0)
    errors = models.JSONField(default=list)
    class Meta:
        db_table = "catalog_imports"


class TrackEnrollment(BaseModel):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        ACTIVE = "ACTIVE", "Active"
        ARCHIVED = "ARCHIVED", "Archived"
        COMPLETED = "COMPLETED", "Completed"
    couple = models.ForeignKey(Couple, on_delete=models.CASCADE, related_name="enrollments")
    track = models.ForeignKey(Track, on_delete=models.PROTECT)
    status = models.CharField(max_length=12, choices=Status.choices)
    proposed_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name="proposed_enrollments")
    accepted_by_user_ids = models.JSONField(default=list)
    archived_at = models.DateTimeField(null=True, blank=True)
    class Meta:
        db_table = "track_enrollments"
        indexes = [models.Index(fields=["couple", "status"])]


class Round(BaseModel):
    class State(models.TextChoices):
        RESPOSTAS_J1 = "RESPOSTAS_J1", "Answers J1"
        PALPITE_J2 = "PALPITE_J2", "Guesses J2"
        RESPOSTAS_J2 = "RESPOSTAS_J2", "Answers J2"
        PALPITE_J1 = "PALPITE_J1", "Guesses J1"
        REVELACAO = "REVELACAO", "Reveal"
        PREMIACAO = "PREMIACAO", "Reward"
        CONCLUIDO = "CONCLUIDO", "Done"
    couple = models.ForeignKey(Couple, on_delete=models.CASCADE, related_name="rounds")
    enrollment = models.ForeignKey(TrackEnrollment, on_delete=models.PROTECT, related_name="rounds")
    level_number = models.PositiveSmallIntegerField()
    round_number = models.PositiveSmallIntegerField(default=1)  # cada nível pode ser jogado até 2 vezes
    state = models.CharField(max_length=16, choices=State.choices, default=State.RESPOSTAS_J1)
    j1_user = models.ForeignKey(User, on_delete=models.PROTECT, related_name="rounds_as_j1")
    j2_user = models.ForeignKey(User, on_delete=models.PROTECT, related_name="rounds_as_j2")
    closed_at = models.DateTimeField(null=True, blank=True)
    class Meta:
        db_table = "rounds"
        constraints = [models.UniqueConstraint(fields=["enrollment", "level_number", "round_number"], name="unique_round_per_enrollment_level")]
        indexes = [models.Index(fields=["couple", "state"])]


class ReplayRequest(BaseModel):
    """Pedido para jogar o nível pela 2ª vez. Só vira rodada 2 quando o parceiro também aceita."""
    enrollment = models.ForeignKey(TrackEnrollment, on_delete=models.CASCADE, related_name="replay_requests")
    level_number = models.PositiveSmallIntegerField()
    requested_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name="replay_requests")
    accepted_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.CASCADE, related_name="+")
    accepted_at = models.DateTimeField(null=True, blank=True)
    class Meta:
        db_table = "replay_requests"
        constraints = [models.UniqueConstraint(fields=["enrollment", "level_number"], name="unique_replay_request")]


class RoundQuestion(BaseModel):
    round = models.ForeignKey(Round, on_delete=models.CASCADE, related_name="round_questions")
    question = models.ForeignKey(Question, on_delete=models.PROTECT)
    content_version = models.PositiveIntegerField()
    position = models.PositiveSmallIntegerField()
    snapshot = models.JSONField(default=dict)
    class Meta:
        db_table = "round_questions"
        constraints = [models.UniqueConstraint(fields=["round", "position"], name="unique_round_question_position")]


class Answer(BaseModel):
    class Option(models.TextChoices):
        A = "A", "A"
        B = "B", "B"
        C = "C", "C"
        D = "D", "D"
    round = models.ForeignKey(Round, on_delete=models.CASCADE, related_name="answers")
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="answers")
    question = models.ForeignKey(Question, on_delete=models.PROTECT)
    content_version = models.PositiveIntegerField()
    selected_option = models.CharField(max_length=1, choices=Option.choices)
    needs_context = models.BooleanField(default=False)
    submitted_at = models.DateTimeField(null=True, blank=True)
    withdrawn_at = models.DateTimeField(null=True, blank=True)
    class Meta:
        db_table = "answers"
        constraints = [models.UniqueConstraint(fields=["round", "user", "question"], name="unique_round_user_answer")]


class Guess(BaseModel):
    round = models.ForeignKey(Round, on_delete=models.CASCADE, related_name="guesses")
    guesser_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="guesses")
    question = models.ForeignKey(Question, on_delete=models.PROTECT)
    guessed_option = models.CharField(max_length=1, choices=Answer.Option.choices)
    submitted_at = models.DateTimeField(null=True, blank=True)
    class Meta:
        db_table = "guesses"
        constraints = [models.UniqueConstraint(fields=["round", "guesser_user", "question"], name="unique_round_user_guess")]


class Comment(BaseModel):
    answer = models.OneToOneField(Answer, on_delete=models.CASCADE, related_name="comment")
    body_encrypted = models.BinaryField()
    share_with_partner = models.BooleanField(default=False)
    class Meta:
        db_table = "comments"


class Reflection(BaseModel):
    class Mark(models.TextChoices):
        KNEW_IT = "KNEW_IT", "Knew it"
        SURPRISED = "SURPRISED", "Surprised"
        WANT_TO_TALK = "WANT_TO_TALK", "Want to talk"
        NOT_NOW = "NOT_NOW", "Not now"
    round = models.ForeignKey(Round, on_delete=models.CASCADE, related_name="reflections")
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    question = models.ForeignKey(Question, on_delete=models.PROTECT)
    mark = models.CharField(max_length=16, choices=Mark.choices)
    class Meta:
        db_table = "reflections"
        constraints = [models.UniqueConstraint(fields=["round", "user", "question"], name="unique_reflection")]


class RoundResult(models.Model):
    class Winner(models.TextChoices):
        J1 = "J1", "J1"
        J2 = "J2", "J2"
        TIE = "TIE", "Tie"
    round = models.OneToOneField(Round, on_delete=models.CASCADE, primary_key=True, related_name="result")
    score_j1 = models.PositiveSmallIntegerField()
    score_j2 = models.PositiveSmallIntegerField()
    winner = models.CharField(max_length=3, choices=Winner.choices)
    computed_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        db_table = "round_results"


class RevealSeen(BaseModel):
    round = models.ForeignKey(Round, on_delete=models.CASCADE, related_name="reveal_seens")
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    seen_at = models.DateTimeField(default=timezone.now)
    class Meta:
        db_table = "reveal_seen"
        constraints = [models.UniqueConstraint(fields=["round", "user"], name="unique_reveal_seen")]


class RewardSuggestion(BaseModel):
    """Sugestão de prêmio do catálogo (seed_data/catalogo_premiacoes.json): 4 por fase de cada nível."""
    code = models.CharField(max_length=32, unique=True, null=True)  # ex.: M1-F01-P1
    track = models.ForeignKey(Track, null=True, on_delete=models.CASCADE, related_name="reward_suggestions")  # nível
    level_number = models.PositiveSmallIntegerField(null=True)  # fase (1..10)
    position = models.PositiveSmallIntegerField(default=1)
    title = models.CharField(max_length=120)
    description = models.CharField(max_length=255, blank=True, default="")
    class Meta:
        db_table = "reward_suggestions"
        ordering = ["track_id", "level_number", "position"]


class CoupleReward(BaseModel):
    class Status(models.TextChoices):
        PROPOSED = "PROPOSED", "Proposed"
        ACCEPTED = "ACCEPTED", "Accepted"
        REMOVED = "REMOVED", "Removed"
    couple = models.ForeignKey(Couple, on_delete=models.CASCADE, related_name="rewards")
    title = models.CharField(max_length=120)
    proposed_by = models.ForeignKey(User, on_delete=models.PROTECT)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PROPOSED)
    accepted_by_user_ids = models.JSONField(default=list)
    level_number = models.PositiveSmallIntegerField(null=True)  # fase (1..10) do prêmio
    track = models.ForeignKey(Track, null=True, on_delete=models.PROTECT, related_name="+")  # nível (trilha) do prêmio: fase 1 do nível 1 ≠ fase 1 do nível 3
    class Meta:
        db_table = "couple_rewards"


class RewardChoice(BaseModel):
    round = models.OneToOneField(Round, on_delete=models.CASCADE, related_name="reward_choice")
    couple_reward = models.ForeignKey(CoupleReward, on_delete=models.PROTECT)
    proposed_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name="proposed_reward_choices")
    confirmed_by = models.ForeignKey(User, on_delete=models.PROTECT, null=True, blank=True, related_name="confirmed_reward_choices")
    chosen_at = models.DateTimeField(null=True, blank=True)
    class Meta:
        db_table = "reward_choices"


class ConnectionReport(BaseModel):
    couple = models.ForeignKey(Couple, on_delete=models.CASCADE, related_name="reports")
    track = models.ForeignKey(Track, on_delete=models.PROTECT)
    data = models.JSONField()
    generated_at = models.DateTimeField(auto_now=True)
    class Meta:
        db_table = "connection_reports"
        constraints = [models.UniqueConstraint(fields=["couple", "track"], name="unique_connection_report")]


class AuditLog(BaseModel):
    actor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    action = models.CharField(max_length=120)
    target_type = models.CharField(max_length=80)
    target_id = models.CharField(max_length=64)
    meta = models.JSONField(default=dict)
    class Meta:
        db_table = "audit_log"
        indexes = [models.Index(fields=["action", "created_at"])]


class MetricEvent(models.Model):
    event = models.CharField(max_length=64)
    track_id = models.PositiveSmallIntegerField(null=True, blank=True)
    level_number = models.PositiveSmallIntegerField(null=True, blank=True)
    day = models.DateField()
    count = models.PositiveIntegerField(default=0)
    class Meta:
        db_table = "metrics_events"
        constraints = [models.UniqueConstraint(fields=["event", "track_id", "level_number", "day"], name="unique_metric_bucket")]
