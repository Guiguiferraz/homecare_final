from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from app import db
from app.models import Usuario, Paciente, Agendamento
from datetime import datetime
from werkzeug.security import generate_password_hash

paciente_bp = Blueprint('paciente', __name__, url_prefix='/paciente')

# --- Funções de formatação ---
def format_cpf(cpf_raw):
    digits = ''.join(filter(str.isdigit, cpf_raw))
    if len(digits) == 11:
        return f"{digits[:3]}.{digits[3:6]}.{digits[6:9]}-{digits[9:]}"
    return cpf_raw

def format_telefone(tel_raw):
    digits = ''.join(filter(str.isdigit, tel_raw))
    if len(digits) == 11:
        return f"({digits[:2]}) {digits[2:7]}-{digits[7:]}"
    elif len(digits) == 10:
        return f"({digits[:2]}) {digits[2:6]}-{digits[6:]}"
    return tel_raw

# --- Verificação de login ---
@paciente_bp.before_request
def require_login():
    if 'usuario_id' not in session:
        flash("Faça login para acessar esta área.", "error")
        return redirect(url_for('auth.login'))

# --- Rota de cadastro ---
@paciente_bp.route('/cadastro', methods=['GET', 'POST'])
def cadastro():
    if request.method == 'POST':
        form = request.form
        try:
            # --- Criar usuário ---
            usuario = Usuario(
                nome=form['nome_completo'],
                email=form['email'],
                tipo='paciente'
            )
            # CORREÇÃO: Você precisa usar o método set_senha, não atribuir diretamente
            usuario.set_senha(form['senha'])
            db.session.add(usuario)
            db.session.commit()  # necessário para ter ID do usuário

            # --- Criar paciente vinculado ---
            paciente = Paciente(
                usuario_id=usuario.id,
                nome_completo=form['nome_completo'],
                cpf=format_cpf(form['cpf']),
                data_nascimento=datetime.strptime(form['data_nascimento'], "%Y-%m-%d").date(),
                telefone=format_telefone(form['telefone']),
                genero=form.get('genero'),
                endereco=form.get('endereco'),
                alergias=form.get('alergias'),
                medicamentos_uso=form.get('medicamentos_uso'),
                observacoes_medicas=form.get('observacoes_medicas')
            )
            db.session.add(paciente)
            db.session.commit()

            flash("Cadastro realizado com sucesso!", "success")
            return redirect(url_for('auth.login'))
        except Exception as e:
            db.session.rollback()
            flash(f"Erro ao cadastrar paciente: {str(e)}", "error")
            return redirect(url_for('paciente.cadastro'))

    return render_template('pacientes/cadastro.html')

# --- Rota de perfil ---
@paciente_bp.route('/perfil')
def perfil():
    paciente = Paciente.query.filter_by(usuario_id=session['usuario_id']).first_or_404()
    usuario = Usuario.query.get(session['usuario_id'])
    # CORREÇÃO: A rota perfil precisa passar os agendamentos para o template
    agendamentos = Agendamento.query.filter_by(paciente_id=paciente.id).order_by(Agendamento.data_hora.desc()).limit(5).all()
    return render_template('pacientes/perfil.html', paciente=paciente, usuario=usuario, agendamentos=agendamentos)

# --- Editar perfil ---
@paciente_bp.route('/perfil/editar', methods=['GET', 'POST'])
def editar_perfil():
    paciente = Paciente.query.filter_by(usuario_id=session['usuario_id']).first_or_404()
    usuario = Usuario.query.get(session['usuario_id'])
    if request.method == 'POST':
        form = request.form
        try:
            paciente.nome_completo = form['nome_completo']
            paciente.telefone = format_telefone(form['telefone'])
            paciente.endereco = form.get('endereco')
            paciente.alergias = form.get('alergias')
            paciente.medicamentos_uso = form.get('medicamentos_uso')
            paciente.observacoes_medicas = form.get('observacoes_medicas')
            usuario.email = form['email']

            nova_senha = form.get('nova_senha')
            if nova_senha and len(nova_senha) >= 8:
                usuario.set_senha(nova_senha) # Usei o método set_senha

            db.session.commit()
            flash("Perfil atualizado com sucesso!", "success")
            return redirect(url_for('paciente.perfil'))
        except Exception as e:
            db.session.rollback()
            flash(f"Erro ao atualizar perfil: {str(e)}", "error")
            return redirect(url_for('paciente.editar_perfil'))

    return render_template('pacientes/editar_perfil.html', paciente=paciente, usuario=usuario)

# --- Listar agendamentos (do próprio paciente) ---
@paciente_bp.route('/agendamentos')
def listar_agendamentos():
    paciente = Paciente.query.filter_by(usuario_id=session['usuario_id']).first_or_404()
    agendamentos = Agendamento.query.filter_by(paciente_id=paciente.id).order_by(Agendamento.data_hora.desc()).all()
    # CORREÇÃO: O caminho do template estava errado antes
    return render_template('agendamentos/agendamentos.html', paciente=paciente, agendamentos=agendamentos)


# --- Rota 'lista_pacientes' que estava faltando ---
@paciente_bp.route('/')
def lista_pacientes():
    if session.get('usuario_tipo') not in ['admin', 'profissional']:
        flash("Você não tem permissão para acessar esta página.", "error")
        return redirect(url_for('home'))

    try:
        pacientes = Paciente.query.all()
    except Exception as e:
        flash(f"Erro ao buscar pacientes: {e}", "error")
        pacientes = []

    # Você precisará criar este template: templates/pacientes/lista_pacientes.html
    return render_template('pacientes/lista_pacientes.html', pacientes=pacientes)

# --- ✅ NOVA ROTA ADICIONADA ---
# Esta função 'excluir_conta' estava faltando e causando o BuildError
@paciente_bp.route('/excluir-conta', methods=['POST'])
def excluir_conta():
    if 'usuario_id' not in session:
        flash("Acesso não autorizado.", "error")
        return redirect(url_for('auth.login'))

    usuario_id = session['usuario_id']
    usuario = Usuario.query.get(usuario_id)
    paciente = Paciente.query.filter_by(usuario_id=usuario_id).first()

    if not usuario or not paciente:
        flash("Usuário ou paciente não encontrado.", "error")
        return redirect(url_for('home'))

    senha_confirmacao = request.form.get('senha_confirmacao')
    
    # Verificar a senha
    if not usuario.check_senha(senha_confirmacao):
        flash("Senha incorreta. A conta não foi excluída.", "error")
        return redirect(url_for('paciente.perfil'))

    try:
        # Excluir agendamentos relacionados
        Agendamento.query.filter_by(paciente_id=paciente.id).delete()
        
        # Excluir paciente
        db.session.delete(paciente)
        
        # Excluir usuário
        db.session.delete(usuario)
        
        db.session.commit()
        session.clear()
        
        flash("Sua conta e todos os dados relacionados foram excluídos com sucesso.", "success")
        return redirect(url_for('auth.login'))

    except Exception as e:
        db.session.rollback()
        flash(f"Erro ao excluir conta: {str(e)}", "error")
        return redirect(url_for('paciente.perfil'))

