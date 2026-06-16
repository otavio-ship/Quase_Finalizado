import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import Header from "../components/Header.jsx";
import Footer from "../components/Footer.jsx";
import styles from "../styles/AdminMesas.module.css";

function AdminMesas() {
    const [mesas, setMesas] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");
    const navigate = useNavigate();
    const API_BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:5000";

    useEffect(() => {
        const tipo = localStorage.getItem("tipo");
        if (tipo === "garcom") {
            navigate("/erro");
            return;
        }

        fetch(`${API_BASE_URL}/mesas`)
            .then(res => {
                if (!res.ok) throw new Error("Erro ao carregar mesas");
                return res.json();
            })
            .then(data => setMesas(Array.isArray(data) ? data : []))
            .catch(() => {
                setMesas([]);
                setError("Não foi possível carregar as mesas. Cadastre uma mesa para começar.");
            })
            .finally(() => setLoading(false));
    }, [API_BASE_URL, navigate]);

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
                            ⎋
                        </button>
                    </div>
                </aside>

                <main className={styles.content}>
                    <div className={styles.headerActions}>
                        <h2 className={styles.sectionTitle}>Mesas</h2>
                        <button className={styles.addBtnSmall} onClick={() => navigate("/CadastroMesa")}>
                            Cadastrar mesa
                        </button>
                    </div>

                    {error && <p className={styles.error}>{error}</p>}

                    <div className={styles.mesasGrid}>
                        {loading ? (
                            <p>Carregando...</p>
                        ) : mesas.length === 0 ? (
                            <p className={styles.empty}></p>
                        ) : (
                            mesas.map(m => (
                                <div key={m.id} className={styles.mesaCard}>
                                    <span className={styles.mesaNome}>{m.nome}</span>
                                    <span className={`${styles.mesaStatus} ${m.status === "ocupada" ? styles.ocupada : styles.livre}`}>
                                        {m.status === "ocupada" ? "Ocupada" : "Livre"}
                                    </span>
                                    <button className={styles.editBtn} onClick={() => navigate(`/EditarMesa/${m.id}`)}>
                                        Editar
                                    </button>
                                </div>
                            ))
                        )}
                    </div>
                </main>
            </div>

            <Footer />
        </div>
    );
}

export default AdminMesas;