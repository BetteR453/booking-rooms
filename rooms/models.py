from django.db import models


class Room(models.Model):
    name = models.CharField('Название комнаты', max_length=100)
    capacity = models.PositiveIntegerField('Вместимость (чел.)')
    equipment = models.TextField(
        'Оборудование',
        blank=True,
        help_text='Например: проектор, маркерная доска, ВКС, флипчарт',
    )
    description = models.TextField(
        'Описание комнаты',
        blank=True,
        help_text='Особенности помещения, расположение, правила использования',
    )
    floor = models.IntegerField('Этаж')
    photo = models.ImageField(
        'Фото комнаты (превью и карточка)',
        upload_to='rooms/',
        blank=True,
        null=True,
        help_text='Загрузите фото интерьера (jpg/png). Используется как превью в списке и крупное фото на странице комнаты.',
    )

    class Meta:
        verbose_name = 'Переговорная комната'
        verbose_name_plural = 'Переговорные комнаты'
        ordering = ['name']

    def __str__(self):
        return f'{self.name} (эт. {self.floor}, до {self.capacity} чел.)'
