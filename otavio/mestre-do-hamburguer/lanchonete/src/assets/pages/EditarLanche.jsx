import { useState, useEffect } from "react";
import { useNavigate, useParams } from "react-router-dom";
import Header from "../components/Header.jsx";
import Footer from "../components/Footer.jsx";
import styles from "../styles/EditarLanche.module.css";

function EditarLanche() {
    const navigate = useNavigate();
    const { id } = useParams();

    const userTipo = localStorage.getItem("tipo");
    if (userTipo === "garcom") {
        navigate("/erro");
        return null;
    }

    const [nome, setNome] = useState("");
    const [descricao, setDescricao] = useState("");
    const [preco, setPreco] = useState("");
    const [categoria, setCategoria] = useState("lanche");
    const [foto, setFoto] = useState(null);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");
    const [success, setSuccess] = useState("");

    useEffect(() => {
        if (id) {
            fetch(`http://localhost:5000/lanche/${id}`)
                .then(res => res.json())
                .then(data => {
                    if (data && !data.erro) {
                        setNome(data.nome || "");
                        setDescricao(data.descricao || "");
                        setPreco(data.preco || "");
                        setCategoria(data.categoria || "lanche");
                    } else {
                        setError("Lanche não encontrado");
                    }
                })
                .catch(() => setError("Erro ao carregar lanche"));
        }
    }, [id]);

    async function handleSubmit(e) {
        e.preventDefault();
        setLoading(true);
        setError("");
        setSuccess("");

        if (Number(preco) < 0) {
            setError("O preço não pode ser negativo.");
            setLoading(false);
            return;
        }

        try {
            const formData = new FormData();
            formData.append("nome", nome);
            formData.append("descricao", descricao);
            formData.append("preco", preco);
            formData.append("categoria", categoria);

            if (foto) {
                formData.append("foto", foto);
            }

            const response = await fetch(`http://localhost:5000/editar_lanche/${id}`, {
                method: "POST",
                body: formData
            });

            const data = await response.json();

            if (response.ok) {
                setSuccess("Produto atualizado com sucesso!");
                setTimeout(() => navigate("/AdmCardapio"), 2000);
            } else {
                setError(data.erro || "Erro ao atualizar lanche");
            }
        } catch (err) {
            setError("Erro de conexão com o servidor");
        } finally {
            setLoading(false);
        }
    }

    return (
        <div className={styles.pageContainer}>
            <Header />

            <div className={styles.box}>
                <h2>Editar Produto</h2>

                {error && <p className={styles.error}>{error}</p>}
                {success && <p className={styles.success}>{success}</p>}

                <form onSubmit={handleSubmit}>
                    <div className={styles.inputGroup}>
                        <label>Nome:</label>
                        <input
                            type="text"
                            placeholder="Digite o nome do Produto"
                            value={nome}
                            onChange={(e) => setNome(e.target.value)}
                            required
                        />
                    </div>

                    <div className={styles.inputGroup}>
                        <label>Descrição:</label>
                        <textarea
                            placeholder="Descrição do Produto"
                            value={descricao}
                            onChange={(e) => setDescricao(e.target.value)}
                        />
                    </div>

                    <div className={styles.inputGroup}>
                        <label>Preço:</label>
                        <input
                            type="number"
                            min="0"
                            step="0.01"
                            placeholder="0.00"
                            value={preco}
                            onChange={(e) => setPreco(e.target.value)}
                            required
                        />
                    </div>

                    <div className={styles.inputGroup}>
                        <label>Categoria:</label>
                        <select value={categoria} onChange={(e) => setCategoria(e.target.value)}>
                            <option value="lanche">Lanche</option>
                            <option value="bebida">Bebida</option>
                            <option value="sobremesa">Sobremesa</option>
                            <option value="acompanhamento">Acompanhamento</option>
                        </select>
                    </div>

                    <div className={styles.inputGroup}>
                        <label>Foto (opcional):</label>
                        <input
                            type="file"
                            accept="image/*"
                            onChange={(e) => setFoto(e.target.files[0])}
                        />
                    </div>

                    <button type="submit" disabled={loading}>
                        {loading ? "Atualizando..." : "Atualizar"}
                    </button>
                </form>
            </div>

            <Footer />
        </div>
    );
}

export default EditarLanche;