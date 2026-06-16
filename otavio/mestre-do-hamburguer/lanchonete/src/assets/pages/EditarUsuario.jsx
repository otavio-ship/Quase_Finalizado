import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import Header from "../components/Header.jsx";
import Footer from "../components/Footer.jsx";
import styles from "../styles/EditarUsuario.module.css";

function EditarUsuario() {
    const navigate = useNavigate();
    const { id } = useParams();

    const userTipo = localStorage.getItem("tipo");
    if (userTipo === "garcom") {
        navigate("/erro");
        return null;
    }

    const [nome, setNome] = useState("");
    const [email, setEmail] = useState("");
    const [tipo, setTipo] = useState("garcom");
    const [ativo, setAtivo] = useState(true);
    const [foto, setFoto] = useState(null);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");
    const [success, setSuccess] = useState("");

    useEffect(() => {
        if (!id) return;

        setLoading(true);
        fetch(`http://localhost:5000/usuarios/${id}`)
            .then((res) => {
                if (!res.ok) throw new Error("Usuário não encontrado");
                return res.json();
            })
            .then((data) => {
                setNome(data.nome || "");
                setEmail(data.email || "");
                setTipo(data.tipo_nome || data.tipo || "garcom");
                setAtivo(data.ativo !== false);
            })
            .catch(() => setError("Erro ao carregar usuário."))
            .finally(() => setLoading(false));
    }, [id]);

    async function handleSubmit(e) {
        e.preventDefault();
        setError("");
        setSuccess("");

        const nomeTrim = nome.trim();
        const emailTrim = email.trim();

        if (!nomeTrim || !emailTrim) {
            setError("Nome e e-mail são obrigatórios.");
            return;
        }

        if (nomeTrim.includes("  ") || /\s{2,}/.test(nomeTrim)) {
            setError("O nome não pode ter espaços em sequência.");
            return;
        }

        if (nomeTrim !== nome || emailTrim !== email) {
            setError("Remova espaços no início/fim dos campos antes de salvar.");
            return;
        }

        if (/[\s]/.test(nomeTrim)) {
            setError("O nome não pode conter espaços.");
            return;
        }

        setLoading(true);

        try {
            const formData = new FormData();
            formData.append("nome", nomeTrim);
            formData.append("email", emailTrim);
            formData.append("tipo", tipo);
            formData.append("ativo", ativo);
            if (foto) {
                formData.append("foto", foto);
            }

            const response = await fetch(`http://localhost:5000/usuarios/${id}`, {
                method: "PUT",
                body: formData
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.erro || "Erro ao atualizar usuário.");
            }

            setSuccess("Usuário atualizado com sucesso!");
            setTimeout(() => navigate("/dashboard-usuario"), 1200);
        } catch (err) {
            setError(err.message || "Erro de conexão com o servidor.");
        } finally {
            setLoading(false);
        }
    }

    return (
        <div className={styles.pageContainer}>
            <Header />

            <div className={styles.box}>
                <h2>Editar Usuário</h2>
                <p className={styles.subtitle}>Atualize os dados do usuário com validações simples e mensagens visíveis.</p>

                {error && <p className={styles.error}>{error}</p>}
                {success && <p className={styles.success}>{success}</p>}

                <form onSubmit={handleSubmit} className={styles.form}>
                    <div className={styles.inputGroup}>
                        <label>Nome:</label>
                        <input
                            type="text"
                            value={nome}
                            onChange={(e) => setNome(e.target.value)}
                            placeholder="Digite o nome"
                            required
                        />
                    </div>

                    <div className={styles.inputGroup}>
                        <label>E-mail:</label>
                        <input
                            type="email"
                            value={email}
                            onChange={(e) => setEmail(e.target.value)}
                            placeholder="Digite o e-mail"
                            required
                        />
                    </div>

                    <div className={styles.inputGroup}>
                        <label>Tipo:</label>
                        <select value={tipo} onChange={(e) => setTipo(e.target.value)}>
                            <option value="admin">Admin</option>
                            <option value="garcom">Garçom</option>
                        </select>
                    </div>

                    <div className={styles.ativoGroup}>
                        <label>Status:</label>
                        <select value={ativo ? "ativo" : "desativado"} onChange={(e) => setAtivo(e.target.value === "ativo")}>
                            <option value="ativo">Ativado</option>
                            <option value="desativado">Desativado</option>
                        </select>
                    </div>

                    <div className={styles.inputGroup}>
                        <label>Foto:</label>
                        <input
                            type="file"
                            accept="static/uploads/usuarios/*"
                            onChange={(e) => setFoto(e.target.files[0])}
                        />
                    </div>

                    <button type="submit" disabled={loading} className={styles.button}>
                        {loading ? "Salvando..." : "Salvar alterações"}
                    </button>
                </form>
            </div>

            <Footer />
        </div>
    );
}

export default EditarUsuario;
