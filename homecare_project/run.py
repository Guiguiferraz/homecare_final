from app import create_app, db 

app = create_app()

def find_available_port(start_port=5000, end_port=5010):
    """Encontra a primeira porta livre entre start_port e end_port"""
    import socket
    for port in range(start_port, end_port + 1):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind(('127.0.0.1', port))
                return port
        except OSError:
            continue
    return start_port  # fallback se todas estiverem ocupadas

if __name__ == '__main__':
    with app.app_context():
        # Cria todas as tabelas que ainda não existem
        db.create_all()

        # Importa e cria o usuário admin dentro do contexto do app
        from app.__init__ import create_admin_user
        create_admin_user()

        print("✅ Banco recriado com estrutura atualizada!")

    # Inicia o servidor Flask
    port = find_available_port()
    print(f"🎯 Servidor rodando em: http://127.0.0.1:{port}")
    app.run(debug=True, host='127.0.0.1', port=port)
