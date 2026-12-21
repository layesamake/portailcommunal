from django.contrib.admin.forms import AdminAuthenticationForm
from django_otp.admin import OTPAdminAuthenticationForm
from django_otp.forms import OTPAuthenticationFormMixin


ADMINISTRATOR_GROUP = "Administrateur communal"


def requires_otp(user):
    return bool(user and (user.is_superuser or user.groups.filter(name=ADMINISTRATOR_GROUP).exists()))


class MunicipalAuthenticationForm(OTPAdminAuthenticationForm):
    """OTP is mandatory for administrators, optional for ordinary agents."""
    def clean(self):
        AdminAuthenticationForm.clean(self)
        if requires_otp(self.get_user()):
            OTPAuthenticationFormMixin.clean_otp(self, self.get_user())
        return self.cleaned_data
