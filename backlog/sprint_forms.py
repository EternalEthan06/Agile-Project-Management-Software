from django import forms

from .models import Sprint, SprintBoardPreference, Task


class MoveTaskForm(forms.Form):
    """
    Accepts an active Sprint ID, or an empty value when moving
    a task back to the Product Backlog.
    """

    sprint_id = forms.IntegerField(
        required=False,
        min_value=1,
    )


class SprintTaskStatusForm(forms.Form):
    status = forms.ChoiceField(
        choices=Task.STATUS_CHOICES,
    )


class SprintBoardViewForm(forms.Form):
    view_mode = forms.ChoiceField(
        choices=SprintBoardPreference.VIEW_CHOICES,
    )


class SprintStatusForm(forms.Form):
    status = forms.ChoiceField(
        choices=Sprint.STATUS_CHOICES,
    )