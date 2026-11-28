import uuid

from django.db import models


class BaseModel(models.Model):
    """Base abstrata: UUID público + timestamps."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Ping(BaseModel):
    """Registro simples usado pela API de teste inicial."""

    message = models.CharField(max_length=140)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.message
