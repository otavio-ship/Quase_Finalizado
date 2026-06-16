import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import Header from "../components/Header.jsx";
import Footer from "../components/Footer.jsx";
import styles from "../styles/DashboardUsuario.module.css";

function DashboardUsuario() {
    const [usuarios, setUsuarios] = useState([]);
    const [loading, setLoading] = useState(true);
    const navigate = useNavigate();
    const API_BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:5000";

    useEffect(() => {
        const tipo = localStorage.getItem("tipo");
        if (tipo === "garcom") {
            navigate("/erro");
            return;
        }
        fetch(`${API_BASE_URL}/usuarios`)
            .then(res => {
                if (!res.ok) {
                    throw new Error("Erro ao carregar usuários");
                }
                return res.json();
            })
            .then(data => setUsuarios(Array.isArray(data) ? data : []))
            .catch(() => setUsuarios([]))
            .finally(() => setLoading(false));
    }, [API_BASE_URL]);

    async function excluirUsuario(id) {
        await fetch(`${API_BASE_URL}/excluir_usuario/${id}`, { method: "DELETE" });
        setUsuarios(usuarios.filter(u => u.id !== id));
    }

    return (
        <div className={styles.container}>
            <Header />

            <div className={styles.main}>
                <aside className={styles.sidebar}>
                    <nav className={styles.sidebarNav}>
                        <span className={`${styles.sidebarLink} ${styles.active}`}>Usuários</span>
                        <span className={styles.sidebarLink} onClick={() => navigate("/AdmCardapio")}>Produtos</span>
                        <span className={styles.sidebarLink} onClick={() => navigate("/AdminMesas")}>Mesas</span>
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
                    <section className={styles.welcomeSection}>
                        <div className={styles.avatarCircle}>
                            <i className="fa-solid fa-user"></i>
                        </div>

                        <h2 className={styles.welcomeText}>Bem-vindo, Admin</h2>
                    </section>


                    <section className={styles.sectionBox}>
                        <div className={styles.sectionHeader}>
                            <h3 className={styles.sectionTitle}>Usuários</h3>
                        </div>

                        <div className={styles.usersGrid}>
                            {loading ? (
                                <p>Carregando...</p>
                            ) : (
                                usuarios.map(u => (
                                    <div key={u.id} className={`${styles.userCard} ${!u.ativo ? styles.userDesativado : ""}`}>
                                        <img
                                            src={`${API_BASE_URL}/static/uploads/usuarios/perfil_${u.id}.png`}
                                            alt={u.nome}
                                            className={styles.userFoto}
                                            onError={(e) => { e.target.src = ""; }}
                                        />

                                        <span className={styles.userName}>{u.nome}</span>
                                        {!u.ativo && <span className={styles.userStatus}>Desativado</span>}

                                        <div className={styles.cardActions}>
                                            <button className={styles.editBtn} onClick={() => navigate(`/EditarUsuario/${u.id}`)}>Editar</button>
                                            <button className={styles.deleteBtn} onClick={() => excluirUsuario(u.id)}>Excluir</button>
                                        </div>
                                    </div>
                                ))
                            )}
                        </div>

                        <div className={styles.addBtnWrapper}>
                            <button className={styles.addBtn} onClick={() => navigate("/CadastroUsuario")}>
                                +
                            </button>
                        </div>
                    </section>
                </main>
            </div>

            <Footer />
        </div>
    );
}

export default DashboardUsuario;