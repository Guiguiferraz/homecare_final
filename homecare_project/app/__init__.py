from flask import Flask, redirect, url_for, render_template, session
from flask_migrate import Migrate
from .models import db  # garante a única instância do SQLAlchemy

def create_app():
    app = Flask(__name__)
    app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:Guiguiferraz016%40@localhost/homecare_banco'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SECRET_KEY'] = 'sua_chave_secreta_homecare_2025'

    # Inicializar SQLAlchemy com o app
    db.init_app(app)

    # Inicializar Flask-Migrate
    Migrate(app, db)

    # Registrar blueprints
    from .routes.auth_routes import auth_bp
    from .routes.paciente_routes import paciente_bp
    from .routes.profissional_routes import profissional_bp
    from .routes.agendamento_routes import agendamento_bp
    from .routes.admin_routes import admin_bp

    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(paciente_bp, url_prefix='/paciente')
    app.register_blueprint(profissional_bp, url_prefix='/profissional')
    app.register_blueprint(agendamento_bp, url_prefix='/agendamentos')
    app.register_blueprint(admin_bp, url_prefix='/admin')

    # ✅ CRIAR ADMIN NO PRIMEIRO ACESSO
    with app.app_context():
        create_admin_user()

    # === ROTA HOME ===
    @app.route('/home')
    def home():
        if 'usuario_id' not in session:
            return redirect(url_for('auth.login'))

        usuario_tipo = session.get('usuario_tipo')
        usuario_nome = session.get('usuario_nome')

        return render_template('home.html', 
                               usuario_nome=usuario_nome, 
                               usuario_tipo=usuario_tipo)

    # Rota principal
    @app.route('/')
    def index():
        if 'usuario_id' in session:
            return redirect(url_for('home'))
        else:
            return redirect(url_for('auth.login'))

    return app


# ✅ FUNÇÃO PARA CRIAR USUÁRIO ADMIN
def create_admin_user():
    """Cria um usuário admin se não existir"""
    from app.models import Usuario

    try:
        admin = Usuario.query.filter_by(email='admin@homecare.com').first()
        if not admin:
            admin = Usuario(
                email='admin@homecare.com',
                tipo='admin',
                ativo=True
            )
            admin.set_senha('admin123')
            db.session.add(admin)
            db.session.commit()
            print("✅ Usuário admin criado: admin@homecare.com / admin123")
        else:
            print("✅ Usuário admin já existe")
    except Exception as e:
        print(f"❌ Erro ao criar admin: {e}")