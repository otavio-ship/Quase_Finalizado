import { useState } from "react";
import { useNavigate, useLocation } from "react-router-dom";
import styles from "../styles/Codigo.module.css";
import apiService from "../../services/api";
import Header from "../components/Header.jsx";
import Footer from "../components/Footer.jsx";

function Codigo() {
    const navigate = useNavigate();
    const location = useLocation();
    const email = location.state?.email || "";
    const [codigo, setCodigo] = useState("");
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");

    const handleSubmit = async (e) => {
        e.preventDefault();

        if (!codigo) {
            setError("Por favor, informe o código");
            return;
        }

        if (!email) {
            setError("Email ausente. Volte e informe o email.");
            return;
        }

        setLoading(true);
        setError("");
        try {
            const resp = await apiService.verifyCode(codigo, email);
            if (resp && resp.success) {
                navigate("/RedefinirSenha", { state: { codigo, email } });
            } else {
                setError(resp.erro || "Código inválido ou expirado");
            }
        } catch (err) {
            setError("Erro ao conectar com o servidor");
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className={styles.pageContainer}>
            <Header />

            <div className={styles.box}>
                <h2>Verificar Código</h2>

                {error && (
                    <p className={styles.error}>
                        {error}
                    </p>
                )}

                <form onSubmit={handleSubmit}>
                    <div className={styles.inputGroup}>
                        <label>Código:</label>
                        <input
                            type="text"
                            placeholder="Digite o código de 6 dígitos"
                            value={codigo}
                            onChange={(e) => setCodigo(e.target.value)}
                            maxLength="6"
                            required
                        />
                    </div>

                    <button type="submit">Verificar Código</button>
                </form>
            </div>

            <Footer />
        </div>
    );
}

export default Codigo;