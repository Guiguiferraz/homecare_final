from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from app import db
from app.models import Usuario, Profissional, Paciente
from datetime import datetime
from app.utils import enviar_email

profissional_bp = Blueprint('profissional', __name__)

@profissional_bp.route('/cadastro-profissional', methods=['GET', 'POST'])
def cadastro_profissional():
    if request.method == 'POST':
        try:
            nome_completo = request.form.get('nome_completo')
            especialidade = request.form.get('especialidade')
            conselho_registro = request.form.get('conselho_registro')
            telefone = request.form.get('telefone')
            email = request.form.get('email')
            confirmar_email = request.form.get('confirmar_email')
            senha = request.form.get('senha')
            confirmar_senha = request.form.get('confirmar_senha')

            errors = []
            if not all([nome_completo, especialidade, conselho_registro, email, confirmar_email, senha, confirmar_senha]):
                errors.append("Todos os campos são obrigatórios.")
            if email != confirmar_email:
                errors.append("Os e-mails não coincidem.")
            if senha != confirmar_senha:
                errors.append("As senhas não coincidem.")
            if len(senha) < 10:
                errors.append("A senha deve ter pelo menos 10 caracteres.")

            if Usuario.query.filter_by(email=email).first():
                flash("E-mail já cadastrado.", "error")
                return redirect(url_for('profissional.cadastro_profissional'))
            if Profissional.query.filter_by(conselho_registro=conselho_registro).first():
                errors.append("Este registro profissional já está cadastrado.")

            if errors:
                for error in errors:
                    flash(error, 'error')
                return redirect(url_for('profissional.cadastro_profissional'))

            usuario = Usuario(email=email, tipo='profissional', ativo=True)
            usuario.set_senha(senha)
            db.session.add(usuario)
            db.session.flush()

            profissional = Profissional(
                usuario_id=usuario.id,
                nome_completo=nome_completo,
                especialidade=especialidade,
                conselho_registro=conselho_registro,
                telefone=telefone
            )
            db.session.add(profissional)
            db.session.commit()

            flash("Cadastro realizado com sucesso!", "success")
            return redirect(url_for('auth.login'))

        except Exception as e:
            db.session.rollback()
            flash(f"Erro ao cadastrar profissional: {str(e)}", "error")
            return redirect(url_for('profissional.cadastro_profissional'))

    return render_template('cadastro/cadastro_profissional.html')

@profissional_bp.route('/meu-perfil')
def meu_perfil():
    """Rota inteligente que redireciona para o perfil correto usando session"""
    if 'usuario_id' not in session:
        flash("Por favor, faça login.", "error")
        return redirect(url_for('auth.login'))
    
    usuario = Usuario.query.get(session['usuario_id'])
    if not usuario:
        flash("Usuário não encontrado.", "error")
        return redirect(url_for('auth.login'))
    
    if usuario.tipo == 'profissional':
        profissional = Profissional.query.filter_by(usuario_id=usuario.id).first()
        if profissional:
            return render_template('profissionais/perfil_profissional.html',
                                 profissional=profissional,
                                 usuario=usuario)
        else:
            flash("Perfil profissional não encontrado.", "error")
            return redirect(url_for('home'))
    else:
        return redirect(url_for('paciente.perfil'))

@profissional_bp.route('/perfil/<int:profissional_id>')
def perfil_publico(profissional_id):
    """Perfil público do profissional (para pacientes verem)"""
    profissional = Profissional.query.get_or_404(profissional_id)
    return render_template('profissionais/perfil_profissional.html', profissional=profissional)

@profissional_bp.route('/lista-profissionais')
def lista_profissionais():
    """Lista de profissionais (para pacientes)"""
    profissionais = Profissional.query.join(
        Usuario, 
        Profissional.usuario_id == Usuario.id
    ).filter(Usuario.ativo == True).all()
    
    estatisticas = {
        'total': len(profissionais),
        'enfermeiros': len([p for p in profissionais if 'enfermagem' in p.especialidade.lower()]),
        'medicos': len([p for p in profissionais if 'médic' in p.especialidade.lower()]),
        'fisioterapeutas': len([p for p in profissionais if 'fisioterap' in p.especialidade.lower()])
    }
    
    return render_template('profissionais/lista_profissionais.html', 
                         profissionais=profissionais,
                         estatisticas=estatisticas)

@profissional_bp.route('/configuracoes', methods=['GET', 'POST'])
def configuracoes():
    """Página única para editar perfil e disponibilidade"""
    if 'usuario_id' not in session:
        flash("Por favor, faça login.", "error")
        return redirect(url_for('auth.login'))
    
    usuario = Usuario.query.get(session['usuario_id'])
    if not usuario or usuario.tipo != 'profissional':
        flash("Acesso não autorizado.", "error")
        return redirect(url_for('home'))
    
    profissional = Profissional.query.filter_by(usuario_id=usuario.id).first()
    if not profissional:
        flash("Perfil profissional não encontrado.", "error")
        return redirect(url_for('home'))
    
    if request.method == 'POST':
        try:
            profissional.nome_completo = request.form.get('nome_completo')
            profissional.telefone = request.form.get('telefone')
            profissional.especialidade = request.form.get('especialidade')
            usuario.email = request.form.get('email')
            
            dias_trabalho = request.form.getlist('dias_trabalho')
            horario_inicio = request.form.get('horario_inicio')
            horario_fim = request.form.get('horario_fim')
            tipos_atendimento = request.form.getlist('tipos_atendimento')
            
            nova_senha = request.form.get('nova_senha')
            if nova_senha and len(nova_senha) >= 10:
                usuario.set_senha(nova_senha)
                flash('Senha atualizada com sucesso!', 'success')
            elif nova_senha:
                flash('A senha deve ter pelo menos 10 caracteres.', 'error')
                return redirect(url_for('profissional.configuracoes'))
            
            db.session.commit()
            flash('Configurações salvas com sucesso!', 'success')
            return redirect(url_for('profissional.meu_perfil'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Erro ao salvar configurações: {str(e)}', 'error')
    
    return render_template('profissionais/configuracoes.html',
                         profissional=profissional,
                         usuario=usuario)

@profissional_bp.route('/conta/excluir', methods=['POST'])
def excluir_conta():
    """Excluir conta do profissional"""
    if 'usuario_id' not in session or session.get('usuario_tipo') != 'profissional':
        flash("Acesso não autorizado.", "error")
        return redirect(url_for('auth.login'))
    
    usuario = Usuario.query.get(session['usuario_id'])
    profissional = Profissional.query.filter_by(usuario_id=usuario.id).first()
    
    if not profissional:
        flash("Profissional não encontrado.", "error")
        return redirect(url_for('home'))
    
    try:
        senha = request.form.get('senha_confirmacao')
        if not usuario.check_senha(senha):
            flash('Senha incorreta', 'error')
            return redirect(url_for('profissional.meu_perfil'))
        
        db.session.delete(profissional)
        db.session.delete(usuario)
        db.session.commit()
        
        session.clear()
        flash('Sua conta foi excluída com sucesso', 'info')
        return redirect(url_for('auth.login'))
        
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao excluir conta: {str(e)}', 'error')
        return redirect(url_for('profissional.meu_perfil'))

