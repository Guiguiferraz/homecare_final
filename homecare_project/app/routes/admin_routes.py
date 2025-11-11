from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from app.models import Usuario, Paciente, Profissional, db
from datetime import datetime

# ✅ DEFINIR O BLUEPRINT
admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

# ✅ MIDDLEWARE - Verificar se é admin
@admin_bp.before_request
def require_admin():
    if 'usuario_id' not in session:
        flash('Faça login para acessar esta página', 'error')
        return redirect(url_for('auth.login'))
    
    usuario = Usuario.query.get(session['usuario_id'])
    if not usuario or usuario.tipo != 'admin':
        flash('Acesso restrito para administradores', 'error')
        return redirect(url_for('auth.home'))

# ✅ DASHBOARD ADMIN
@admin_bp.route('/')
def dashboard():
    """Página inicial do admin com profissionais pendentes"""
    try:
        # Estatísticas
        estatisticas = {
            'total_profissionais': Profissional.query.count(),
            'profissionais_ativos': Profissional.query.filter_by(status='ativo').count(),
            'profissionais_pendentes': Profissional.query.filter_by(status='pendente').count(),
            'profissionais_inativos': Profissional.query.filter_by(status='inativo').count(),
            'total_usuarios': Usuario.query.count(),
            'total_pacientes': Paciente.query.count(),
            'total_admins': Usuario.query.filter_by(tipo='admin').count()
        }
        
        # Profissionais pendentes para validação
        profissionais_pendentes = Profissional.query.filter_by(status='pendente')\
            .order_by(Profissional.id.desc())\
            .all()
        
        return render_template('admin/dashboard.html',
                            estatisticas=estatisticas,
                            profissionais_pendentes=profissionais_pendentes)
    
    except Exception as e:
        flash(f'Erro ao carregar dashboard: {str(e)}', 'error')
        return redirect(url_for('auth.home'))

# ✅ ROTA PARA PÁGINA DE VALIDAÇÃO (GET)
@admin_bp.route('/profissional/<int:id>/validar')
def pagina_validar_profissional(id):
    """Página para validar profissional (GET)"""
    try:
        profissional = Profissional.query.get_or_404(id)
        # ✅ CORRIGIDO: template está em profissionais/
        return render_template('admin/validar_profissional.html', profissional=profissional)
    
    except Exception as e:
        flash(f'Erro ao carregar página de validação: {str(e)}', 'error')
        return redirect(url_for('admin.dashboard'))

# ✅ VALIDAR PROFISSIONAL (APROVAR/REJEITAR) - POST
@admin_bp.route('/profissional/<int:id>/validar', methods=['POST'])
def validar_profissional(id):
    """Validação de profissional - Aprovar ou Rejeitar (POST)"""
    try:
        profissional = Profissional.query.get_or_404(id)
        
        acao = request.form.get('acao')
        observacoes = request.form.get('observacoes', '')
        
        if acao == 'aprovar':
            profissional.status = 'ativo'
            profissional.usuario.ativo = True
            profissional.usuario.confirmado = True
            flash(f'Profissional {profissional.nome_completo} aprovado com sucesso!', 'success')
            
        elif acao == 'rejeitar':
            profissional.status = 'inativo'
            profissional.usuario.ativo = False
            flash(f'Profissional {profissional.nome_completo} rejeitado.', 'warning')
        
        db.session.commit()
        return redirect(url_for('admin.listar_profissionais'))
    
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao validar profissional: {str(e)}', 'error')
        return redirect(url_for('admin.listar_profissionais'))

# ✅ LISTAR PROFISSIONAIS
@admin_bp.route('/profissionais')
def listar_profissionais():
    """Lista todos os profissionais"""
    try:
        profissionais = Profissional.query.order_by(Profissional.id.desc()).all()
        
        # ✅ ADICIONAR ESTATÍSTICAS
        estatisticas = {
            'total': Profissional.query.count(),
            'ativos': Profissional.query.filter_by(status='ativo').count(),
            'pendentes': Profissional.query.filter_by(status='pendente').count(),
            'inativos': Profissional.query.filter_by(status='inativo').count()
        }
        
        return render_template('admin/visualizar_profissionais.html', 
                            profissionais=profissionais,
                            estatisticas=estatisticas)  # ✅ AGORA PASSA ESTATISTICAS
    
    except Exception as e:
        flash(f'Erro ao carregar lista de profissionais: {str(e)}', 'error')
        return redirect(url_for('admin.dashboard'))

# ✅ VISUALIZAR PROFISSIONAL
@admin_bp.route('/profissional/<int:id>')
def visualizar_profissional(id):
    """Visualizar detalhes do profissional"""
    try:
        profissional = Profissional.query.get_or_404(id)
        return render_template('profissionais/visualizar_profissional.html', profissional=profissional)
    
    except Exception as e:
        flash(f'Erro ao carregar dados do profissional: {str(e)}', 'error')
        return redirect(url_for('admin.listar_profissionais'))

# ✅ ATIVAR PROFISSIONAL
@admin_bp.route('/profissional/<int:id>/ativar')
def ativar_profissional(id):
    """Ativar profissional"""
    try:
        profissional = Profissional.query.get_or_404(id)
        profissional.status = 'ativo'
        profissional.usuario.ativo = True
        
        db.session.commit()
        flash(f'Profissional {profissional.nome_completo} ativado com sucesso!', 'success')
        return redirect(url_for('admin.listar_profissionais'))
    
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao ativar profissional: {str(e)}', 'error')
        return redirect(url_for('admin.listar_profissionais'))

# ✅ DESATIVAR PROFISSIONAL
@admin_bp.route('/profissional/<int:id>/desativar')
def desativar_profissional(id):
    """Desativar profissional"""
    try:
        profissional = Profissional.query.get_or_404(id)
        profissional.status = 'inativo'
        profissional.usuario.ativo = False
        
        db.session.commit()
        flash(f'Profissional {profissional.nome_completo} desativado.', 'warning')
        return redirect(url_for('admin.listar_profissionais'))
    
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao desativar profissional: {str(e)}', 'error')
        return redirect(url_for('admin.listar_profissionais'))

# ✅ CRIAR PROFISSIONAIS DE TESTE (OPCIONAL)
@admin_bp.route('/criar-profissionais-teste')
def criar_profissionais_teste():
    """Rota para criar profissionais de teste"""
    try:
        # Verificar se já existem profissionais
        if Profissional.query.count() > 0:
            flash('Profissionais já existem no sistema!', 'info')
            return redirect(url_for('admin.listar_profissionais'))
        
        # Dados dos profissionais de teste
        profissionais_teste = [
            {
                'email': 'medico@teste.com',
                'senha': '123456',
                'nome': 'Dr. João Silva',
                'cpf': '111.222.333-44',
                'data_nascimento': '1980-05-15',
                'telefone': '(11) 99999-9999',
                'tipo_profissional': 'medico',
                'registro': 'CRM/SP 123456',
                'especialidade': 'Cardiologia',
                'anos_experiencia': 10,
                'status': 'pendente'
            },
            {
                'email': 'enfermeiro@teste.com',
                'senha': '123456',
                'nome': 'Enf. Maria Santos',
                'cpf': '222.333.444-55',
                'data_nascimento': '1985-08-20',
                'telefone': '(11) 88888-8888',
                'tipo_profissional': 'enfermeiro',
                'registro': 'COREN/SP 654321',
                'especialidade': 'UTI',
                'anos_experiencia': 8,
                'status': 'pendente'
            }
        ]
        
        for prof_data in profissionais_teste:
            # Verificar se usuário já existe
            if Usuario.query.filter_by(email=prof_data['email']).first():
                continue
            
            # Criar usuário
            usuario = Usuario(
                email=prof_data['email'],
                tipo='profissional',
                ativo=True if prof_data['status'] == 'ativo' else False,
                confirmado=True if prof_data['status'] == 'ativo' else False
            )
            usuario.set_senha(prof_data['senha'])
            
            # Criar profissional
            profissional = Profissional(
                usuario=usuario,
                nome_completo=prof_data['nome'],
                cpf=prof_data['cpf'],
                data_nascimento=datetime.strptime(prof_data['data_nascimento'], '%Y-%m-%d').date(),
                telefone=prof_data['telefone'],
                tipo_profissional=prof_data['tipo_profissional'],
                registro_profissional=prof_data['registro'],
                especialidade=prof_data['especialidade'],
                anos_experiencia=prof_data['anos_experiencia'],
                status=prof_data['status']
            )
            
            db.session.add(usuario)
            db.session.add(profissional)
        
        db.session.commit()
        flash('Profissionais de teste criados com sucesso!', 'success')
        return redirect(url_for('admin.listar_profissionais'))
        
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao criar profissionais de teste: {str(e)}', 'error')
        return redirect(url_for('admin.dashboard'))