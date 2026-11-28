from django.urls import path

from . import views_catalog as v

urlpatterns = [
    path("admin/catalog/import", v.CatalogImportView.as_view(), name="catalog-import"),
    path("admin/catalog/imports", v.CatalogImportListView.as_view(), name="catalog-imports"),
    path("admin/catalog/imports/<uuid:import_id>", v.CatalogImportDetailView.as_view(), name="catalog-import-detail"),
    path("admin/catalog/questions", v.CatalogQuestionListView.as_view(), name="catalog-questions"),
    path("admin/catalog/questions/<str:question_id>", v.CatalogQuestionDetailView.as_view(), name="catalog-question"),
    path("admin/audit-log", v.AuditLogView.as_view(), name="audit-log"),
]
