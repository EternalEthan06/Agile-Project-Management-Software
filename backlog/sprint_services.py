from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from .models import (
    Sprint,
    SprintBoardPreference,
    Task,
    TaskHistory,
)


@transaction.atomic
def move_task(*, task_id, sprint_id, changed_by):
    """
    Move a task into an active Sprint or return it to the
    Product Backlog.
    """

    task = (
        Task.objects.select_for_update()
        .get(
            pk=task_id,
            is_deleted=False,
        )
    )

    old_sprint = task.sprint
    target_sprint = None

    if sprint_id is not None:
        try:
            target_sprint = (
                Sprint.objects.select_for_update()
                .get(pk=sprint_id)
            )
        except Sprint.DoesNotExist as error:
            raise ValidationError(
                {
                    'sprint_id': (
                        'The selected Sprint does not exist.'
                    )
                }
            ) from error

        if target_sprint.status == 'completed':
            raise ValidationError(
                {
                    'sprint_id': (
                        'Tasks cannot be moved into a completed Sprint.'
                    )
                }
            )

    if old_sprint and old_sprint.status == 'completed':
        raise ValidationError(
            {
                'task': (
                    'Tasks cannot be moved out of a completed Sprint.'
                )
            }
        )

    if old_sprint == target_sprint:
        return task, False

    task.sprint = target_sprint
    
    update_fields = ['sprint', 'updated_at']

    if target_sprint is not None:
        task.status = 'not_started'
        update_fields.append('status')

    task.save(update_fields=update_fields)

    old_location = (
        old_sprint.name
        if old_sprint
        else 'Product Backlog'
    )

    new_location = (
        target_sprint.name
        if target_sprint
        else 'Product Backlog'
    )

    actor = (
        changed_by.get_full_name()
        or changed_by.username
    )

    description = (
        f'{actor} moved {task.title} '
        f'from {old_location} to {new_location}'
    )
    if target_sprint is not None:
        description += ' and status was set to "Not Started"'

    TaskHistory.objects.create(
        task=task,
        changed_by=changed_by,
        description=description,
    )

    return task, True


@transaction.atomic
def change_sprint_task_status(
    *,
    task_id,
    status,
    changed_by,
):
    """
    Change the workflow status of a task belonging to an
    active Sprint.
    """

    task = (
        Task.objects.select_for_update()
        .get(
            pk=task_id,
            is_deleted=False,
        )
    )

    if task.sprint is None:
        raise ValidationError(
            {
                'task': (
                    'Only tasks assigned to a Sprint have '
                    'a Sprint task status.'
                )
            }
        )

    if task.sprint.status != 'active':
        raise ValidationError(
            {
                'task': (
                    'Task status can only be changed in '
                    'an active Sprint.'
                )
            }
        )

    valid_statuses = {
        choice[0]
        for choice in Task.STATUS_CHOICES
    }

    if status not in valid_statuses:
        raise ValidationError(
            {
                'status': 'Select a valid task status.'
            }
        )

    if task.status == status:
        return task, False

    old_status = task.get_status_display()

    task.status = status

    task.save(
        update_fields=[
            'status',
            'updated_at',
        ]
    )

    new_status = task.get_status_display()

    actor = (
        changed_by.get_full_name()
        or changed_by.username
    )

    TaskHistory.objects.create(
        task=task,
        changed_by=changed_by,
        description=(
            f'{actor} changed {task.title} status '
            f'from {old_status} to {new_status}'
        ),
    )

    return task, True


@transaction.atomic
def save_board_preference(
    *,
    user,
    sprint_id,
    view_mode,
):
    """
    Store the selected Kanban/List layout for one user and Sprint.
    """

    try:
        sprint = Sprint.objects.get(pk=sprint_id)
    except Sprint.DoesNotExist as error:
        raise ValidationError(
            {
                'sprint': (
                    'The selected Sprint does not exist.'
                )
            }
        ) from error

    valid_modes = {
        choice[0]
        for choice in SprintBoardPreference.VIEW_CHOICES
    }

    if view_mode not in valid_modes:
        raise ValidationError(
            {
                'view_mode': (
                    'Select either Kanban or List view.'
                )
            }
        )

    preference, _ = (
        SprintBoardPreference.objects.update_or_create(
            user=user,
            sprint=sprint,
            defaults={
                'view_mode': view_mode,
            },
        )
    )

    return preference


@transaction.atomic
def change_sprint_status(*, sprint_id, status):
    """
    Update Sprint status while enforcing the single-active-Sprint rule.
    """

    try:
        sprint = (
            Sprint.objects.select_for_update()
            .get(pk=sprint_id)
        )
    except Sprint.DoesNotExist as error:
        raise ValidationError(
            {
                'sprint': (
                    'The selected Sprint does not exist.'
                )
            }
        ) from error

    valid_statuses = {
        choice[0]
        for choice in Sprint.STATUS_CHOICES
    }

    if status not in valid_statuses:
        raise ValidationError(
            {
                'status': 'Select a valid Sprint status.'
            }
        )

    if sprint.status == status:
        return sprint, False

    if status == 'active':
        another_active_sprint = (
            Sprint.objects.select_for_update()
            .exclude(pk=sprint.pk)
            .filter(status='active')
            .exists()
        )

        if another_active_sprint:
            raise ValidationError(
                {
                    'status': (
                        'Another Sprint is already active. '
                        'Complete it first.'
                    )
                }
            )

    sprint.status = status

    try:
        sprint.save(
            update_fields=['status']
        )
    except IntegrityError as error:
        raise ValidationError(
            {
                'status': (
                    'Another Sprint is already active. '
                    'Complete it first.'
                )
            }
        ) from error

    return sprint, True