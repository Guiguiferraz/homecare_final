# Este arquivo torna a pasta models em um pacote Python
from .usuario import db, Usuario, Paciente, Profissional, Agendamento, Avaliacao

__all__ = ['db', 'Usuario', 'Paciente', 'Profissional', 'Agendamento', 'Avaliacao']