from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

# ✅ Defina o db aqui mesmo
db = SQLAlchemy()

class Usuario(db.Model):
    __tablename__ = 'usuarios'
    
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    senha_hash = db.Column(db.String(200), nullable=False)
    tipo = db.Column(db.String(20), nullable=False)  # paciente, profissional, admin
    data_cadastro = db.Column(db.DateTime, default=datetime.utcnow)
    ativo = db.Column(db.Boolean, default=True)
    confirmado = db.Column(db.Boolean, default=False)
    
    # Relacionamentos CORRIGIDOS
    paciente = db.relationship('Paciente', backref='usuario', uselist=False, lazy=True, cascade='all, delete-orphan', foreign_keys='Paciente.usuario_id')
    profissional = db.relationship('Profissional', backref='usuario', uselist=False, lazy=True, cascade='all, delete-orphan', foreign_keys='Profissional.usuario_id')
    
    def set_senha(self, senha):
        self.senha_hash = generate_password_hash(senha)
    
    def check_senha(self, senha):
        return check_password_hash(self.senha_hash, senha)
    
    def is_admin(self):
        return self.tipo == 'admin'
    
    def __repr__(self):
        return f'<Usuario {self.email}>'

class Paciente(db.Model):
    __tablename__ = 'pacientes'
    
    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'), nullable=False, unique=True)
    nome_completo = db.Column(db.String(100), nullable=False)
    cpf = db.Column(db.String(14), unique=True, nullable=False)
    data_nascimento = db.Column(db.Date, nullable=False)
    genero = db.Column(db.String(20))
    telefone = db.Column(db.String(20), nullable=False)
    endereco = db.Column(db.Text)
    alergias = db.Column(db.Text)
    medicamentos_uso = db.Column(db.Text)
    observacoes_medicas = db.Column(db.Text)
    data_criacao = db.Column(db.DateTime, default=datetime.utcnow)
    data_atualizacao = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def calcular_idade(self):
        hoje = datetime.now().date()
        idade = hoje.year - self.data_nascimento.year
        if hoje.month < self.data_nascimento.month or (hoje.month == self.data_nascimento.month and hoje.day < self.data_nascimento.day):
            idade -= 1
        return idade
    
    def __repr__(self):
        return f'<Paciente {self.nome_completo}>'

class Profissional(db.Model):
    __tablename__ = 'profissionais'
    
    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'), nullable=False, unique=True)
    nome_completo = db.Column(db.String(100), nullable=False)
    cpf = db.Column(db.String(14), unique=True, nullable=False)
    data_nascimento = db.Column(db.Date, nullable=False)
    genero = db.Column(db.String(20))
    telefone = db.Column(db.String(20), nullable=False)
    endereco = db.Column(db.Text)
    
    # Informações profissionais
    tipo_profissional = db.Column(db.String(50), nullable=False)  # medico, enfermeiro, fisioterapeuta, cuidador
    registro_profissional = db.Column(db.String(50), nullable=False)  # CRM, COREN, etc.
    especialidade = db.Column(db.String(100), nullable=False)
    anos_experiencia = db.Column(db.Integer)
    formacao = db.Column(db.Text)
    
    # Status do cadastro
    status = db.Column(db.String(20), default='pendente')  # pendente, ativo, inativo
    data_validacao = db.Column(db.DateTime)
    validado_por = db.Column(db.Integer, db.ForeignKey('usuarios.id'))  # ID do admin que validou
    observacoes_validacao = db.Column(db.Text)
    
    # Datas
    data_criacao = db.Column(db.DateTime, default=datetime.utcnow)
    data_atualizacao = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relacionamentos CORRIGIDOS
    validador_admin = db.relationship('Usuario', foreign_keys=[validado_por])
    
    def calcular_idade(self):
        hoje = datetime.now().date()
        idade = hoje.year - self.data_nascimento.year
        if hoje.month < self.data_nascimento.month or (hoje.month == self.data_nascimento.month and hoje.day < self.data_nascimento.day):
            idade -= 1
        return idade
    
    def to_dict(self):
        return {
            'id': self.id,
            'nome_completo': self.nome_completo,
            'cpf': self.cpf,
            'tipo_profissional': self.tipo_profissional,
            'registro_profissional': self.registro_profissional,
            'especialidade': self.especialidade,
            'status': self.status,
            'data_validacao': self.data_validacao.isoformat() if self.data_validacao else None,
            'email': self.usuario.email if self.usuario else None
        }
    
    def __repr__(self):
        return f'<Profissional {self.nome_completo}>'

class Agendamento(db.Model):
    __tablename__ = 'agendamentos'
    
    id = db.Column(db.Integer, primary_key=True)
    paciente_id = db.Column(db.Integer, db.ForeignKey('pacientes.id'), nullable=False)
    profissional_id = db.Column(db.Integer, db.ForeignKey('profissionais.id'), nullable=False)
    data_hora = db.Column(db.DateTime, nullable=False)
    tipo_atendimento = db.Column(db.String(20), nullable=False)
    motivo_consulta = db.Column(db.Text, nullable=False)
    sintomas = db.Column(db.Text)
    observacoes = db.Column(db.Text)
    endereco_atendimento = db.Column(db.Text)
    status = db.Column(db.String(20), default='agendado')  # agendado, confirmado, realizado, cancelado
    data_criacao = db.Column(db.DateTime, default=datetime.utcnow)
    data_atualizacao = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relacionamentos
    paciente = db.relationship('Paciente', backref=db.backref('agendamentos', lazy=True))
    profissional = db.relationship('Profissional', backref=db.backref('agendamentos', lazy=True))
    
    def __repr__(self):
        return f'<Agendamento {self.id} - {self.paciente.nome_completo} com {self.profissional.nome_completo}>'

class Avaliacao(db.Model):
    __tablename__ = 'avaliacoes'
    
    id = db.Column(db.Integer, primary_key=True)
    paciente_id = db.Column(db.Integer, db.ForeignKey('pacientes.id'), nullable=False)
    profissional_id = db.Column(db.Integer, db.ForeignKey('profissionais.id'), nullable=False)
    agendamento_id = db.Column(db.Integer, db.ForeignKey('agendamentos.id'), nullable=False)
    nota = db.Column(db.Integer, nullable=False)
    comentario = db.Column(db.Text)
    pontualidade = db.Column(db.Integer)
    comunicacao = db.Column(db.Integer)
    conhecimento = db.Column(db.Integer)
    empatia = db.Column(db.Integer)
    recomendacao = db.Column(db.String(20))
    data_avaliacao = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relacionamentos
    paciente = db.relationship('Paciente', backref=db.backref('avaliacoes', lazy=True))
    profissional = db.relationship('Profissional', backref=db.backref('avaliacoes', lazy=True))
    agendamento = db.relationship('Agendamento', backref=db.backref('avaliacao', uselist=False))
    
    def __repr__(self):
        return f'<Avaliacao {self.id} - Nota: {self.nota}>'