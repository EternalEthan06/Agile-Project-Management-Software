from django.urls import path

from . import views


app_name = "backlog"

urlpatterns = [
    path("", views.product_backlog, name="product_backlog"),
    path("tasks/new/", views.create_task, name="create_task"),
    path("tasks/<int:task_id>/", views.task_detail, name="task_detail"),
    path("tasks/<int:task_id>/edit/", views.edit_task, name="edit_task"),
    path("tasks/<int:task_id>/delete/", views.delete_task, name="delete_task"),
    path("sprints/", views.sprint_list, name="sprint_list"),
    path("sprints/new/", views.create_sprint, name="create_sprint"),
    path("sprints/<int:sprint_id>/", views.sprint_detail, name="sprint_detail"),
    path("sprints/<int:sprint_id>/edit/", views.edit_sprint, name="edit_sprint"),
]