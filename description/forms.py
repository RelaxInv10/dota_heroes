from django import forms

from .models import Attribute, Position


class HeroFilterForm(forms.Form):
    q = forms.CharField(
        label='Имя героя',
        required=False,
        max_length=100,
        widget=forms.TextInput(attrs={'type': 'search', 'placeholder': 'Например, Pudge'}),
    )
    attribute = forms.ModelChoiceField(
        label='Атрибут',
        queryset=Attribute.objects.all(),
        required=False,
        empty_label='Все атрибуты',
    )
    position = forms.ModelChoiceField(
        label='Позиция',
        queryset=Position.objects.all(),
        required=False,
        empty_label='Все позиции',
    )

    def filter(self, heroes):
        """Применяет корректные фильтры, а неверные значения пропускает."""
        self.is_valid()
        data = self.cleaned_data

        if data.get('q'):
            heroes = heroes.filter(name__icontains=data['q'])
        if data.get('attribute'):
            heroes = heroes.filter(attribute=data['attribute'])
        if data.get('position'):
            heroes = heroes.filter(positions=data['position'])

        return heroes
