from django.urls import path

from diary import views

urlpatterns = [
    path("healthz", views.health),
    path("odblokuj/", views.unlock, name="unlock"),
    path("zablokuj/", views.lock, name="lock"),
    path("sesja/", views.alive, name="alive"),
    path("", views.editor, name="home"),
    path("wpis/<uuid:pk>/", views.editor, name="entry"),
    path("zapisz/", views.save, name="save"),
    path("usun/<uuid:pk>/", views.delete, name="delete"),
    path("historia/", views.history, name="history"),
    path("sesja-terapii/", views.history, {"flag": True}, name="review"),
]


def handler400(request, exception):
    return views.error(request, status=400)


def handler403(request, exception):
    return views.error(request, status=403)


def handler404(request, exception):
    return views.error(request, status=404)


handler500 = views.error
