"""Forms for accounts."""
from django import forms
from django.contrib.auth.password_validation import validate_password

from .models import User, VoterList, normalise_reg_no


class RegNoForm(forms.Form):
    """Asks for a registration number."""

    reg_no = forms.CharField(label="Registration number", max_length=30)

    def clean_reg_no(self):
        """Use the standard form."""
        return normalise_reg_no(self.cleaned_data["reg_no"])


class SignupForm(RegNoForm):
    """Step 1 of sign-up."""

    email = forms.EmailField(label="Personal email")


class LoginForm(RegNoForm):
    """Registration number and password."""

    password = forms.CharField(widget=forms.PasswordInput)


class CodeForm(forms.Form):
    """The emailed code."""

    code = forms.RegexField(r"^\d{6}$", label="6-digit code",
                            widget=forms.TextInput(attrs={"inputmode": "numeric",
                                                          "autocomplete": "one-time-code"}))


class UploadForm(forms.Form):
    """A voter list file."""

    file = forms.FileField(label="CSV file (reg_no,full_name,level)")

    def clean_file(self):
        """Refuse very large files."""
        file = self.cleaned_data["file"]
        if file.size > 1_000_000:
            raise forms.ValidationError("The file must be smaller than 1 MB.")
        return file


class VoterForm(forms.ModelForm):
    """Add or edit one eligible student."""

    class Meta:
        model = VoterList
        fields = ["reg_no", "full_name", "level"]

    def clean_reg_no(self):
        """Catch duplicates, and protect numbers already used by an account."""
        reg_no = normalise_reg_no(self.cleaned_data["reg_no"])
        old = self.initial.get("reg_no")
        if old and old != reg_no and User.objects.filter(reg_no=old).exists():
            raise forms.ValidationError("This student has an account, so the number is fixed.")
        if VoterList.objects.filter(reg_no=reg_no).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("This number is already on the list.")
        return reg_no


class ObserverForm(forms.ModelForm):
    """Create an observer account."""

    password = forms.CharField(widget=forms.PasswordInput)

    class Meta:
        model = User
        fields = ["reg_no", "email"]
        labels = {"reg_no": "Username"}

    def clean_reg_no(self):
        """Keep observer names apart from student numbers."""
        reg_no = normalise_reg_no(self.cleaned_data["reg_no"])
        if (User.objects.filter(reg_no=reg_no).exists()
                or VoterList.objects.filter(reg_no=reg_no).exists()):
            raise forms.ValidationError("This username is already taken.")
        return reg_no

    def clean_password(self):
        """Apply the password rules."""
        validate_password(self.cleaned_data["password"])
        return self.cleaned_data["password"]


class EmailForm(forms.Form):
    """A new email address, confirmed with the current password."""

    email = forms.EmailField(label="New email")
    password = forms.CharField(label="Current password", widget=forms.PasswordInput)

    def __init__(self, user, *args, **kwargs):
        """Remember whose email is changing."""
        super().__init__(*args, **kwargs)
        self.user = user

    def clean_password(self):
        """Stop a borrowed, logged-in phone from taking over the account."""
        if not self.user.check_password(self.cleaned_data["password"]):
            raise forms.ValidationError("Wrong password.")
        return self.cleaned_data["password"]

    def clean_email(self):
        """One account per email."""
        email = self.cleaned_data["email"]
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Choose a different email.")
        return email
