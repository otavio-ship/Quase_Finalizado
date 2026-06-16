import os
import random
import threading
from flask import request, jsonify
from werkzeug.utils import secure_filename
from main import app
from config import get_db_connection
from funcao import (
    criptografar,
    enviando_email,
    verificar_senha,
    gerar_codigo,
    checar_senha  # ✅ Reimportado para validar login
)


# Configuração de Pasta de Upload para Usuários e Lanches
UPLOAD_FOLDER_USUARIOS = os.path.join(app.config.get('UPLOAD_FOLDER', 'uploads'), "usuarios")
UPLOAD_FOLDER_LANCHES = os.path.join(app.config.get('UPLOAD_FOLDER', 'uploads'), "lanches")

for pasta in [UPLOAD_FOLDER_USUARIOS, UPLOAD_FOLDER_LANCHES]:
    if not os.path.exists(pasta):
        os.makedirs(pasta)


def validar_conexao(con):
    if con is None:
        return False
    return True


def _extrair_numero_mesa(valor):
    if valor is None:
        return None

    if isinstance(valor, (int, float)):
        return int(valor)

    texto = str(valor).strip()
    numeros = ''.join(caractere for caractere in texto if caractere.isdigit())

    if not numeros:
        return None

    return int(numeros)


def _normalizar_mesa(row):
    return {
        'id': row[0],
        'numero': row[1],
        'nome': f"Mesa {row[1]}",
        'status': row[2] or 'livre',
        'data_abertura': str(row[3]) if row[3] else None,
        'hora_abertura': str(row[4]) if row[4] else None
    }


def _fetchone(cur):
    rows = cur.fetchall()
    return rows[0] if rows else None


def _ler_dados_formulario():
    dados_json = request.get_json(silent=True)
    if isinstance(dados_json, dict):
        return dados_json
    return request.form.to_dict(flat=True)


def _salvar_foto_usuario(id_usuario, foto):
    if not foto or not getattr(foto, 'filename', None):
        return None

    nome_seguro = secure_filename(foto.filename)
    extensao = os.path.splitext(nome_seguro)[1].lower() or '.png'
    nome_arquivo = f'perfil_{id_usuario}{extensao}'

    for arquivo_antigo in os.listdir(UPLOAD_FOLDER_USUARIOS):
        if arquivo_antigo.startswith(f'perfil_{id_usuario}.'):
            os.remove(os.path.join(UPLOAD_FOLDER_USUARIOS, arquivo_antigo))

    caminho = os.path.join(UPLOAD_FOLDER_USUARIOS, nome_arquivo)
    foto.save(caminho)
    return nome_arquivo


@app.route('/criar_usuario', methods=['POST'])
def criar_usuario():
    con = get_db_connection()

    if not validar_conexao(con):
        return jsonify({
            "erro": "Falha ao conectar ao banco de dados."
        }), 500

    cur = con.cursor()

    try:
        nome = request.form.get('nome')
        email = request.form.get('email')
        senha = request.form.get('senha')
        tipo_nome = request.form.get('tipo', 'garcom').lower()
        foto = request.files.get('foto')

        if not nome or not email or not senha:
            return jsonify({
                'erro': 'Nome, Email e Senha são obrigatórios.'
            }), 400

        erro_senha = verificar_senha(senha)
        if erro_senha:
            return jsonify({'erro': erro_senha}), 400

        if tipo_nome == 'admin':
            id_tipo = 1
        elif tipo_nome == 'garcom':
            id_tipo = 2
        else:
            return jsonify({
                'erro': 'Tipo inválido. Use admin ou garcom.'
            }), 400

        cur.execute(
            "SELECT ID_USUARIO FROM USUARIO WHERE EMAIL = ?",
            (email,)
        )

        if cur.fetchone():
            return jsonify({
                'erro': 'E-mail já cadastrado.'
            }), 409

        senha_hash = criptografar(senha)

        # Código aleatório de 6 dígitos
        codigo_confirmacao = gerar_codigo()

        # Deixa os BOOLEAN usarem os DEFAULT da tabela
        cur.execute("""
            INSERT INTO USUARIO (
                NOME,
                EMAIL,
                SENHA,
                ID_TIPO,
                TIPO_NOME
            )
            VALUES (?, ?, ?, ?, ?)
            RETURNING ID_USUARIO
        """, (
            nome,
            email,
            senha_hash,
            id_tipo,
            tipo_nome
        ))

        id_usuario = cur.fetchone()[0]

        if foto:
            caminho_foto = os.path.join(
                UPLOAD_FOLDER_USUARIOS,
                f"perfil_{id_usuario}.png"
            )
            foto.save(caminho_foto)

        cur.execute("""
            INSERT INTO CONFIRMAR_CODIGO (
                ID_USUARIO,
                CODIGO
            )
            VALUES (?, ?)
        """, (
            id_usuario,
            codigo_confirmacao
        ))

        con.commit()

        assunto = "Confirmação de Cadastro"

        corpo = f"""
Olá, {nome}!

Seu código de confirmação é:

{codigo_confirmacao}

Digite este código para ativar sua conta.
"""

        threading.Thread(
            target=enviando_email,
            args=(email, assunto, corpo)
        ).start()

        return jsonify({
            "mensagem": "Usuário criado com sucesso.",
            "id_usuario": id_usuario,
            "codigo": codigo_confirmacao
        }), 201

    except Exception as e:
        con.rollback()
        return jsonify({
            "erro": f"Erro no banco: {str(e)}"
        }), 500

    finally:
        con.close()

# ---------------------------------------------------------
# ROTA: CONFIRMAR CÓDIGO
# ---------------------------------------------------------
@app.route('/confirmar_codigo', methods=['POST'])
def confirmar_codigo():
    con = get_db_connection()
    if not validar_conexao(con):
        return jsonify({"erro": "Falha ao conectar ao banco de dados"}), 500

    cur = con.cursor()

    try:
        dados = request.get_json(silent=True) or request.form

        email = dados.get('email')
        codigo = dados.get('codigo')

        if not email or not codigo:
            return jsonify({'erro': 'Email e código são obrigatórios.'}), 400

        cur.execute("SELECT ID_USUARIO FROM USUARIO WHERE EMAIL = ?", (email,))
        resultado_usuario = cur.fetchone()

        if not resultado_usuario:
            return jsonify({'erro': 'Usuário não encontrado.'}), 404

        id_usuario = resultado_usuario[0]

        cur.execute("""
            SELECT UTILIZADO
            FROM CONFIRMAR_CODIGO
            WHERE ID_USUARIO = ? AND CODIGO = ?
        """, (id_usuario, codigo))

        resultado = cur.fetchone()

        if not resultado:
            return jsonify({'erro': 'Código inválido.'}), 400

        if resultado[0]:
            return jsonify({'erro': 'Código já utilizado.'}), 400

        cur.execute(
            "UPDATE USUARIO SET CONTA_CONFIRMADA = TRUE WHERE ID_USUARIO = ?",
            (id_usuario,)
        )

        cur.execute("""
            UPDATE CONFIRMAR_CODIGO
            SET UTILIZADO = TRUE
            WHERE ID_USUARIO = ? AND CODIGO = ?
        """, (id_usuario, codigo))

        con.commit()

        return jsonify({'mensagem': 'Conta confirmada com sucesso!'}), 200

    except Exception as e:
        con.rollback()
        return jsonify({'erro': f'Erro ao confirmar código: {str(e)}'}), 500
    finally:
        con.close()


# ---------------------------------------------------------
# ROTA: VERIFICAR CÓDIGO (para recuperação de senha)
# ---------------------------------------------------------
@app.route('/verificar_codigo', methods=['POST'])
def verificar_codigo_route():
    con = get_db_connection()
    if not validar_conexao(con):
        return jsonify({"success": False, "erro": "Falha ao conectar ao banco de dados"}), 500

    cur = con.cursor()
    try:
        dados = request.get_json(silent=True) or request.form
        email = dados.get('email')
        codigo = dados.get('codigo')

        if not email or not codigo:
            return jsonify({'success': False, 'erro': 'Email e código são obrigatórios.'}), 400

        cur.execute("SELECT ID_USUARIO FROM USUARIO WHERE EMAIL = ?", (email,))
        resultado_usuario = cur.fetchone()
        if not resultado_usuario:
            return jsonify({'success': False, 'erro': 'Usuário não encontrado.'}), 404

        id_usuario = resultado_usuario[0]

        cur.execute("""
            SELECT UTILIZADO FROM CODIGOS
            WHERE ID_USUARIO = ? AND CODIGO = ? AND TIPO = ?
        """, (id_usuario, codigo, 'RECUPERACAO_SENHA'))

        resultado_codigo = cur.fetchone()

        if not resultado_codigo:
            return jsonify({'success': False, 'erro': 'Código inválido.'}), 400

        if resultado_codigo[0]:
            return jsonify({'success': False, 'erro': 'Código já utilizado.'}), 400

        return jsonify({'success': True}), 200

    except Exception as e:
        try:
            con.rollback()
        except:
            pass
        print(f"[ERRO verificar_codigo] {e}")
        return jsonify({'success': False, 'erro': str(e)}), 500
    finally:
        con.close()


# ---------------------------------------------------------
# ROTA: LISTAR USUÁRIOS
# ---------------------------------------------------------
@app.route('/usuarios', methods=['GET'])
def listar_usuarios():
    con = get_db_connection()

    if not validar_conexao(con):
        return jsonify({'erro': 'Falha ao conectar ao banco de dados'}), 500

    try:
        cur = con.cursor()

        cur.execute("""
            SELECT ID_USUARIO, NOME, EMAIL, ID_TIPO, TIPO_NOME,
                   CONTA_CONFIRMADA, BLOQUEADO, TENTATIVAS_LOGIN, ATIVO
            FROM USUARIO
            ORDER BY NOME
        """)

        rows = cur.fetchall()

        usuarios = []
        for r in rows:
            usuarios.append({
                'id': r[0],
                'nome': r[1],
                'email': r[2],
                'id_tipo': r[3],
                'tipo_nome': r[4],
                'conta_confirmada': bool(r[5] or 0),
                'bloqueado': bool(r[6] or 0),
                'tentativas_login': r[7],
                'ativo': bool(r[8] or 0)
            })

        return jsonify(usuarios), 200

    except Exception as e:
        import traceback
        print("[ERRO listar_usuarios]")
        print(traceback.format_exc())

        return jsonify({
            'erro': f'Erro ao listar usuários: {str(e)}'
        }), 500

    finally:
        try:
            con.close()
        except:
            pass

# ---------------------------------------------------------
# ROTA: EDITAR USUÁRIO
# ---------------------------------------------------------
@app.route('/usuarios/<int:id>', methods=['GET'])
def buscar_usuario(id):
    con = get_db_connection()
    if not validar_conexao(con):
        return jsonify({'erro': 'Falha ao conectar ao banco de dados'}), 500

    try:
        cur = con.cursor()
        cur.execute("""
            SELECT ID_USUARIO, NOME, EMAIL, ID_TIPO, TIPO_NOME, ATIVO
            FROM USUARIO
            WHERE ID_USUARIO = ?
        """, (id,))

        row = cur.fetchone()
        if not row:
            return jsonify({'erro': 'Usuário não encontrado.'}), 404

        return jsonify({
            'id': row[0],
            'nome': row[1],
            'email': row[2],
            'id_tipo': row[3],
            'tipo_nome': row[4],
            'ativo': bool(row[5] or 0)
        }), 200
    except Exception as e:
        return jsonify({'erro': f'Erro ao buscar usuário: {str(e)}'}), 500
    finally:
        con.close()


@app.route('/usuarios/<int:id>', methods=['PUT'])
def editar_usuario(id):
    con = get_db_connection()
    if not validar_conexao(con):
        return jsonify({'erro': 'Falha ao conectar ao banco de dados'}), 500

    cur = con.cursor()
    try:
        dados = _ler_dados_formulario()
        foto = request.files.get('foto') if request.files else None

        nome = dados.get('nome')
        email = dados.get('email')
        tipo = dados.get('tipo')

        if not nome or not email:
            return jsonify({'erro': 'Nome e e-mail são obrigatórios.'}), 400

        cur.execute("SELECT ID_USUARIO FROM USUARIO WHERE ID_USUARIO = ?", (id,))
        if not cur.fetchone():
            return jsonify({'erro': 'Usuário não encontrado.'}), 404

        if tipo and tipo.lower() == 'admin':
            id_tipo = 1
            tipo_nome = 'admin'
        else:
            id_tipo = 2
            tipo_nome = 'garcom'

        ativo = dados.get('ativo')
        if ativo is not None:
            ativo_val = 1 if ativo in ['true', '1', True, 1] else 0
        else:
            ativo_val = 1

        cur.execute("""
            UPDATE USUARIO
            SET NOME = ?, EMAIL = ?, ID_TIPO = ?, TIPO_NOME = ?, ATIVO = ?
            WHERE ID_USUARIO = ?
        """, (nome.strip(), email.strip(), id_tipo, tipo_nome, ativo_val, id))

        if foto:
            _salvar_foto_usuario(id, foto)

        con.commit()

        return jsonify({'mensagem': 'Usuário atualizado com sucesso.'}), 200
    except Exception as e:
        con.rollback()
        return jsonify({'erro': f'Erro ao atualizar usuário: {str(e)}'}), 500
    finally:
        con.close()


# ---------------------------------------------------------
# ROTA: EXCLUIR USUÁRIO
# ---------------------------------------------------------
@app.route('/excluir_usuario/<int:id>', methods=['DELETE'])
def excluir_usuario(id):
    con = get_db_connection()
    if not validar_conexao(con):
        return jsonify({'erro': 'Falha ao conectar ao banco de dados'}), 500

    cur = con.cursor()
    try:
        cur.execute("SELECT ID_USUARIO FROM USUARIO WHERE ID_USUARIO = ?", (id,))
        if not cur.fetchone():
            return jsonify({'erro': 'Usuário não encontrado.'}), 404

        cur.execute("DELETE FROM CONFIRMAR_CODIGO WHERE ID_USUARIO = ?", (id,))
        cur.execute("DELETE FROM USUARIO WHERE ID_USUARIO = ?", (id,))
        con.commit()

        caminho_foto = os.path.join(UPLOAD_FOLDER_USUARIOS, f"perfil_{id}.jpg")
        try:
            if os.path.exists(caminho_foto):
                os.remove(caminho_foto)
        except Exception:
            pass

        return jsonify({'mensagem': 'Usuário excluído com sucesso.'}), 200
    except Exception as e:
        con.rollback()
        return jsonify({'erro': f'Erro ao excluir usuário: {str(e)}'}), 500
    finally:
        con.close()


# ---------------------------------------------------------
# ROTA: LOGIN USUÁRIO
# ---------------------------------------------------------
@app.route('/login_usuario', methods=['POST'])
def login_usuario():
    con = get_db_connection()
    if not validar_conexao(con):
        return jsonify({"erro": "Falha ao conectar ao banco de dados"}), 500

    cur = con.cursor()
    dados = request.get_json(silent=True) or request.form
    email = dados.get('email')
    senha = dados.get('senha')

    try:
        if not email or not senha:
            return jsonify({'erro': 'Email e senha são obrigatórios.'}), 400

        cur.execute("""
            SELECT ID_USUARIO, SENHA, NOME, ID_TIPO, TIPO_NOME, CONTA_CONFIRMADA, BLOQUEADO, TENTATIVAS_LOGIN, ATIVO
            FROM USUARIO WHERE EMAIL = ?
        """, (email,))

        resultado = cur.fetchone()

        if not resultado:
            return jsonify({'erro': 'Usuário não encontrado.'}), 404

        (id_usuario, senha_hash, nome, id_tipo, tipo_nome, confirmado, bloqueado, tentativas, ativo) = resultado

        if not ativo:
            return jsonify({'erro': 'Usuário desativado.'}), 403

        if bloqueado:
            return jsonify({'erro': 'Conta bloqueada por excesso de tentativas. Recupere sua senha.'}), 403

        if not confirmado:
            return jsonify({'erro': 'E-mail não confirmado. Verifique sua caixa de entrada.'}), 403

        # ✅ Validação da senha
        if not checar_senha(senha, senha_hash):
            if id_tipo == 1:
                # Admin nunca é bloqueado - apenas mostra erro
                return jsonify({'erro': 'Senha incorreta.'}), 401

            tentativas += 1

            if tentativas >= 3:
                cur.execute("""
                    UPDATE USUARIO
                    SET BLOQUEADO = ?, TENTATIVAS_LOGIN = ?
                    WHERE ID_USUARIO = ?
                """, (True, tentativas, id_usuario))
                con.commit()

                return jsonify({
                    'erro': 'Senha incorreta. Conta bloqueada após 3 tentativas.'
                }), 403

            cur.execute("""
                UPDATE USUARIO SET TENTATIVAS_LOGIN = ?
                WHERE ID_USUARIO = ?
            """, (tentativas, id_usuario))
            con.commit()

            restantes = 3 - tentativas
            return jsonify({
                'erro': f'Senha incorreta. {restantes} tentativa(s) restante(s) antes do bloqueio.'
            }), 401

        # ✅ Login bem-sucedido: zera tentativas
        cur.execute("""
            UPDATE USUARIO SET TENTATIVAS_LOGIN = 0
            WHERE ID_USUARIO = ?
        """, (id_usuario,))
        con.commit()

        # ✅ Login bem-sucedido: zera tentativas
        cur.execute("""
            UPDATE USUARIO SET TENTATIVAS_LOGIN = 0
            WHERE ID_USUARIO = ?
        """, (id_usuario,))
        con.commit()



        redirect_url = "/dashboard-usuario" if tipo_nome and tipo_nome.lower() == "admin" else "/"

        return jsonify({
            "mensagem": "Login realizado com sucesso!",
            "id_usuario": id_usuario,
            "nome": nome,
            "tipo": tipo_nome,
            "redirect_url": redirect_url
        }), 200

    except Exception as e:
        return jsonify({'erro': f'Erro no login: {str(e)}'}), 500
    finally:
        con.close()


@app.route('/esqueceu_senha', methods=['POST'])
def esqueceu_senha():

    con = get_db_connection()

    if not validar_conexao(con):
        return jsonify({
            "erro": "Falha ao conectar ao banco de dados."
        }), 500

    cur = con.cursor()

    try:

        dados = request.get_json(silent=True) or request.form

        email = dados.get('email')

        if not email:
            return jsonify({
                'erro': 'O e-mail é obrigatório.'
            }), 400

        print(f"[DEBUG] Email recebido: {email}")

        cur.execute(
            "SELECT ID_USUARIO, NOME FROM USUARIO WHERE EMAIL = ?",
            (email,)
        )

        usuario = cur.fetchone()

        if not usuario:
            return jsonify({
                'erro': 'Usuário não encontrado.'
            }), 404

        id_usuario = usuario[0]
        nome_usuario = usuario[1]

        print(f"[DEBUG] Usuário encontrado: {id_usuario}")

        codigo = gerar_codigo()

        print(f"[DEBUG] Código gerado: {codigo}")

        cur.execute("""
            INSERT INTO CODIGOS (
                ID_USUARIO,
                CODIGO,
                TIPO,
                UTILIZADO
            )
            VALUES (?, ?, ?, ?)
        """, (
            id_usuario,
            codigo,
            'RECUPERACAO_SENHA',
            False
        ))

        print("[DEBUG] Código salvo no banco")

        con.commit()

        assunto = "Recuperação de Senha"

        corpo = f"""
Olá {nome_usuario},

Seu código de recuperação é:

{codigo}

Digite este código para redefinir sua senha.
"""

        try:
            enviando_email(
                email,
                assunto,
                corpo
            )

            print("[DEBUG] Email enviado")

        except Exception as erro_email:
            print(f"[ERRO EMAIL] {str(erro_email)}")

            return jsonify({
                "erro": f"Erro ao enviar email: {str(erro_email)}"
            }), 500

        return jsonify({
            "mensagem": "Código enviado com sucesso."
        }), 200

    except Exception as e:

        import traceback
        print(traceback.format_exc())

        con.rollback()

        return jsonify({
            'erro': f'Erro no banco: {str(e)}'
        }), 500

    finally:
        con.close()


# ---------------------------------------------------------
# ROTA: REDEFINIR SENHA
# ---------------------------------------------------------
@app.route('/redefinir_senha', methods=['POST'])
def redefinir_senha():
    con = get_db_connection()
    if not validar_conexao(con):
        return jsonify({"erro": "Falha ao conectar ao banco de dados"}), 500

    cur = con.cursor()

    try:
        dados = request.get_json(silent=True) or request.form
        email = dados.get('email')
        codigo = dados.get('codigo')
        nova_senha = dados.get('nova_senha')

        if not email or not codigo or not nova_senha:
            return jsonify({'erro': 'Email, código e nova senha são obrigatórios.'}), 400

        erro_senha = verificar_senha(nova_senha)
        if erro_senha:
            return jsonify({'erro': erro_senha}), 400

        cur.execute("SELECT ID_USUARIO FROM USUARIO WHERE EMAIL = ?", (email,))
        resultado_usuario = cur.fetchone()

        if not resultado_usuario:
            return jsonify({'erro': 'Usuário não encontrado.'}), 404

        id_usuario = resultado_usuario[0]

        cur.execute("""
            SELECT UTILIZADO FROM CODIGOS
            WHERE ID_USUARIO = ? AND CODIGO = ? AND TIPO = ?
        """, (id_usuario, codigo, 'RECUPERACAO_SENHA'))

        resultado_codigo = cur.fetchone()

        if not resultado_codigo:
            return jsonify({'erro': 'Código inválido.'}), 400

        if resultado_codigo[0]:
            return jsonify({'erro': 'Código já foi utilizado.'}), 400

        nova_senha_hash = criptografar(nova_senha)

        cur.execute("""
            INSERT INTO HISTORICO_SENHAS (ID_USUARIO, SENHA_HASH)
            VALUES (?, ?)
        """, (id_usuario, nova_senha_hash))

        cur.execute(
            "UPDATE USUARIO SET SENHA = ?, BLOQUEADO = 0, TENTATIVAS_LOGIN = 0 WHERE ID_USUARIO = ?",
            (nova_senha_hash, id_usuario)
        )

        cur.execute("""
            UPDATE CODIGOS SET UTILIZADO = 1
            WHERE ID_USUARIO = ? AND CODIGO = ?
        """, (id_usuario, codigo))

        con.commit()

        return jsonify({'mensagem': 'Senha redefinida com sucesso!'}), 200

    except Exception as e:
        import traceback
        print(f"[ERRO redefinir_senha] {traceback.format_exc()}")
        try:
            con.rollback()
        except Exception as e2:
            print(f"[ERRO] Erro no rollback: {str(e2)}")
        return jsonify({'erro': f'Erro ao redefinir senha: {str(e)}'}), 500
    finally:
        try:
            con.close()
        except:
            pass


# ---------------------------------------------------------
# ROTA: CADASTRAR MESA
# ---------------------------------------------------------
@app.route('/mesas', methods=['POST'])
def criar_mesa():
    con = get_db_connection()
    if not validar_conexao(con):
        return jsonify({'erro': 'Falha ao conectar ao banco de dados'}), 500

    cur = con.cursor()
    try:
        dados = request.get_json(silent=True) or request.form.to_dict(flat=True)
        nome = str(dados.get('nome') or dados.get('numero') or '').strip()
        numero = _extrair_numero_mesa(dados.get('numero') if dados.get('numero') is not None else nome)

        if not numero:
            return jsonify({'erro': 'Informe o número da mesa.'}), 400

        status = str(dados.get('status') or 'livre').strip().lower()
        if status not in ['livre', 'ocupada']:
            status = 'livre'

        cur.execute("SELECT ID_MESA FROM MESAS WHERE NUMERO = ?", (numero,))
        if cur.fetchone():
            return jsonify({'erro': 'Esta mesa já está cadastrada.'}), 409

        cur.execute("""
            INSERT INTO MESAS (
                NUMERO,
                STATUS,
                DATA_ABERTURA,
                HORA_ABERTURA
            )
            VALUES (?, ?, CURRENT_DATE, CURRENT_TIME)
            RETURNING ID_MESA, NUMERO, STATUS, DATA_ABERTURA, HORA_ABERTURA
        """, (numero, status))

        row = cur.fetchone()
        con.commit()

        return jsonify(_normalizar_mesa(row)), 201

    except Exception as e:
        con.rollback()
        return jsonify({'erro': f'Erro ao cadastrar mesa: {str(e)}'}), 500
    finally:
        try:
            con.close()
        except:
            pass


# ---------------------------------------------------------
# ROTA: LISTAR MESAS
# ---------------------------------------------------------
@app.route('/mesas', methods=['GET'])
def listar_mesas():
    con = get_db_connection()
    if not validar_conexao(con):
        return jsonify({'erro': 'Falha ao conectar ao banco de dados'}), 500

    try:
        cur = con.cursor()

        cur.execute("""
            SELECT ID_MESA, NUMERO, STATUS, DATA_ABERTURA, HORA_ABERTURA
            FROM MESAS
            ORDER BY NUMERO
        """)

        rows = cur.fetchall()

        mesas = []
        for r in rows:
            mesas.append(_normalizar_mesa(r))

        return jsonify(mesas), 200

    except Exception as e:
        import traceback
        print("[ERRO listar_mesas]")
        print(traceback.format_exc())
        return jsonify({
            'erro': f'Erro ao listar mesas: {str(e)}'
        }), 500

    finally:
        try:
            con.close()
        except:
            pass


# ---------------------------------------------------------
# ROTA: BUSCAR MESA
# ---------------------------------------------------------
@app.route('/mesas/<int:id>', methods=['GET'])
def buscar_mesa(id):
    con = get_db_connection()
    if not validar_conexao(con):
        return jsonify({'erro': 'Falha ao conectar ao banco de dados'}), 500

    cur = con.cursor()
    try:
        cur.execute("""
            SELECT ID_MESA, NUMERO, STATUS, DATA_ABERTURA, HORA_ABERTURA
            FROM MESAS
            WHERE ID_MESA = ?
        """, (id,))

        row = cur.fetchone()

        if not row:
            return jsonify({'erro': 'Mesa não encontrada.'}), 404

        return jsonify(_normalizar_mesa(row)), 200

    except Exception as e:
        return jsonify({'erro': f'Erro ao buscar mesa: {str(e)}'}), 500
    finally:
        try:
            con.close()
        except:
            pass


# ---------------------------------------------------------
# ROTA: EDITAR MESA
# ---------------------------------------------------------
@app.route('/mesas/<int:id>', methods=['PUT'])
def editar_mesa(id):
    con = get_db_connection()
    if not validar_conexao(con):
        return jsonify({'erro': 'Falha ao conectar ao banco de dados'}), 500

    cur = con.cursor()
    try:
        dados = request.get_json(silent=True) or request.form.to_dict(flat=True)

        nome = str(dados.get('nome') or '').strip()
        numero = _extrair_numero_mesa(dados.get('numero') if dados.get('numero') is not None else nome)
        status = str(dados.get('status') or 'livre').strip().lower()

        if status not in ['livre', 'ocupada']:
            status = 'livre'

        cur.execute("SELECT ID_MESA FROM MESAS WHERE ID_MESA = ?", (id,))
        if not cur.fetchone():
            return jsonify({'erro': 'Mesa não encontrada.'}), 404

        if numero:
            cur.execute("SELECT ID_MESA FROM MESAS WHERE NUMERO = ? AND ID_MESA <> ?", (numero, id))
            if cur.fetchone():
                return jsonify({'erro': 'Este número de mesa já está cadastrado.'}), 409

        cur.execute("""
            UPDATE MESAS
            SET STATUS = ?, NUMERO = COALESCE(?, NUMERO)
            WHERE ID_MESA = ?
        """, (status, numero, id))

        con.commit()

        cur.execute("""
            SELECT ID_MESA, NUMERO, STATUS, DATA_ABERTURA, HORA_ABERTURA
            FROM MESAS
            WHERE ID_MESA = ?
        """, (id,))

        return jsonify(_normalizar_mesa(cur.fetchone())), 200

    except Exception as e:
        con.rollback()
        return jsonify({'erro': f'Erro ao atualizar mesa: {str(e)}'}), 500
    finally:
        con.close()


# ---------------------------------------------------------
# ROTA: PEDIDOS DA MESA
# ---------------------------------------------------------
@app.route('/mesas/<int:id_mesa>/pedidos', methods=['GET'])
def pedidos_da_mesa_rota_mesa(id_mesa):
    return pedidos_da_mesa(id_mesa)


@app.route('/pedidos/mesa/<int:id_mesa>', methods=['GET'])
def pedidos_da_mesa(id_mesa):
    con = get_db_connection()
    if not validar_conexao(con):
        return jsonify({'erro': 'Falha ao conectar ao banco de dados'}), 500

    cur = con.cursor()
    try:
        try:
            cur.execute("""
                SELECT
                    P.ID,
                    P.MESA_ID,
                    P.STATUS,
                    COALESCE(SUM(IP.QUANTIDADE * IP.PRECO_UNITARIO), 0) AS TOTAL,
                    P.DATA_PEDIDO AS DATA_CRIACAO,
                    P.HORA_PEDIDO AS HORA_CRIACAO
                FROM PEDIDOS P
                LEFT JOIN ITENSPEDIDO IP ON IP.PEDIDO_ID = P.ID
                WHERE P.MESA_ID = ?
                GROUP BY P.ID, P.MESA_ID, P.STATUS, P.DATA_PEDIDO, P.HORA_PEDIDO
                ORDER BY P.DATA_PEDIDO DESC, P.HORA_PEDIDO DESC
            """, (id_mesa,))

            rows = cur.fetchall()
        except Exception:
            con.rollback()
            return jsonify([]), 200

        pedidos = []
        for r in rows:
            pedidos.append({
                'id': r[0],
                'id_mesa': r[1],
                'status': r[2],
                'total': float(r[3]) if r[3] else 0,
                'data_criacao': r[4],
                'hora_criacao': r[5]
            })

        return jsonify(pedidos), 200

    except Exception as e:
        return jsonify({'erro': f'Erro ao buscar pedidos: {str(e)}'}), 500
    finally:
        con.close()

# ---------------------------------------------------------
# ROTAS COMPATÍVEIS COM O CÓDIGO ENVIADO
# Usam o schema atual: MESAS, PEDIDOS, ITENSPEDIDO e PRODUTOS
# ---------------------------------------------------------

@app.route('/mesa', methods=['POST'])
def criar_mesa_compat():
    return criar_mesa()


@app.route('/mesa/<int:id>', methods=['GET', 'PUT'])
def mesa_compat(id):
    if request.method == 'GET':
        return buscar_mesa(id)
    return editar_mesa(id)


@app.route('/mesa/<int:id_mesa>', methods=['DELETE'])
def excluir_mesa_compat(id_mesa):
    con = get_db_connection()
    if not validar_conexao(con):
        return jsonify({'erro': 'Falha ao conectar ao banco de dados'}), 500

    cur = con.cursor()
    try:
        cur.execute("SELECT ID_MESA FROM MESAS WHERE ID_MESA = ?", (id_mesa,))
        if not cur.fetchone():
            return jsonify({'erro': 'Mesa não encontrada.'}), 404

        cur.execute("DELETE FROM PEDIDOS WHERE MESA_ID = ?", (id_mesa,))
        cur.execute("DELETE FROM MESAS WHERE ID_MESA = ?", (id_mesa,))
        con.commit()

        return jsonify({'mensagem': 'Mesa excluída com sucesso!'}), 200
    except Exception as e:
        con.rollback()
        return jsonify({'erro': f'Erro ao excluir mesa: {str(e)}'}), 500
    finally:
        try:
            con.close()
        except:
            pass


@app.route('/pedido', methods=['POST'])
def criar_pedido_compat():
    con = get_db_connection()
    if not validar_conexao(con):
        return jsonify({'erro': 'Falha ao conectar ao banco de dados'}), 500

    cur = con.cursor()
    try:
        dados = request.get_json(silent=True)
        if not dados:
            return jsonify({'erro': 'Dados inválidos.'}), 400

        id_mesa = dados.get('id_mesa') or dados.get('mesa_id')
        itens = dados.get('itens')

        if not id_mesa or not itens:
            return jsonify({'erro': 'Mesa e itens são obrigatórios.'}), 400

        cur.execute("SELECT ID_MESA FROM MESAS WHERE ID_MESA = ?", (int(id_mesa),))
        if not cur.fetchone():
            return jsonify({'erro': 'Mesa não encontrada.'}), 404

        valor_total = 0
        itens_completos = []

        for item in itens:
            id_produto = item.get('id_produto') or item.get('produto_id') or item.get('id')
            quantidade = int(item.get('quantidade') or 1)

            cur.execute("SELECT ID, NOME, PRECO FROM PRODUTOS WHERE ID = ? AND ATIVO = TRUE", (int(id_produto),))
            produto = cur.fetchone()
            if not produto:
                return jsonify({'erro': f'Produto {id_produto} não encontrado.'}), 404

            preco_unitario = float(produto[2])
            subtotal = preco_unitario * quantidade
            valor_total += subtotal
            itens_completos.append({
                'id_produto': int(id_produto),
                'quantidade': quantidade,
                'preco_unitario': preco_unitario,
                'subtotal': subtotal
            })

        status_pedido = str(dados.get('status') or 'aberto').strip().lower()
        if status_pedido not in ['aberto', 'pendente', 'preparando', 'pago', 'cancelado']:
            status_pedido = 'aberto'

        print("ANTES ID_PEDIDO")
        cur.execute("SELECT COALESCE(MAX(ID), 0) + 1 FROM PEDIDOS")
        id_pedido = cur.fetchone()[0]
        print("ID_PEDIDO", id_pedido)

        cur.execute("""
            INSERT INTO PEDIDOS (ID, MESA_ID, DATA_PEDIDO, HORA_PEDIDO, STATUS)
            VALUES (?, ?, CURRENT_DATE, CURRENT_TIME, ?)
        """, (id_pedido, int(id_mesa), status_pedido))

        for item in itens_completos:
            cur.execute("SELECT COALESCE(MAX(ID), 0) + 1 FROM ITENSPEDIDO")
            id_item = cur.fetchone()[0]

            cur.execute("""
                INSERT INTO ITENSPEDIDO (ID, PEDIDO_ID, PRODUTO_ID, QUANTIDADE, PRECO_UNITARIO, SUBTOTAL)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                id_item,
                id_pedido,
                item['id_produto'],
                item['quantidade'],
                item['preco_unitario'],
                item['subtotal']
            ))

        cur.execute("UPDATE MESAS SET STATUS = 'ocupada' WHERE ID_MESA = ?", (int(id_mesa),))
        con.commit()

        return jsonify({'mensagem': 'Pedido criado com sucesso!', 'id_pedido': id_pedido, 'valor_total': valor_total}), 201
    except Exception as e:
        con.rollback()
        return jsonify({'erro': f'Erro ao criar pedido: {str(e)}'}), 500
    finally:
        try:
            con.close()
        except:
            pass


@app.route('/mesa/<int:id_mesa>/itens', methods=['GET'])
@app.route('/mesas/<int:id_mesa>/itens', methods=['GET'])
def itens_da_mesa_compat(id_mesa):
    con = get_db_connection()
    if not validar_conexao(con):
        return jsonify({'erro': 'Falha ao conectar ao banco de dados'}), 500

    cur = con.cursor()
    try:
        cur.execute("""
            SELECT
                IP.ID,
                L.NOME,
                IP.QUANTIDADE,
                IP.PRECO_UNITARIO,
                IP.SUBTOTAL,
                IP.PEDIDO_ID,
                P.STATUS
            FROM ITENSPEDIDO IP
            JOIN PEDIDOS P ON P.ID = IP.PEDIDO_ID
            JOIN LANCHES L ON L.ID_LANCHES = IP.PRODUTO_ID
            WHERE P.MESA_ID = ? AND P.STATUS IN ('aberto', 'pendente', 'preparando')
            ORDER BY IP.ID
        """, (id_mesa,))

        rows = cur.fetchall()
        itens = []
        total = 0

        for r in rows:
            subtotal = float(r[4]) if r[4] else 0
            total += subtotal
            itens.append({
                'id_item': r[0],
                'produto': r[1],
                'quantidade': r[2],
                'preco_unitario': float(r[3]) if r[3] else 0,
                'subtotal': subtotal,
                'id_pedido': r[5],
                'status_pedido': r[6]
            })

        return jsonify({'itens': itens, 'total': total}), 200
    except Exception as e:
        return jsonify({'erro': f'Erro ao buscar itens da mesa: {str(e)}'}), 500
    finally:
        try:
            con.close()
        except:
            pass


@app.route('/item_pedido/<int:id_item>', methods=['DELETE'])
def excluir_item_pedido_compat(id_item):
    con = get_db_connection()
    if not validar_conexao(con):
        return jsonify({'erro': 'Falha ao conectar ao banco de dados'}), 500

    cur = con.cursor()
    try:
        cur.execute("""
            SELECT IP.PEDIDO_ID, P.MESA_ID, IP.SUBTOTAL
            FROM ITENSPEDIDO IP
            JOIN PEDIDOS P ON P.ID = IP.PEDIDO_ID
            WHERE IP.ID = ?
        """, (id_item,))
        row = cur.fetchone()
        if not row:
            return jsonify({'erro': 'Item não encontrado.'}), 404

        id_pedido, id_mesa, subtotal = row

        cur.execute("DELETE FROM ITENSPEDIDO WHERE ID = ?", (id_item,))
        cur.execute("DELETE FROM PEDIDOS WHERE ID = ?", (id_pedido,))

        cur.execute("""
            SELECT COUNT(*)
            FROM PEDIDOS
            WHERE MESA_ID = ? AND STATUS IN ('aberto', 'pendente', 'preparando')
        """, (id_mesa,))
        restantes = cur.fetchone()[0]

        if restantes == 0:
            cur.execute("UPDATE MESAS SET STATUS = 'livre' WHERE ID_MESA = ?", (id_mesa,))

        con.commit()
        return jsonify({'mensagem': 'Item removido com sucesso!'}), 200
    except Exception as e:
        con.rollback()
        return jsonify({'erro': f'Erro ao remover item: {str(e)}'}), 500
    finally:
        try:
            con.close()
        except:
            pass


@app.route('/mesa/<int:id_mesa>/pagar', methods=['POST'])
@app.route('/mesas/<int:id_mesa>/pagar', methods=['POST'])
def pagar_mesa_compat(id_mesa):
    con = get_db_connection()
    if not validar_conexao(con):
        return jsonify({'erro': 'Falha ao conectar ao banco de dados'}), 500

    cur = con.cursor()
    try:
        cur.execute("""
            UPDATE PEDIDOS
            SET STATUS = 'pago'
            WHERE MESA_ID = ? AND STATUS IN ('aberto', 'pendente', 'preparando')
        """, (id_mesa,))

        if cur.rowcount == 0:
            return jsonify({'erro': 'Nenhum pedido em aberto para esta mesa.'}), 404

        cur.execute("UPDATE MESAS SET STATUS = 'livre' WHERE ID_MESA = ?", (id_mesa,))
        con.commit()
        return jsonify({'mensagem': 'Mesa marcada como paga e liberada!'}), 200
    except Exception as e:
        con.rollback()
        return jsonify({'erro': f'Erro ao pagar mesa: {str(e)}'}), 500
    finally:
        try:
            con.close()
        except:
            pass


@app.route('/mesa/<int:id_mesa>/pagar_parcial', methods=['POST'])
@app.route('/mesas/<int:id_mesa>/pagar_parcial', methods=['POST'])
def pagar_parcial_compat(id_mesa):
    con = get_db_connection()
    if not validar_conexao(con):
        return jsonify({'erro': 'Falha ao conectar ao banco de dados'}), 500

    cur = con.cursor()
    try:
        dados = request.get_json(silent=True)
        itens = dados.get('itens', []) if dados else []

        if not itens:
            return jsonify({'erro': 'Nenhum item selecionado.'}), 400

        for id_item in itens:
            cur.execute("DELETE FROM ITENSPEDIDO WHERE ID = ?", (int(id_item),))

        cur.execute("""
            SELECT P.ID
            FROM PEDIDOS P
            LEFT JOIN ITENSPEDIDO IP ON IP.PEDIDO_ID = P.ID
            WHERE P.MESA_ID = ? AND P.STATUS IN ('aberto', 'pendente', 'preparando')
            GROUP BY P.ID
            HAVING COUNT(IP.ID) = 0
        """, (id_mesa,))

        pedidos_vazios = [r[0] for r in cur.fetchall()]
        for id_pedido in pedidos_vazios:
            cur.execute("DELETE FROM PEDIDOS WHERE ID = ?", (id_pedido,))

        cur.execute("""
            SELECT COUNT(*)
            FROM PEDIDOS
            WHERE MESA_ID = ? AND STATUS IN ('aberto', 'pendente', 'preparando')
        """, (id_mesa,))
        restantes = cur.fetchone()[0]

        if restantes == 0:
            cur.execute("UPDATE MESAS SET STATUS = 'livre' WHERE ID_MESA = ?", (id_mesa,))

        con.commit()
        return jsonify({'mensagem': 'Pagamento parcial realizado!'}), 200
    except Exception as e:
        con.rollback()
        return jsonify({'erro': f'Erro ao realizar pagamento parcial: {str(e)}'}), 500
    finally:
        try:
            con.close()
        except:
            pass


# ---------------------------------------------------------
# ROTAS DO GARÇOM
# Cardápio, mesas e adição de itens ao pedido da mesa
# ---------------------------------------------------------

@app.route('/garcom/cardapio', methods=['GET'])
def garcom_cardapio():
    con = get_db_connection()
    if not validar_conexao(con):
        return jsonify({'erro': 'Falha ao conectar ao banco de dados'}), 500

    cur = con.cursor()
    try:
        cur.execute("""
            SELECT ID_LANCHES, NOME, DESCRICAO, PRECO, ATIVO
            FROM LANCHES
            WHERE ATIVO = TRUE
            ORDER BY NOME
        """)

        rows = cur.fetchall()
        cardapio = []
        for r in rows:
            cardapio.append({
                'id': r[0],
                'nome': r[1],
                'descricao': r[2],
                'preco': float(r[3]) if r[3] else 0,
                'ativo': bool(r[4])
            })

        return jsonify(cardapio), 200
    except Exception as e:
        return jsonify({'erro': f'Erro ao buscar cardápio: {str(e)}'}), 500
    finally:
        try:
            con.close()
        except:
            pass


@app.route('/garcom/mesas', methods=['GET'])
def garcom_mesas():
    con = get_db_connection()
    if not validar_conexao(con):
        return jsonify({'erro': 'Falha ao conectar ao banco de dados'}), 500

    cur = con.cursor()
    try:
        cur.execute("""
            SELECT ID_MESA, NUMERO, STATUS
            FROM MESAS
            ORDER BY NUMERO
        """)

        rows = cur.fetchall()
        mesas = []
        for r in rows:
            mesas.append({
                'id': r[0],
                'numero': r[1],
                'nome': f"Mesa {r[1]}",
                'status': r[2] or 'livre'
            })

        return jsonify(mesas), 200
    except Exception as e:
        return jsonify({'erro': f'Erro ao buscar mesas: {str(e)}'}), 500
    finally:
        try:
            con.close()
        except:
            pass


@app.route('/garcom/pedido/adicionar-item', methods=['POST'])
def garcom_adicionar_item():
    con = get_db_connection()
    if not validar_conexao(con):
        return jsonify({'erro': 'Falha ao conectar ao banco de dados'}), 500

    cur = con.cursor()
    try:
        dados = request.get_json(silent=True)
        if not dados:
            return jsonify({'erro': 'Dados inválidos.'}), 400

        id_lanche = dados.get('id_lanche') or dados.get('id_produto')
        id_mesa = dados.get('id_mesa') or dados.get('mesa_id')
        quantidade = int(dados.get('quantidade') or 1)

        if not id_lanche or not id_mesa:
            return jsonify({'erro': 'Informe o lanche e a mesa.'}), 400

        if quantidade <= 0:
            return jsonify({'erro': 'A quantidade deve ser maior que zero.'}), 400

        cur.execute("SELECT ID_MESA FROM MESAS WHERE ID_MESA = ?", (int(id_mesa),))
        if not cur.fetchone():
            return jsonify({'erro': 'Mesa não encontrada.'}), 404

        cur.execute("SELECT ID_LANCHES, NOME, PRECO FROM LANCHES WHERE ID_LANCHES = ? AND ATIVO = TRUE", (int(id_lanche),))
        lanche = _fetchone(cur)
        if not lanche:
            return jsonify({'erro': 'Lanche não encontrado ou indisponível.'}), 404

        _, nome_lanche, preco_unitario = lanche
        preco_unitario = float(preco_unitario)
        subtotal = preco_unitario * quantidade

        cur.execute("""
            SELECT FIRST 1 ID
            FROM PEDIDOS
            WHERE MESA_ID = ? AND STATUS IN ('aberto', 'pendente', 'preparando')
            ORDER BY DATA_PEDIDO DESC, HORA_PEDIDO DESC
        """, (int(id_mesa),))
        pedido = _fetchone(cur)

        if pedido:
            id_pedido = pedido[0]
        else:
            print("ANTES NOVO ID_PEDIDO")
            cur.execute("SELECT COALESCE(MAX(ID), 0) + 1 FROM PEDIDOS")
            id_pedido = (_fetchone(cur) or (0,))[0]
            print("NOVO ID_PEDIDO", id_pedido)

            cur.execute("""
                INSERT INTO PEDIDOS (ID, MESA_ID, DATA_PEDIDO, HORA_PEDIDO, STATUS)
                VALUES (?, ?, CURRENT_DATE, CURRENT_TIME, 'aberto')
            """, (id_pedido, int(id_mesa),))

        cur.execute("""
            SELECT ID, QUANTIDADE, PRECO_UNITARIO
            FROM ITENSPEDIDO
            WHERE PEDIDO_ID = ? AND PRODUTO_ID = ?
        """, (id_pedido, int(id_lanche)))
        item = _fetchone(cur)

        if item:
            id_item, quantidade_atual, preco_item = item
            nova_quantidade = int(quantidade_atual) + quantidade
            novo_subtotal = float(preco_item) * nova_quantidade

            cur.execute("""
                UPDATE ITENSPEDIDO
                SET QUANTIDADE = ?, SUBTOTAL = ?
                WHERE ID = ?
            """, (nova_quantidade, novo_subtotal, id_item))
        else:
            print("ANTES NOVO ID_ITEM")
            cur.execute("SELECT COALESCE(MAX(ID), 0) + 1 FROM ITENSPEDIDO")
            id_item = (_fetchone(cur) or (0,))[0]
            print("NOVO ID_ITEM", id_item)

            cur.execute("""
                INSERT INTO ITENSPEDIDO (ID, PEDIDO_ID, PRODUTO_ID, QUANTIDADE, PRECO_UNITARIO, SUBTOTAL)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (id_item, id_pedido, int(id_lanche), quantidade, preco_unitario, subtotal))

        cur.execute("UPDATE MESAS SET STATUS = 'ocupada' WHERE ID_MESA = ?", (int(id_mesa),))

        cur.execute("""
            SELECT COALESCE(SUM(SUBTOTAL), 0)
            FROM ITENSPEDIDO
            WHERE PEDIDO_ID = ?
        """, (id_pedido,))
        total_pedido = float((_fetchone(cur) or (0,))[0] or 0)

        con.commit()

        return jsonify({
            'mensagem': 'Item adicionado ao pedido da mesa.',
            'id_pedido': id_pedido,
            'id_item': id_item,
            'id_lanche': int(id_lanche),
            'nome_lanche': nome_lanche,
            'id_mesa': int(id_mesa),
            'quantidade': quantidade,
            'preco_unitario': preco_unitario,
            'subtotal': subtotal,
            'total_pedido': total_pedido
        }), 200
    except Exception as e:
        import traceback
        print(traceback.format_exc())
        con.rollback()
        return jsonify({'erro': f'Erro ao adicionar item ao pedido: {str(e)}\n{traceback.format_exc()}'}), 500
    finally:
        try:
            con.close()
        except:
            pass
