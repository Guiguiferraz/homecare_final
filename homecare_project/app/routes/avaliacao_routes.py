from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from models import db, Avaliacao, Agendamento, Paciente, Profissional

avaliacao_bp = Blueprint('avaliacao', __name__)

@avaliacao_bp.before_request
def require_login():
    if 'usuario_id' not in session:
        return redirect(url_for('auth.login'))

@avaliacao_bp.route('/agendamento/<int:agendamento_id>/avaliar', methods=['GET', 'POST'])
def avaliar_atendimento(agendamento_id):
    agendamento = Agendamento.query.get_or_404(agendamento_id)
    
    # Verificar se é o paciente do agendamento e se o atendimento foi realizado
    if (agendamento.paciente.usuario_id != session['usuario_id'] or 
        agendamento.status != 'realizado'):
        flash('Acesso não autorizado ou atendimento não realizado', 'error')
        return redirect(url_for('paciente.home'))
    
    # Verificar se já existe avaliação
    avaliacao_existente = Avaliacao.query.filter_by(agendamento_id=agendamento_id).first()
    if avaliacao_existente:
        flash('Este atendimento já foi avaliado', 'info')
        return redirect(url_for('paciente.home'))
    
    if request.method == 'POST':
        nova_avaliacao = Avaliacao(
            paciente_id=agendamento.paciente_id,
            profissional_id=agendamento.profissional_id,
            agendamento_id=agendamento_id,
            nota=int(request.form.get('avaliacao')),
            comentario=request.form.get('comentario_geral'),
            pontualidade=request.form.get('pontualidade'),
            comunicacao=request.form.get('comunicacao'),
            conhecimento=request.form.get('conhecimento'),
            empatia=request.form.get('empatia'),
            recomendacao=request.form.get('recomendacao')
        )
        
        db.session.add(nova_avaliacao)
        db.session.commit()
        
        flash('Avaliação enviada com sucesso! Obrigado pelo feedback.', 'success')
        return redirect(url_for('avaliacao.minhas_avaliacoes'))
    
    return render_template('avaliar_atendimento.html', agendamento=agendamento)

@avaliacao_bp.route('/minhas-avaliacoes')
def minhas_avaliacoes():
    if session.get('usuario_tipo') == 'paciente':
        paciente = Paciente.query.filter_by(usuario_id=session['usuario_id']).first_or_404()
        avaliacoes = Avaliacao.query.filter_by(paciente_id=paciente.id).order_by(
            Avaliacao.data_avaliacao.desc()
        ).all()
        
        # Estatísticas
        total_avaliacoes = len(avaliacoes)
        media_avaliacoes = sum(av.nota for av in avaliacoes) / total_avaliacoes if avaliacoes else 0
        profissionais_avaliados = len(set(av.profissional_id for av in avaliacoes))
        
        estatisticas = {
            'total': total_avaliacoes,
            'media': round(media_avaliacoes, 1),
            'profissionais': profissionais_avaliados
        }
        
        return render_template('minhas_avaliacoes.html',
                             avaliacoes=avaliacoes,
                             estatisticas=estatisticas)
    
    elif session.get('usuario_tipo') == 'profissional':
        profissional = Profissional.query.filter_by(usuario_id=session['usuario_id']).first_or_404()
        avaliacoes = Avaliacao.query.filter_by(profissional_id=profissional.id).order_by(
            Avaliacao.data_avaliacao.desc()
        ).all()
        
        return render_template('avaliacoes_profissional.html',
                             profissional=profissional,
                             avaliacoes=avaliacoes)
    
    else:
        flash('Acesso não autorizado', 'error')
        return redirect(url_for('auth.login'))