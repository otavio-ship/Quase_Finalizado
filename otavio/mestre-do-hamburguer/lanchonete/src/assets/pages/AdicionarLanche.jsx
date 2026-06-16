import { useState } from "react";
import { useNavigate } from "react-router-dom";
import Header from "../components/Header.jsx";
import Footer from "../components/Footer.jsx";
import styles from "../styles/AdicionarLanche.module.css";

function AdicionarLanche() {
    const navigate = useNavigate();
    const [nome, setNome] = useState("");
    const [descricao, setDescricao] = useState("");
    const [preco, setPreco] = useState("");
    const [categoria, setCategoria] = useState("lanche");
    const [foto, setFoto] = useState(null);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");
    const [success, setSuccess] = useState("");

    const tipo = localStorage.getItem("tipo");
    if (tipo === "garcom") {
        navigate("/erro");
        return null;
    }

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

        const formData = new FormData();
        formData.append("nome", nome);
        formData.append("descricao", descricao);
        formData.append("preco", preco);
        formData.append("categoria", categoria);
        if (foto) {
            formData.append("foto", foto);
        }

        try {
            const response = await fetch("http://localhost:5000/criar_lanche", {
                method: "POST",
                body: formData
            });

            const data = await response.json();

            if (response.ok) {
                setSuccess("Produto cadastrado com sucesso!");
                setTimeout(() => navigate("/AdmCardapio"), 2000);
            } else {
                setError(data.erro || "Erro ao cadastrar lanche");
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
                <h2>Adicionar Produto</h2>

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
                        <label>Foto:</label>
                        <input
                            type="file"
                            accept="image/*"
                            onChange={(e) => setFoto(e.target.files[0])}
                        />
                    </div>

                    <button type="submit" disabled={loading}>
                        {loading ? "Cadastrando..." : "Cadastrar"}
                    </button>
                </form>
            </div>

            <Footer />
        </div>
    );
}

export default AdicionarLanche;