import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import Header from "../components/Header.jsx";
import Footer from "../components/Footer.jsx";
import styles from "../styles/CadastroMesa.module.css";

function CadastroMesa() {
    const navigate = useNavigate();
    const API_BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:5000";

    const [nome, setNome] = useState("");
    const [status, setStatus] = useState("livre");
    const [capacidade, setCapacidade] = useState("");
    const [localizacao, setLocalizacao] = useState("");
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");
    const [success, setSuccess] = useState("");

    useEffect(() => {
        const tipo = localStorage.getItem("tipo");

        if (tipo === "garcom") {
            navigate("/erro");
        }
    }, [navigate]);

    async function handleSubmit(e) {
        e.preventDefault();
        setError("");
        setSuccess("");

        const nomeTrim = nome.trim();
        const capacidadeNumero = Number(capacidade);

        if (!nomeTrim) {
            setError("Informe o nome da mesa.");
            return;
        }

        if (capacidade && (!Number.isInteger(capacidadeNumero) || capacidadeNumero <= 0)) {
            setError("A capacidade deve ser um número inteiro maior que zero.");
            return;
        }

        setLoading(true);

        try {
            const response = await fetch(`${API_BASE_URL}/mesas`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    nome: nomeTrim,
                    status,
                    capacidade: capacidadeNumero || null,
                    localizacao: localizacao.trim() || null
                })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.erro || data.error || "Erro ao cadastrar mesa.");
            }

            setSuccess("Mesa cadastrada com sucesso!");
            setTimeout(() => navigate("/AdminMesas"), 1200);
        } catch (err) {
            setError(err.message || "Erro de conexão com o servidor.");
        } finally {
            setLoading(false);
        }
    }

    return (
        <div className={styles.container}>
            <Header />

            <div className={styles.main}>
                <aside className={styles.sidebar}>
                    <nav className={styles.sidebarNav}>
                        <span className={styles.sidebarLink} onClick={() => navigate("/dashboard-usuario")}>Usuários</span>
                        <span className={styles.sidebarLink} onClick={() => navigate("/AdmCardapio")}>Produtos</span>
                        <span className={`${styles.sidebarLink} ${styles.active}`}>Mesas</span>
                    </nav>

                    <div className={styles.sidebarBottom}>
                        <button className={styles.logoutBtn} onClick={() => {
                            localStorage.removeItem("token");
                            navigate("/");
                        }}>
                            Sair
                        </button>
                    </div>
                </aside>

                <main className={styles.content}>
                    <h2 className={styles.sectionTitle}>Cadastrar Mesa</h2>

                    {error && <p className={styles.error}>{error}</p>}
                    {success && <p className={styles.success}>{success}</p>}

                    <section className={styles.box}>
                        <form onSubmit={handleSubmit} className={styles.form}>
                            <div className={styles.inputGroup}>
                                <label htmlFor="nomeMesa">Nome da mesa:</label>
                                <input
                                    id="nomeMesa"
                                    type="text"
                                    value={nome}
                                    onChange={(e) => setNome(e.target.value)}
                                    placeholder="Ex: Mesa 1"
                                    required
                                />
                            </div>

                            <div className={styles.inputGroup}>
                                <label htmlFor="statusMesa">Status inicial:</label>
                                <select id="statusMesa" value={status} onChange={(e) => setStatus(e.target.value)}>
                                    <option value="livre">Livre</option>
                                    <option value="ocupada">Ocupada</option>
                                </select>
                            </div>

                            <div className={styles.row}>
                                <div className={styles.inputGroup}>
                                    <label htmlFor="capacidadeMesa">Capacidade:</label>
                                    <input
                                        id="capacidadeMesa"
                                        type="number"
                                        min="1"
                                        value={capacidade}
                                        onChange={(e) => setCapacidade(e.target.value)}
                                        placeholder="Ex: 4"
                                    />
                                </div>

                                <div className={styles.inputGroup}>
                                    <label htmlFor="localizacaoMesa">Localização:</label>
                                    <input
                                        id="localizacaoMesa"
                                        type="text"
                                        value={localizacao}
                                        onChange={(e) => setLocalizacao(e.target.value)}
                                        placeholder="Ex: Salão principal"
                                    />
                                </div>
                            </div>

                            <div className={styles.actions}>
                                <button type="button" className={styles.secondaryBtn} onClick={() => navigate("/AdminMesas")}>
                                    Cancelar
                                </button>
                                <button type="submit" disabled={loading} className={styles.primaryBtn}>
                                    {loading ? "Cadastrando..." : "Cadastrar mesa"}
                                </button>
                            </div>
                        </form>
                    </section>
                </main>
            </div>

            <Footer />
        </div>
    );
}

export default CadastroMesa;
