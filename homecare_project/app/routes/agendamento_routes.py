from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from app.models import db, Agendamento, Paciente, Profissional
from datetime import datetime

# Definindo o blueprint
agendamento_bp = Blueprint('agendamento', __name__)

@agendamento_bp.before_request
def require_login():
    if 'usuario_id' not in session:
        return redirect(url_for('auth.login'))

# === ROTA PRINCIPAL DE AGENDAMENTOS ===
# Esta rota é muito melhor porque lida com pacientes E profissionais
@agendamento_bp.route('/')
def listar_agendamentos():
    usuario_tipo = session.get('usuario_tipo')
    usuario_id = session.get('usuario_id')
    
    if usuario_tipo == 'paciente':
        paciente = Paciente.query.filter_by(usuario_id=usuario_id).first()
        agendamentos = Agendamento.query.filter_by(paciente_id=paciente.id).order_by(Agendamento.data_hora.desc()).all() if paciente else []
            
    elif usuario_tipo == 'profissional':
        profissional = Profissional.query.filter_by(usuario_id=usuario_id).first()
        agendamentos = Agendamento.query.filter_by(profissional_id=profissional.id).order_by(Agendamento.data_hora.desc()).all() if profissional else []
    else:
        # Admins ou outros tipos veem todos (ou nenhum, dependendo da sua regra)
        agendamentos = Agendamento.query.order_by(Agendamento.data_hora.desc()).all()
    
    # O template 'agendamentos.html' agora será carregado sem erros
    return render_template('agendamentos/agendamentos.html', agendamentos=agendamentos)

@agendamento_bp.route('/novo', methods=['GET', 'POST'])
def novo_agendamento():
    """Serve para NOVO agendamento e REAGENDAMENTO"""
    if session.get('usuario_tipo') != 'paciente':
        flash('Apenas pacientes podem fazer agendamentos', 'error')
        return redirect(url_for('home')) # Corrigido de 'auth.home' para 'home'
    
    paciente = Paciente.query.filter_by(usuario_id=session['usuario_id']).first()
    if not paciente:
        flash('Perfil de paciente não encontrado', 'error')
        return redirect(url_for('home')) # Corrigido de 'auth.home' para 'home'
    
    # Lógica para reagendamento
    reagendar_id = request.args.get('reagendar_id')
    agendamento_original = None
    if reagendar_id:
        agendamento_original = Agendamento.query.get_or_404(reagendar_id)
        # Lógica de permissão (garante que o paciente é dono do agendamento)
        if agendamento_original.paciente_id != paciente.id:
            flash("Acesso não autorizado.", "error")
            return redirect(url_for('agendamento.listar_agendamentos'))

    if request.method == 'POST':
        try:
            profissional_id = int(request.form.get('profissional_id'))
            profissional = Profissional.query.get(profissional_id)
            if not profissional:
                flash('Profissional não encontrado', 'error')
                return redirect(url_for('agendamento.novo_agendamento'))

            data_agendamento = request.form.get('data_agendamento')
            hora_agendamento = request.form.get('hora_agendamento')
            data_hora = datetime.strptime(f"{data_agendamento} {hora_agendamento}", '%Y-%m-%d %H:%M')
            
            # Verificar disponibilidade
            agendamento_existente = Agendamento.query.filter(
                Agendamento.profissional_id == profissional.id,
                Agendamento.data_hora == data_hora,
                Agendamento.status == 'agendado'
            ).first()
            
            if agendamento_existente:
                flash('Este horário já está ocupado. Por favor, escolha outro.', 'error')
                profissionais = Profissional.query.filter_by(status='ativo').all()
                return render_template('agendamentos/novo_agendamento.html',
                                       paciente=paciente,
                                       profissionais=profissionais,
                                       form_data=request.form,
                                       agendamento_original=agendamento_original)
            
            # Se for um reagendamento, cancela o antigo
            if agendamento_original:
                agendamento_original.status = 'cancelado'
                flash('Seu agendamento anterior foi cancelado.', 'info')

            # Cria novo agendamento
            novo_agendamento = Agendamento(
                paciente_id=paciente.id,
                profissional_id=profissional.id,
                data_hora=data_hora,
                tipo_atendimento=request.form.get('tipo_atendimento'),
                motivo_consulta=request.form.get('motivo_consulta'),
                sintomas=request.form.get('sintomas', ''),
                observacoes=request.form.get('observacoes', ''),
                endereco_atendimento=request.form.get('endereco_atendimento') or paciente.endereco,
                status='agendado'
            )
            
            db.session.add(novo_agendamento)
            db.session.commit()
            
            flash('Agendamento realizado com sucesso!', 'success')
            return redirect(url_for('agendamento.agendamento_confirmado'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Erro ao realizar agendamento: {str(e)}', 'error')
    
    # Método GET
    profissionais = Profissional.query.filter_by(status='ativo').all()
    form_data = agendamento_original if agendamento_original else {} # Preenche o form se for reagendamento
    
    return render_template('agendamentos/novo_agendamento.html',
                           paciente=paciente,
                           profissionais=profissionais,
                           form_data=form_data,
                           agendamento_original=agendamento_original)

# --- ROTA CORRIGIDA ---
# O template passava um 'id', mas a rota não recebia.
@agendamento_bp.route('/detalhes/<int:id>')
def detalhes_agendamento(id):
    """Página de detalhes do agendamento"""
    agendamento = Agendamento.query.get_or_404(id)
    
    # Lógica de permissão
    usuario_id = session['usuario_id']
    if (agendamento.paciente.usuario_id != usuario_id and
        (agendamento.profissional is None or agendamento.profissional.usuario_id != usuario_id) and
        session.get('usuario_tipo') != 'admin'):
        flash("Acesso não autorizado.", "error")
        return redirect(url_for('agendamento.listar_agendamentos'))
        
    return render_template('agendamentos/detalhes_agendamento.html', agendamento=agendamento)

@agendamento_bp.route('/agendamento_confirmado')
def agendamento_confirmado():
    """Página de confirmação do agendamento"""
    # Idealmente, você passaria o ID do agendamento confirmado aqui via args
    return render_template('agendamentos/agendamento_confirmado.html')

@agendamento_bp.route('/<int:id>/cancelar', methods=['POST'])
def cancelar(id):
    agendamento = Agendamento.query.get_or_404(id)
    
    # Verificar permissão
    if (agendamento.paciente.usuario_id != session['usuario_id'] and 
        (session.get('usuario_tipo') != 'profissional' or 
         agendamento.profissional.usuario_id != session['usuario_id']) and
         session.get('usuario_tipo') != 'admin'):
        flash('Acesso não autorizado', 'error')
        return redirect(url_for('home')) # Corrigido de 'auth.home' para 'home'
    
    agendamento.status = 'cancelado'
    db.session.commit()
    
    flash('Agendamento cancelado com sucesso', 'success')
    return redirect(url_for('agendamento.listar_agendamentos'))
