from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from app.models import Usuario, Paciente, Profissional, db
from datetime import datetime, timedelta
import secrets
import string

# ==============================
# DEFINIR O BLUEPRINT
# ==============================
auth_bp = Blueprint('auth', __name__)

# ==============================
# FUNÇÕES AUXILIARES
# ==============================
def gerar_codigo(tamanho=6):
    """Gera um código numérico"""
    caracteres = string.digits
    return ''.join(secrets.choice(caracteres) for _ in range(tamanho))

# ==============================
# LOGIN
# ==============================
@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        senha = request.form.get('senha')
        
        usuario = Usuario.query.filter_by(email=email, ativo=True).first()
        
        if usuario and usuario.check_senha(senha):
            session['usuario_id'] = usuario.id
            session['usuario_tipo'] = usuario.tipo
            session['usuario_email'] = usuario.email
            
            # --- INÍCIO DA CORREÇÃO ---
            # (Revertido para a lógica que busca o nome em Paciente/Profissional)
            usuario_nome = "Usuário" # Valor Padrão
            if usuario.tipo == 'paciente':
                paciente = Paciente.query.filter_by(usuario_id=usuario.id).first()
                if paciente:
                    usuario_nome = paciente.nome_completo
            elif usuario.tipo == 'profissional':
                profissional = Profissional.query.filter_by(usuario_id=usuario.id).first()
                if profissional:
                    usuario_nome = profissional.nome_completo
            elif usuario.tipo == 'admin':
                usuario_nome = "Administrador"
            
            session['usuario_nome'] = usuario_nome
            # --- FIM DA CORREÇÃO ---
            
            flash('Login realizado com sucesso!', 'success')
            
            if usuario.tipo == 'admin':
                return redirect(url_for('admin.dashboard'))
            else:
                return redirect(url_for('home')) 
        else:
            flash('E-mail ou senha incorretos', 'error')
    
    return render_template('auth/login.html')

# ==============================
# CADASTRO PACIENTE
# ==============================
@auth_bp.route('/cadastro/paciente', methods=['GET', 'POST'])
def cadastro_paciente():
    
    if request.method == 'GET':
        return render_template('pacientes/cadastro_paciente.html', form_data=None)
    
    if request.method == 'POST':
        # Coleta de dados...
        nome_completo = request.form.get('nome_completo')
        cpf = request.form.get('cpf')
        data_nasc_str = request.form.get('data_nascimento')
        genero = request.form.get('genero')
        email = request.form.get('email')
        telefone = request.form.get('telefone')
        endereco = request.form.get('endereco')
        senha = request.form.get('senha')
        confirmar_senha = request.form.get('confirmar_senha')
        
        form_data = request.form

        # Validações...
        if senha != confirmar_senha:
            flash('As senhas não coincidem. Tente novamente.', 'danger')
            return render_template('pacientes/cadastro_paciente.html', form_data=form_data)
        
        if Usuario.query.filter_by(email=email).first():
            flash('Este e-mail já está cadastrado. Tente fazer login.', 'danger')
            return render_template('pacientes/cadastro_paciente.html', form_data=form_data)
        
        if Paciente.query.filter_by(cpf=cpf).first():
            flash('Este CPF já está cadastrado.', 'danger')
            return render_template('pacientes/cadastro_paciente.html', form_data=form_data)
        
        try:
            data_nascimento = datetime.strptime(data_nasc_str, '%Y-%m-%d').date()

            # Cria o Usuario (SEM O CAMPO 'nome')
            novo_usuario = Usuario(
                email=email,
                tipo='paciente',
                ativo=True
            )
            
            novo_usuario.set_senha(senha) 
            db.session.add(novo_usuario)
            
            # Cria o Paciente (aqui o nome é salvo)
            novo_paciente = Paciente(
                nome_completo=nome_completo,
                cpf=cpf,
                data_nascimento=data_nascimento,
                genero=genero,
                telefone=telefone,
                endereco=endereco,
                usuario=novo_usuario 
            )
            
            db.session.add(novo_paciente)
            db.session.commit()
            
            flash('Cadastro realizado com sucesso! Faça seu login.', 'success')
            return redirect(url_for('auth.login'))

        except Exception as e:
            db.session.rollback()
            flash(f'Ocorreu um erro inesperado: {e}', 'danger')
            return render_template('pacientes/cadastro_paciente.html', form_data=form_data)

    return render_template('pacientes/cadastro_paciente.html', form_data=None)

# ==============================
# CADASTRO PROFISSIONAL
# ==============================
@auth_bp.route('/cadastro/profissional', methods=['GET', 'POST'])
def cadastro_profissional():
    
    if request.method == 'GET':
        return render_template('profissionais/cadastro_profissional.html', form_data=None)
    
    if request.method == 'POST':
        # Coleta de dados...
        nome_completo = request.form.get('nome_completo')
        email = request.form.get('email')
        senha = request.form.get('senha')
        confirmar_senha = request.form.get('confirmar_senha')
        cpf = request.form.get('cpf')
        data_nasc_str = request.form.get('data_nascimento')
        genero = request.form.get('genero')
        telefone = request.form.get('telefone')
        endereco = request.form.get('endereco')
        tipo_profissional = request.form.get('tipo_profissional')
        registro_profissional = request.form.get('registro_profissional') # <-- Nome correto
        especialidade = request.form.get('especialidade')
        
        form_data = request.form

        # Validações...
        if senha != confirmar_senha:
            flash('As senhas não coincidem.', 'danger')
            return render_template('profissionais/cadastro_profissional.html', form_data=form_data)

        if Usuario.query.filter_by(email=email).first():
            flash('Este e-mail já está cadastrado.', 'danger')
            return render_template('profissionais/cadastro_profissional.html', form_data=form_data)
        
        if Profissional.query.filter_by(cpf=cpf).first():
            flash('Este CPF já está cadastrado.', 'danger')
            return render_template('profissionais/cadastro_profissional.html', form_data=form_data)
        
        if registro_profissional and Profissional.query.filter_by(registro_profissional=registro_profissional).first():
            flash('Este registro profissional já está cadastrado.', 'danger')
            return render_template('profissionais/cadastro_profissional.html', form_data=form_data)

        try:
            data_nascimento = datetime.strptime(data_nasc_str, '%Y-%m-%d').date()

            # Cria o Usuario (SEM O CAMPO 'nome')
            novo_usuario = Usuario(
                email=email,
                tipo='profissional',
                ativo=True
            )
            
            novo_usuario.set_senha(senha) 
            db.session.add(novo_usuario)

            # Cria o Profissional (aqui o nome é salvo)
            novo_profissional = Profissional(
                nome_completo=nome_completo,
                cpf=cpf,
                data_nascimento=data_nascimento,
                genero=genero,
                telefone=telefone,
                endereco=endereco,
                tipo_profissional=tipo_profissional,
                registro_profissional=registro_profissional, # <-- Nome correto
                especialidade=especialidade,
                usuario=novo_usuario
            )
            db.session.add(novo_profissional)
            
            db.session.commit()
            
            flash('Profissional cadastrado com sucesso! Faça seu login.', 'success')
            return redirect(url_for('auth.login'))

        except Exception as e:
            db.session.rollback()
            flash(f'Ocorreu um erro inesperado: {e}', 'danger')
            return render_template('profissionais/cadastro_profissional.html', form_data=form_data)

    return render_template('profissionais/cadastro_profissional.html', form_data=None)

# =====================
# Passo 1: Solicitar código
# (Seu código original)
# =====================
@auth_bp.route('/recuperar-senha', methods=['GET', 'POST'])
def recuperar_senha():
    # ... (seu código de recuperar_senha aqui, sem alterações) ...
    return render_template('auth/recuperar_senha.html')

# =====================
# Passo 2: Validar código
# (Seu código original)
# =====================
@auth_bp.route('/validar-codigo', methods=['GET', 'POST'])
def validar_codigo():
    # ... (seu código de validar_codigo aqui, sem alterações) ...
    return render_template('auth/validar_codigo.html')

# =====================
# Passo 3: Redefinir senha
# (Seu código original)
# =====================
@auth_bp.route('/redefinir-senha', methods=['GET', 'POST'])
def redefinir_senha():
    # ... (seu código de recuperar_senha aqui, sem alterações) ...
    return render_template('auth/redefinir_senha.html')

# ==============================
# PERFIL PROFISSIONAL
# (Seu código original)
# ==============================
@auth_bp.route('/profissional/perfil', methods=['GET', 'POST'])
def perfil_profissional():
    # ... (seu código de perfil_profissional aqui, sem alterações) ...
    return "Página do Perfil Profissional (IMPLEMENTAR)"


@auth_bp.route('/profissional/excluir-conta', methods=['POST'])
def excluir_conta_profissional():
    # ... (seu código de excluir_conta_profissional aqui, sem alterações) ...
    flash('Conta excluída (lógica a implementar).', 'info')
    return redirect(url_for('auth.login'))

# ==============================
# LOGOUT E REDIRECIONAMENTOS
# (Seu código original)
# ==============================
@auth_bp.route('/logout')
def logout():
    session.clear()
    flash('Você saiu do sistema', 'info')
    return redirect(url_for('auth.login'))

@auth_bp.route('/cadastro-paciente')
def cadastro_paciente_page():
    return redirect(url_for('auth.cadastro_paciente'))

@auth_bp.route('/cadastro-profissional')
def cadastro_profissional_page():
    return redirect(url_for('auth.cadastro_profissional'))

@auth_bp.route('/esqueceu-senha')
def esqueceu_senha():
    return redirect(url_for('auth.recuperar_senha'))

@auth_bp.route('/dashboard')
def dashboard():
    if session.get('usuario_tipo') == 'admin':
        return redirect(url_for('admin.dashboard'))
    else:
        return redirect(url_for('home'))