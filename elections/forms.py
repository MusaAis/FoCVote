"""Forms for elections, positions and candidates."""
from django import forms

from committee.services import is_member_reg_no

from .models import Candidate, Election, Position


class ElectionForm(forms.ModelForm):
    """Title and voting window."""

    class Meta:
        model = Election
        fields = ["title", "description", "start_time", "end_time"]
        widgets = {name: forms.DateTimeInput(attrs={"type": "datetime-local"},
                                             format="%Y-%m-%dT%H:%M")
                   for name in ("start_time", "end_time")}

    def clean(self):
        """The window must not be backwards."""
        data = super().clean()
        start, end = data.get("start_time"), data.get("end_time")
        if start and end and end <= start:
            self.add_error("end_time", "The end must be after the start.")
        return data


class PositionForm(forms.ModelForm):
    """A post being contested."""

    class Meta:
        model = Position
        fields = ["title"]

    def clean_title(self):
        """No two positions with one name in an election."""
        title = self.cleaned_data["title"]
        same = Position.objects.filter(election=self.instance.election, title__iexact=title)
        if same.exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("This position already exists.")
        return title


class CandidateForm(forms.ModelForm):
    """A person standing."""

    class Meta:
        model = Candidate
        fields = ["full_name", "reg_no", "manifesto", "photo"]
        labels = {"reg_no": "Registration number (optional)", "photo": "Picture (optional)"}

    def clean_reg_no(self):
        """A committee member runs the election, so cannot stand in it."""
        reg_no = self.cleaned_data["reg_no"].strip().upper()
        if is_member_reg_no(reg_no):
            raise forms.ValidationError("This student is on the Electoral Committee "
                                        "and cannot be a candidate.")
        return reg_no

    def clean_photo(self):
        """Refuse very large photos."""
        photo = self.cleaned_data.get("photo")
        if photo and photo.size > 2_000_000:
            raise forms.ValidationError("The photo must be smaller than 2 MB.")
        return photo


class SetupRowForm(CandidateForm):
    """One candidate on the new-election page, with the position they stand for."""

    position = forms.CharField(max_length=100, label="Position (for example President)")
    field_order = ["position", "full_name", "reg_no", "manifesto", "photo"]


CandidateRows = forms.formset_factory(SetupRowForm, extra=2, max_num=30, validate_max=True)
