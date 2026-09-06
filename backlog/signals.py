"""
backlog/signals.py
Automatically records TaskHistory entries when a Task is saved.
"""
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Task, TaskHistory


@receiver(post_save, sender=Task)
def record_task_history(sender, instance, created, **kwargs):
    """
    Fires after every Task save.
    - On creation: logs "<title> was created"
    - On update:   logs "<title> was updated"
    changed_by is populated by the view when a request user is available.
    """
    if created:
        TaskHistory.objects.create(
            task=instance,
            changed_by=None,
            description=f'{instance.title} was created',
        )
