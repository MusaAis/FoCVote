"""Forms for system administration."""
from django import forms


class MemberSearchForm(forms.Form):
    """Find a student to appoint."""

    q = forms.CharField(label="Registration number or name", max_length=150, required=False)
