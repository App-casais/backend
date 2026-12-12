from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import OpenApiParameter, OpenApiTypes, extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from .catalog import MAX_BODY_BYTES, import_catalog, position_taken
from .errors import AppError
from .helpers import admin_only, audit, data
from .models import AuditLog, CatalogImport, Question

TAGS = ["admin-catalog"]
PAGING = [OpenApiParameter("limit", int), OpenApiParameter("cursor", str)]


def paginate(request, queryset, serialize):
    """Paginação simples `?limit&cursor` (cursor = deslocamento opaco) -> {items, next_cursor}."""
    try:
        limit = min(max(int(request.query_params.get("limit", 20)), 1), 100)
        offset = max(int(request.query_params.get("cursor") or 0), 0)
    except ValueError as exc:
        raise AppError("validation_error", "Invalid pagination parameters.", 400) from exc
    rows = list(queryset[offset:offset + limit + 1])
    return Response({"items": [serialize(r) for r in rows[:limit]], "next_cursor": str(offset + limit) if len(rows) > limit else None})


def _import_summary(rec):
    return {"id": str(rec.id), "status": rec.status, "created": rec.created_count, "updated": rec.updated_count,
            "unchanged": rec.unchanged_count, "error_count": len(rec.errors), "admin_id": str(rec.admin_id),
            "file_hash": rec.file_hash, "created_at": rec.created_at}


def _question(q):
    return {"question_id": q.question_id, "model_id": q.model_id, "level_number": q.level_number, "round_number": q.round_number, "position": q.position,
            "theme": q.theme, "intimacy_level": q.intimacy_level, "content_version": q.content_version, "active": q.active}


class CatalogImportView(APIView):
    @extend_schema(tags=TAGS, parameters=[OpenApiParameter("dry_run", bool)], request=OpenApiTypes.OBJECT, responses=OpenApiTypes.OBJECT)
    def post(self, request):
        admin = admin_only(request)
        if int(request.META.get("CONTENT_LENGTH") or 0) > MAX_BODY_BYTES:
            raise AppError("payload_too_large", "Body must be at most 1 MB.", 413)
        dry_run = request.query_params.get("dry_run", "false").lower() == "true"
        record, taken = import_catalog(request.data, admin, dry_run)
        audit(admin, "catalog.dry_run" if dry_run else "catalog.import", record,
              {"status": record.status, "created": record.created_count, "updated": record.updated_count,
               "unchanged": record.unchanged_count, "errors": len(record.errors)})
        if taken:
            raise AppError("position_taken", "An active question already uses this position.", 409,
                           {"import_id": str(record.id), "errors": record.errors})
        return Response({"import_id": str(record.id), "status": record.status, "created": record.created_count,
                         "updated": record.updated_count, "unchanged": record.unchanged_count, "errors": record.errors})


class CatalogImportListView(APIView):
    @extend_schema(tags=TAGS, operation_id="admin_catalog_imports_list", parameters=PAGING, responses=OpenApiTypes.OBJECT)
    def get(self, request):
        admin_only(request)
        return paginate(request, CatalogImport.objects.order_by("-created_at", "-id"), _import_summary)


class CatalogImportDetailView(APIView):
    @extend_schema(tags=TAGS, operation_id="admin_catalog_imports_detail", responses=OpenApiTypes.OBJECT)
    def get(self, request, import_id):
        admin_only(request)
        rec = get_object_or_404(CatalogImport, id=import_id)
        return Response({**_import_summary(rec), "payload": rec.payload, "errors": rec.errors})


class CatalogQuestionListView(APIView):
    @extend_schema(tags=TAGS, parameters=[OpenApiParameter("model_id", int), OpenApiParameter("level_number", int),
                                          OpenApiParameter("active", bool), *PAGING], responses=OpenApiTypes.OBJECT)
    def get(self, request):
        admin_only(request)
        params, filters = request.query_params, {}
        try:
            for name in ("model_id", "level_number"):
                if name in params:
                    filters[name] = int(params[name])
        except ValueError as exc:
            raise AppError("validation_error", "Invalid filter.", 400) from exc
        if "active" in params:
            filters["active"] = params["active"].lower() == "true"
        queryset = Question.objects.filter(**filters).order_by("model_id", "level_number", "round_number", "position", "question_id")
        return paginate(request, queryset, _question)


class CatalogQuestionDetailView(APIView):
    @extend_schema(tags=TAGS, request=OpenApiTypes.OBJECT, responses=OpenApiTypes.OBJECT)
    def patch(self, request, question_id):
        admin = admin_only(request)
        active = data(request).get("active")
        if not isinstance(active, bool):
            raise AppError("validation_error", "active must be a boolean.", 400)
        with transaction.atomic():
            question = get_object_or_404(Question.objects.select_for_update(), pk=question_id)
            if active and position_taken(question.model_id, question.level_number, question.round_number, question.position, question.pk):
                raise AppError("position_taken", "An active question already uses this position.", 409)
            question.active = active
            try:
                question.save(update_fields=["active"])
            except IntegrityError as exc:
                raise AppError("position_taken", "An active question already uses this position.", 409) from exc
            audit(admin, "catalog.question_activate" if active else "catalog.question_deactivate", question)
        return Response(_question(question))


class AuditLogView(APIView):
    @extend_schema(tags=TAGS, parameters=PAGING, responses=OpenApiTypes.OBJECT)
    def get(self, request):
        admin_only(request)
        return paginate(request, AuditLog.objects.order_by("-created_at", "-id"), lambda a: {
            "id": str(a.id), "actor_id": str(a.actor_id) if a.actor_id else None, "action": a.action,
            "target_type": a.target_type, "target_id": a.target_id, "meta": a.meta, "created_at": a.created_at})
