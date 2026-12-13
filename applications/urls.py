from django.urls import path

from . import views


app_name = "applications"
urlpatterns = [
    path("", views.RequestListView.as_view(), name="list"),
    path("statistics/", views.statistics, name="statistics"),
    path("new/", views.RequestCreateView.as_view(), name="create"),
    path("<int:request_id>/edit/", views.RequestUpdateView.as_view(), name="update"),
    path(
        "<int:request_id>/withdraw/",
        views.request_withdraw,
        name="withdraw",
    ),
    path("<int:request_id>/", views.RequestDetailView.as_view(), name="detail"),
    path("<slug:slug>/", views.RequestDetailView.as_view(), name="detail-by-slug"),
]
