from django.urls import path

from . import views

urlpatterns = [
    path("salud/", views.salud),
    path("login/", views.Login.as_view()),
    path("productos/", views.Productos.as_view()),
    path("movimientos/", views.Movimientos.as_view()),
    path("alertas/", views.Alertas.as_view()),
    path("reporte/", views.reporte),
    path("reporte.csv", views.reporte_csv),
]
