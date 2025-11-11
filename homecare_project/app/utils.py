import secrets
import string
from flask_mail import Mail, Message
from app.models import Usuario, db  # importa o modelo e o banco

# =====================================
# 🔹 Funções auxiliares já existentes
# =====================================

def gerar_codigo(tamanho=6):
    """Gera um código numérico"""
    caracteres = string.digits  # Apenas números
    return ''.join(secrets.choice(caracteres) for _ in range(tamanho))

def enviar_email(destino, assunto, corpo):
    """Envia e-mail (implementação básica)"""
    try:
        from flask import current_app
        
        mail = Mail(current_app)
        
        msg = Message(
            assunto,
            recipients=[destino],
            body=corpo,
            sender=current_app.config.get('MAIL_USERNAME')
        )
        
        mail.send(msg)
        return True
    except Exception as e:
        print(f"Erro ao enviar e-mail: {e}")
        return False

# =====================================
# 🔹 NOVA FUNÇÃO: criar usuário admin
# =====================================

def create_admin_user():
    """Cria um usuário admin padrão se ainda não existir"""
    try:
        admin = Usuario.query.filter_by(email='admin@homecare.com').first()
        if not admin:
            novo_admin = Usuario(
                nome='Administrador',
                email='admin@homecare.com',
                tipo='admin'
            )
            # Define senha padrão criptografada
            if hasattr(novo_admin, "set_senha"):
                novo_admin.set_senha("admin123")
            else:
                novo_admin.senha = "admin123"  # fallback se não houver hash
            
            db.session.add(novo_admin)
            db.session.commit()
            print("👤 Usuário admin criado com sucesso (login: admin@homecare.com | senha: admin123)")
        else:
            print("👤 Usuário admin já existe.")
    except Exception as e:
        print(f"⚠️ Erro ao criar usuário admin: {e}")
