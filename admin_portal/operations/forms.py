from datetime import datetime, timezone

from django import forms

from .scheduling import ScheduleSpec, next_occurrence


class ScheduleForm(forms.Form):
    enabled = forms.BooleanField(label="Activado", required=False)
    timezone = forms.CharField(label="Zona horaria", max_length=64)
    mode = forms.ChoiceField(label="Frecuencia", choices=[("hourly", "Cada cierto número de horas"), ("daily", "Cada día"), ("weekly", "Cada semana")])
    interval_hours = forms.IntegerField(label="Intervalo en horas", min_value=1, max_value=24)
    minute = forms.IntegerField(label="Minuto", min_value=0, max_value=59)
    times = forms.CharField(label="Horas locales (HH:MM, separadas por comas)", required=False)
    weekdays = forms.MultipleChoiceField(
        label="Días de la semana", required=False,
        choices=[(str(index), name) for index, name in enumerate(("Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"))],
        widget=forms.CheckboxSelectMultiple,
    )

    def clean(self):
        values = super().clean()
        if self.errors:
            return values
        values["times_list"] = [entry.strip() for entry in values["times"].split(",") if entry.strip()]
        values["weekdays_list"] = [int(day) for day in values["weekdays"]]
        try:
            next_occurrence(
                ScheduleSpec(
                    enabled=values["enabled"], timezone=values["timezone"], mode=values["mode"],
                    interval_hours=values["interval_hours"], minute=values["minute"],
                    times=tuple(values["times_list"]), weekdays=tuple(values["weekdays_list"]),
                ),
                datetime.now(timezone.utc),
            )
        except ValueError as exc:
            raise forms.ValidationError(str(exc)) from exc
        return values


class TelegramForm(forms.Form):
    enabled = forms.BooleanField(label="Avisos activados", required=False)
    chat_id = forms.CharField(label="Chat ID o @canal", max_length=128)
    token = forms.CharField(label="Token del bot (dejar vacío para conservar)", required=False, widget=forms.PasswordInput(render_value=False))
    alert_failure = forms.BooleanField(label="Fallos persistentes", required=False)
    alert_interruption = forms.BooleanField(label="Ejecuciones interrumpidas", required=False)
    alert_low_space = forms.BooleanField(label="Espacio insuficiente", required=False)
    alert_success = forms.BooleanField(label="Publicaciones correctas", required=False)


class BungieDiagnosticConnectForm(forms.Form):
    client_secret = forms.CharField(
        label="Client secret renovado", max_length=512, strip=False,
        widget=forms.PasswordInput(render_value=False),
    )
