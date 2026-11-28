from rest_framework import serializers

from .models import Ping


class PingSerializer(serializers.ModelSerializer):
    class Meta:
        model = Ping
        fields = ["id", "message", "created_at"]
        read_only_fields = ["id", "created_at"]

    def validate_message(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("A mensagem não pode ser vazia.")
        return value


class HealthSerializer(serializers.Serializer):
    status = serializers.CharField()
