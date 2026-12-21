import sys
from django.core.mail.backends.base import BaseEmailBackend


class ReadableConsoleEmailBackend(BaseEmailBackend):
    def send_messages(self, email_messages):
        count = 0
        for message in email_messages:
            print('\n' + '=' * 64)
            print('УВЕДОМЛЕНИЕ (консольный email backend)')
            print(f'Кому: {", ".join(message.to)}')
            print(f'От: {message.from_email}')
            print(f'Тема: {message.subject}')
            print('-' * 64)
            print(message.body)
            print('=' * 64 + '\n')
            sys.stdout.flush()
            count += 1
        return count
