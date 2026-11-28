"""Notificações push discretas.

Ponto de extensão: aponte `settings.PUSH_SENDER` para o caminho pontilhado de uma subclasse
de `PushSender` (ex.: um sender FCM). O padrão apenas registra o id do dispositivo em log.
O payload NUNCA inclui tema, pergunta, resposta, palpite, placar, nível ou nome.
"""
import logging

from django.conf import settings
from django.utils.module_loading import import_string

from .models import Device

logger = logging.getLogger(__name__)

PENDING_STEP_PAYLOAD = {"title": "Tem novidade para você", "body": "Tem uma etapa esperando por você.", "data": {"type": "pending_step"}}


class PushSender:
    def send(self, device, payload):
        raise NotImplementedError


class LogSender(PushSender):
    """Sender padrão: não envia nada; registra só o id do dispositivo."""

    def send(self, device, payload):
        logger.info("push (noop) device=%s", device.id)


def get_sender():
    path = getattr(settings, "PUSH_SENDER", None)
    return import_string(path)() if path else LogSender()


def notify_pending_step(user):
    """Avisa os dispositivos do usuário; falhas não propagam. Devolve quantos envios deram certo."""
    sender, sent = get_sender(), 0
    for device in Device.objects.filter(user=user):
        try:
            sender.send(device, {**PENDING_STEP_PAYLOAD, "data": dict(PENDING_STEP_PAYLOAD["data"])})
            sent += 1
        except Exception:  # noqa: BLE001 - envio nunca derruba a requisição; sem conteúdo no log
            logger.warning("push failed device=%s", device.id)
    return sent
