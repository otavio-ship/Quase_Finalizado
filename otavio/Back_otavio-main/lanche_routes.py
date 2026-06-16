import os
from flask import jsonify, request
from flask import send_from_directory
from werkzeug.utils import secure_filename
from funcao import validar_conexao
from main import app
from config import get_db_connection

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'static', 'uploads', 'lanches')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


def _ler_dados_formulario():
    dados_json = request.get_json(silent=True)
    if isinstance(dados_json, dict):
        return dados_json
    return request.form.to_dict(flat=True)


def _salvar_foto_lanche(id_lanche, foto):
    if not foto or not getattr(foto, 'filename', None):
        return None

    nome_seguro = secure_filename(foto.filename)
    extensao = os.path.splitext(nome_seguro)[1].lower() or '.jpg'
    nome_arquivo = f'lanche_{id_lanche}{extensao}'

    for arquivo_antigo in os.listdir(UPLOAD_FOLDER):
        if arquivo_antigo.startswith(f'lanche_{id_lanche}.'):
            os.remove(os.path.join(UPLOAD_FOLDER, arquivo_antigo))

    caminho = os.path.join(UPLOAD_FOLDER, nome_arquivo)
    foto.save(caminho)
    return nome_arquivo

@app.route('/listar_lanches', methods=['GET'])
def listar_lanches():
    con = get_db_connection()
    if not con:
        return jsonify({'erro': 'Erro de conexão com o banco'}), 500
    
    cur = con.cursor()
    try:
        cur.execute("""
            SELECT ID_LANCHES, NOME, DESCRICAO, PRECO, ATIVO
            FROM LANCHES
            WHERE ATIVO = TRUE
        """)
        rows = cur.fetchall()
        res = [{'id': r[0], 'nome': r[1], 'descricao': r[2], 'preco': r[3], 'ativo': r[4]} for r in rows]
        return jsonify(res), 200
    except Exception as e:
        return jsonify({'erro': f'Erro ao listar lanches: {str(e)}'}), 500
    finally:
        con.close()

@app.route('/lanche/<int:id>', methods=['GET'])
def buscar_lanche(id):
    con = get_db_connection()
    if not con:
        return jsonify({'erro': 'Erro de conexão com o banco'}), 500
    
    cur = con.cursor()
    try:
        cur.execute("SELECT ID_LANCHES, NOME, DESCRICAO, PRECO, ATIVO FROM LANCHES WHERE ID_LANCHES = ?", (id,))
        row = cur.fetchone()
        if row:
            return jsonify({'id': row[0], 'nome': row[1], 'descricao': row[2], 'preco': row[3], 'ativo': row[4]}), 200
        return jsonify({'erro': 'Lanche não encontrado'}), 404
    except Exception as e:
        return jsonify({'erro': f'Erro ao buscar lanche: {str(e)}'}), 500
    finally:
        con.close()


@app.route('/uploads/lanches/<filename>')
def servir_imagem_lanche(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)


@app.route('/criar_lanche', methods=['POST'])
def criar_lanche():

    con = get_db_connection()

    if con is None:
        return jsonify({
            "erro": "Não foi possível conectar ao banco."
        }), 500

    cur = con.cursor()

    try:

        dados = _ler_dados_formulario()
        foto = request.files.get('foto') if request.files else None

        nome = dados.get('nome')
        descricao = dados.get('descricao')
        preco = dados.get('preco')

        if not nome:
            return jsonify({
                "erro": "Nome é obrigatório."
            }), 400

        if not preco:
            return jsonify({
                "erro": "Preço é obrigatório."
            }), 400

        preco = float(str(preco).replace(',', '.'))
        if preco < 0:
            return jsonify({
                "erro": "O preço não pode ser negativo."
            }), 400

        cur.execute("""
            INSERT INTO LANCHES
            (
                NOME,
                DESCRICAO,
                PRECO
            )
            VALUES
            (
                ?, ?, ?
            )
            RETURNING ID_LANCHES
        """, (
            nome,
            descricao,
            preco
        ))

        id_lanche = cur.fetchone()[0]

        try:
            _salvar_foto_lanche(id_lanche, foto)
        except Exception:
            con.rollback()
            return jsonify({'erro': 'Erro ao salvar a foto do lanche.'}), 500

        con.commit()

        return jsonify({
            "mensagem": "Lanche cadastrado com sucesso",
            "id_lanche": id_lanche
        }), 201

    except Exception as e:

        con.rollback()

        return jsonify({
            "erro": str(e)
        }), 500

    finally:

        con.close()


@app.route('/editar_lanche/<int:id>', methods=['POST', 'PUT'])
def editar_lanche(id):
    con = get_db_connection()
    if con is None:
        return jsonify({'erro': 'Erro de conexão com o banco de dados.'}), 500

    cur = con.cursor()
    try:
        dados = _ler_dados_formulario()
        foto = request.files.get('foto') if request.files else None

        atualizacoes = []
        parametros = []

        if dados.get('nome') is not None:
            atualizacoes.append("NOME = ?")
            parametros.append(dados.get('nome').strip())

        if dados.get('descricao') is not None:
            atualizacoes.append("DESCRICAO = ?")
            parametros.append(dados.get('descricao'))

        if dados.get('preco') is not None:
            try:
                preco = float(dados.get('preco'))
                if preco < 0:
                    return jsonify({"erro": "O preço não pode ser negativo."}), 400
                atualizacoes.append("PRECO = ?")
                parametros.append(preco)
            except ValueError:
                return jsonify({"erro": "Preço deve ser um número válido"}), 400

        if dados.get('ativo') is not None:
            atualizacoes.append("ATIVO = ?")
            ativo_valor = '1' if str(dados.get('ativo')).strip().lower() in ('1', 'true', 't', 'sim', 'yes', 'y', 'on') else '0'
            parametros.append(ativo_valor)

        if not atualizacoes and not foto:
            return jsonify({"erro": "Nenhum campo para atualizar"}), 400

        if atualizacoes:
            parametros.append(id)
            query = f"UPDATE LANCHES SET {', '.join(atualizacoes)} WHERE ID_LANCHES = ?"
            cur.execute(query, parametros)

        if foto:
            _salvar_foto_lanche(id, foto)

        con.commit()
        return jsonify({"mensagem": "Lanche atualizado com sucesso"}), 200

    except Exception as e:
        if con: 
            con.rollback()
        return jsonify({"erro": str(e)}), 500
    finally:
        if con: 
            con.close()

@app.route('/excluir_lanche/<int:id>', methods=['DELETE'])
def excluir_lanche(id):
    con = get_db_connection()
    if not con:
        return jsonify({'erro': 'Erro de conexão com o banco'}), 500
    
    cur = con.cursor()
    try:
        # Verificar se o lanche existe
        cur.execute("SELECT ID_LANCHES FROM LANCHES WHERE ID_LANCHES = ?", (id,))
        if not cur.fetchone():
            return jsonify({"erro": "Lanche não encontrado"}), 404
        
        # Deletar o lanche
        cur.execute("DELETE FROM LANCHES WHERE ID_LANCHES = ?", (id,))
        con.commit()
        return jsonify({"mensagem": "Lanche removido com sucesso"}), 200
    except Exception as e:
        con.rollback()
        return jsonify({"erro": str(e)}), 500
    finally:
        con.close()